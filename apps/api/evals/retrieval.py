"""Retrieval eval: how often search puts the right chunk at the top.

Loads a fixed set of postings, notes and resumes (evals/data/) into a fresh
database, indexes them with a real embedding model, asks 70 labeled questions,
and scores keyword, vector and hybrid search, with and without reranking.
Results go to evals/RESULTS.md.

    uv run python -m evals.retrieval
    uv run python -m evals.retrieval --models text-embedding-3-small text-embedding-3-large

Embedding costs well under one cent per model. Reranking makes two Cohere calls
per question; a free trial key allows 10 calls a minute, so a run takes about
15 minutes per model.
"""

import argparse
import json
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from alembic import command
from app.config import settings
from app.knowledge import indexing
from app.knowledge.embeddings import Embedder, OpenAIEmbedder
from app.knowledge.rerank import CohereReranker, Reranker
from app.knowledge.search import (
    keyword_search,
    load_hits,
    reciprocal_rank_fusion,
    rerank,
    vector_search,
)
from app.models import Application, Chunk, Company, Document, JobPosting, Resume, User

EVALS_DIR = Path(__file__).resolve().parent
DATA_DIR = EVALS_DIR / "data"
API_DIR = EVALS_DIR.parent

MODES = ("keyword", "vector", "hybrid", "vector+rerank", "hybrid+rerank")
# Only the top 10 results count. A right answer at rank 11 scores 0, like a miss.
TOP_K = 10


@dataclass
class Question:
    id: str
    kind: str
    question: str
    source: str  # which document holds the answer, e.g. "posting:novapay-backend"
    contains: str  # text the right chunk must contain


def load_json(name: str) -> list[dict]:
    return json.loads((DATA_DIR / name).read_text())


def load_questions() -> list[Question]:
    return [Question(**item) for item in load_json("questions.json")]


def load_corpus(session: Session, embedder: Embedder) -> tuple[User, dict[str, uuid.UUID]]:
    """Save and index the eval data for one user.

    Returns the user and the id of each source, keyed like Question.source.
    """
    user = User(google_sub="eval-user", email="eval@example.com", name="Eval User")
    session.add(user)
    session.flush()  # gives the user its id

    applications: dict[str, Application] = {}
    for item in load_json("postings.json"):
        posting = JobPosting(
            company=Company(name=item["company"]),
            title=item["title"],
            description=item["description"],
        )
        # Every posting gets an application, or the user couldn't search it.
        applications[item["key"]] = Application(
            user_id=user.id, job_posting=posting, notes=item.get("notes")
        )
    session.add_all(applications.values())

    resumes: dict[str, Resume] = {}
    for item in load_json("resumes.json"):
        resumes[item["key"]] = Resume(
            user_id=user.id,
            name=item["name"],
            s3_key=f"eval/{item['key']}.pdf",
            filename=f"{item['key']}.pdf",
            content_type="application/pdf",
            size_bytes=0,
            parse_status="parsed",
            parsed_profile=item["profile"],
            uploaded_at=datetime.now(UTC),
        )
    session.add_all(resumes.values())
    session.commit()

    sources: dict[str, uuid.UUID] = {}
    results = []
    for key, application in applications.items():
        sources[f"posting:{key}"] = application.job_posting_id
        sources[f"note:{key}"] = application.id
        results.append(indexing.index_posting(session, embedder, application.job_posting))
        results.append(indexing.index_application_notes(session, embedder, application))
    for key, resume in resumes.items():
        sources[f"resume:{key}"] = resume.id
        results.append(indexing.index_resume(session, embedder, resume))

    if "failed" in results:
        raise RuntimeError("indexing failed; see the warnings above")
    return user, sources


def rankings(
    session: Session, embedder: Embedder, reranker: Reranker, user: User, query: str
) -> dict[str, list[uuid.UUID]]:
    """The top chunk ids for one query, for each search mode."""
    keyword = keyword_search(session, user, query)
    vector = vector_search(session, user, embedder.embed_query(query))
    scores = reciprocal_rank_fusion([keyword, vector])
    hybrid = sorted(scores, key=lambda chunk_id: scores[chunk_id], reverse=True)
    return {
        "keyword": keyword[:TOP_K],
        "vector": vector[:TOP_K],
        "hybrid": hybrid[:TOP_K],
        "vector+rerank": reranked(session, reranker, query, vector, scores),
        "hybrid+rerank": reranked(session, reranker, query, hybrid, scores),
    }


def reranked(
    session: Session,
    reranker: Reranker,
    query: str,
    chunk_ids: list[uuid.UUID],
    scores: dict[uuid.UUID, float],
) -> list[uuid.UUID]:
    """The top chunk ids after the reranker reorders all the candidates.

    Calls rerank() directly instead of hybrid_search(), so a failed call stops the
    eval instead of quietly scoring the order from before reranking.
    """
    hits = load_hits(session, chunk_ids, scores)
    return [hit.chunk_id for hit in rerank(reranker, query, hits, TOP_K)]


def first_hit(
    session: Session, chunk_ids: list[uuid.UUID], source_id: uuid.UUID, contains: str
) -> int | None:
    """The rank (1 = top) of the first chunk that answers the question, or None."""
    if len(chunk_ids) == 0:
        return None
    rows = session.execute(
        select(Chunk.id, Chunk.content, Document.source_id)
        .join(Document)
        .where(Chunk.id.in_(chunk_ids))
    ).all()
    is_answer = {
        row.id: row.source_id == source_id and contains.lower() in row.content.lower()
        for row in rows
    }
    for rank, chunk_id in enumerate(chunk_ids, start=1):
        if is_answer[chunk_id]:
            return rank
    return None


def hit_rate(ranks: list[int | None], k: int) -> float:
    """Share of questions whose answer is in the top k."""
    hits = [rank for rank in ranks if rank is not None and rank <= k]
    return len(hits) / len(ranks)


def mean_reciprocal_rank(ranks: list[int | None]) -> float:
    """Average of 1/rank: 1.0 if every answer is first, 0.5 if every answer is second."""
    return sum(1 / rank for rank in ranks if rank is not None) / len(ranks)


def evaluate(
    session: Session,
    embedder: Embedder,
    reranker: Reranker,
    user: User,
    sources: dict[str, uuid.UUID],
    questions: list[Question],
) -> dict[str, dict[str, int | None]]:
    """For each mode, the rank of the answer to each question (by question id)."""
    ranks: dict[str, dict[str, int | None]] = {mode: {} for mode in MODES}
    for question in questions:
        source_id = sources[question.source]
        for mode, chunk_ids in rankings(
            session, embedder, reranker, user, question.question
        ).items():
            ranks[mode][question.id] = first_hit(session, chunk_ids, source_id, question.contains)
    return ranks


def markdown_table(header: list[str], rows: list[list[str]]) -> list[str]:
    """A Markdown table with padded columns, so it also lines up as plain text."""
    widths = [max(len(row[i]) for row in [header, *rows]) for i in range(len(header))]

    def line(cells: list[str]) -> str:
        return (
            "| "
            + " | ".join(cell.ljust(width) for cell, width in zip(cells, widths, strict=True))
            + " |"
        )

    separator = "|" + "|".join("-" * (width + 2) for width in widths) + "|"
    return [line(header), separator, *[line(row) for row in rows]]


def report(results: dict[str, dict[str, dict[str, int | None]]], questions: list[Question]) -> str:
    """Markdown tables: overall scores, hit@5 by question kind, and the misses."""
    kinds = sorted({question.kind for question in questions})
    lines = [
        "# Retrieval eval results",
        "",
        f"{len(questions)} questions, top {TOP_K} results per question. "
        "Generated by `uv run python -m evals.retrieval`.",
    ]
    for model, ranks in results.items():
        overall = []
        for mode in MODES:
            values = list(ranks[mode].values())
            overall.append(
                [
                    mode,
                    f"{hit_rate(values, 1):.2f}",
                    f"{hit_rate(values, 5):.2f}",
                    f"{mean_reciprocal_rank(values):.2f}",
                ]
            )
        lines += ["", f"## {model}", ""]
        lines += markdown_table(["mode", "hit@1", "hit@5", "MRR"], overall)

        by_kind = []
        for mode in MODES:
            row = [mode]
            for kind in kinds:
                values = [ranks[mode][q.id] for q in questions if q.kind == kind]
                row.append(f"{hit_rate(values, 5):.2f}")
            by_kind.append(row)
        lines += ["", "hit@5 by question kind:", ""]
        lines += markdown_table(["mode", *kinds], by_kind)

        misses = [q for q in questions if ranks["hybrid+rerank"][q.id] is None]
        lines += ["", f"Hybrid+rerank misses (not in the top {TOP_K}): {len(misses)}", ""]
        for question in misses:
            lines.append(f"- {question.id} ({question.kind}): {question.question}")
    return "\n".join(lines) + "\n"


@contextmanager
def fresh_database() -> Iterator[Session]:
    """A new, migrated `<db>_eval` database next to the dev one, dropped afterwards."""
    dev_url = make_url(settings.database_url)
    eval_url = dev_url.set(database=f"{dev_url.database}_eval")
    admin = create_engine(dev_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    drop = text(f'DROP DATABASE IF EXISTS "{eval_url.database}" WITH (FORCE)')
    with admin.connect() as conn:
        conn.execute(drop)
        conn.execute(text(f'CREATE DATABASE "{eval_url.database}"'))

    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option(
        "sqlalchemy.url", eval_url.render_as_string(hide_password=False).replace("%", "%%")
    )
    command.upgrade(cfg, "head")

    engine = create_engine(eval_url)
    try:
        with Session(engine) as session:
            yield session
    finally:
        engine.dispose()
        with admin.connect() as conn:
            conn.execute(drop)
        admin.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--models", nargs="+", default=[settings.embedding_model])
    args = parser.parse_args()
    if settings.openai_api_key is None:
        raise SystemExit("OPENAI_API_KEY is not set")
    if settings.cohere_api_key is None:
        raise SystemExit("COHERE_API_KEY is not set")

    # More retries than the app uses: the SDK waits and tries again when Cohere
    # says we're over the rate limit, which a trial key hits every 10 calls.
    reranker = CohereReranker(
        api_key=settings.cohere_api_key, model=settings.rerank_model, max_retries=8
    )
    questions = load_questions()
    results = {}
    for model in args.models:
        print(f"Indexing and searching with {model}...")
        embedder = OpenAIEmbedder(api_key=settings.openai_api_key, model=model)
        with fresh_database() as session:
            user, sources = load_corpus(session, embedder)
            results[model] = evaluate(session, embedder, reranker, user, sources, questions)

    markdown = report(results, questions)
    (EVALS_DIR / "RESULTS.md").write_text(markdown)
    print(markdown)


if __name__ == "__main__":
    main()
