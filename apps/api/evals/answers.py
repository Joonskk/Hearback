"""Answer eval: does Claude cite the right chunk, and say "not found" when it should?

Uses the corpus and questions of the retrieval eval, plus questions that nothing
in the corpus answers (evals/data/unanswerable.json). Each question is searched
once (hybrid search + rerank), then answered by each Claude model from the same
chunks. Results go to evals/ANSWERS.md.

    uv run python -m evals.answers
    uv run python -m evals.answers --models claude-opus-5-5 claude-haiku-5-5

Costs about $1 with Opus and a few cents with Haiku. The 80 rerank calls take
about 8 minutes on a Cohere trial key.
"""

import argparse
import time
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import settings
from app.knowledge.answer import MIN_RELEVANCE, Answerer, ClaudeAnswerer, with_citations
from app.knowledge.embeddings import Embedder, OpenAIEmbedder
from app.knowledge.rerank import CohereReranker, Reranker
from app.knowledge.search import SearchHit, merged_candidates, rerank
from app.models import User
from evals.retrieval import (
    EVALS_DIR,
    fresh_database,
    load_corpus,
    load_json,
    load_questions,
    markdown_table,
)

# The same number of chunks the app sends to Claude.
LIMIT = 8
# Reranker cutoffs to compare for the "not found" shortcut.
CUTOFFS = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5)
# Dollars per million input and output tokens.
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-haiku-5-5": (0.10, 0.50)}


@dataclass
class EvalQuestion:
    id: str
    question: str
    source_id: uuid.UUID | None  # the document with the answer; None if nothing answers it
    contains: str | None  # text the right chunk must contain


@dataclass
class Outcome:
    found: bool  # the answer cited at least one source
    cited_answer: bool  # one of the cited sources is the right chunk
    cost: float  # dollars
    seconds: float
    answer: str


def eval_questions(sources: dict[str, uuid.UUID]) -> list[EvalQuestion]:
    questions = []
    for q in load_questions():
        questions.append(
            EvalQuestion(
                id=q.id, question=q.question, source_id=sources[q.source], contains=q.contains
            )
        )
    for item in load_json("unanswerable.json"):
        questions.append(
            EvalQuestion(id=item["id"], question=item["question"], source_id=None, contains=None)
        )
    return questions


def search(
    session: Session, embedder: Embedder, reranker: Reranker, user: User, question: str
) -> list[SearchHit]:
    """The app's search, except that a failed rerank stops the eval."""
    candidates = merged_candidates(session, embedder, user, question)
    return rerank(reranker, question, candidates, LIMIT)


def run_answer(answerer: Answerer, question: EvalQuestion, hits: list[SearchHit]) -> Outcome:
    start = time.perf_counter()
    generated = answerer.answer(question.question, hits)
    seconds = time.perf_counter() - start
    result = with_citations(generated, hits)

    cited_answer = False
    for hit in result.sources:
        if (
            hit.source_id == question.source_id
            and question.contains is not None
            and question.contains.lower() in hit.content.lower()
        ):
            cited_answer = True

    input_price, output_price = PRICES.get(answerer.model, (0.0, 0.0))
    cost = (
        generated.input_tokens * input_price + generated.output_tokens * output_price
    ) / 1_000_000
    return Outcome(
        found=result.found,
        cited_answer=cited_answer,
        cost=cost,
        seconds=seconds,
        answer=result.answer,
    )


def evaluate(
    session: Session,
    embedder: Embedder,
    reranker: Reranker,
    answerers: list[Answerer],
    user: User,
    questions: list[EvalQuestion],
) -> tuple[dict[str, float], dict[str, dict[str, Outcome]]]:
    """The top reranker score of each question, and each model's outcome on it."""
    top_scores: dict[str, float] = {}
    outcomes: dict[str, dict[str, Outcome]] = {answerer.model: {} for answerer in answerers}
    for question in questions:
        print(f"  {question.id}: {question.question}")
        hits = search(session, embedder, reranker, user, question.question)
        top_scores[question.id] = hits[0].score
        for answerer in answerers:
            outcomes[answerer.model][question.id] = run_answer(answerer, question, hits)
    return top_scores, outcomes


def one_line(text: str, limit: int = 200) -> str:
    """The answer on one line and cut short, so the report stays readable."""
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[:limit] + "..."


def share(values: list[bool]) -> str:
    return f"{sum(values) / len(values):.2f}"


def report(
    top_scores: dict[str, float],
    outcomes: dict[str, dict[str, Outcome]],
    questions: list[EvalQuestion],
) -> str:
    answerable = [q for q in questions if q.source_id is not None]
    unanswerable = [q for q in questions if q.source_id is None]
    lines = [
        "# Answer eval results",
        "",
        f"{len(answerable)} answerable and {len(unanswerable)} unanswerable questions, "
        f"top {LIMIT} reranked chunks each. Generated by `uv run python -m evals.answers`.",
        "",
        "## Models",
        "",
        "- cites answer: on answerable questions, one of the cited sources is the right chunk",
        "- not found: on unanswerable questions, the answer cites nothing",
        f"- not found + cutoff: the same, counting questions stopped by the cutoff "
        f"({MIN_RELEVANCE}) before Claude is called",
        "",
    ]
    rows = []
    for model, by_id in outcomes.items():
        values = list(by_id.values())
        rows.append(
            [
                model,
                share([by_id[q.id].cited_answer for q in answerable]),
                share([not by_id[q.id].found for q in unanswerable]),
                share(
                    [
                        top_scores[q.id] < MIN_RELEVANCE or not by_id[q.id].found
                        for q in unanswerable
                    ]
                ),
                f"${sum(o.cost for o in values) / len(values):.4f}",
                f"{sum(o.seconds for o in values) / len(values):.1f}s",
            ]
        )
    header = ["model", "cites answer", "not found", "not found + cutoff", "cost", "time"]
    lines += markdown_table(header, rows)

    lines += [
        "",
        "## Not-found cutoff",
        "",
        'Questions whose top reranker score is below the cutoff get "not found" '
        "without calling Claude.",
        "",
    ]
    rows = []
    for cutoff in CUTOFFS:
        rows.append(
            [
                f"{cutoff:.2f}",
                share([top_scores[q.id] >= cutoff for q in answerable]),
                share([top_scores[q.id] < cutoff for q in unanswerable]),
            ]
        )
    lines += markdown_table(["cutoff", "answerable kept", "unanswerable stopped"], rows)
    lowest = min(top_scores[q.id] for q in answerable)
    highest = max(top_scores[q.id] for q in unanswerable)
    lines += [
        "",
        f"Lowest top score of an answerable question: {lowest:.3f}. "
        f"Highest of an unanswerable one: {highest:.3f}.",
    ]

    for model, by_id in outcomes.items():
        misses = [q for q in answerable if not by_id[q.id].cited_answer]
        wrong = [q for q in unanswerable if by_id[q.id].found]
        lines += ["", f"## {model}: mistakes", ""]
        lines += [f"Answerable without the right source: {len(misses)}"]
        for q in misses:
            lines += [f"- {q.id}: {q.question}", f"  > {one_line(by_id[q.id].answer)}"]
        lines += ["", f"Unanswerable but answered: {len(wrong)}"]
        for q in wrong:
            lines += [f"- {q.id}: {q.question}", f"  > {one_line(by_id[q.id].answer)}"]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--models", nargs="+", default=[settings.answer_model])
    args = parser.parse_args()
    if settings.openai_api_key is None:
        raise SystemExit("OPENAI_API_KEY is not set")
    if settings.cohere_api_key is None:
        raise SystemExit("COHERE_API_KEY is not set")
    if settings.anthropic_api_key is None:
        raise SystemExit("ANTHROPIC_API_KEY is not set")

    embedder = OpenAIEmbedder(api_key=settings.openai_api_key, model=settings.embedding_model)
    reranker = CohereReranker(
        api_key=settings.cohere_api_key, model=settings.rerank_model, max_retries=8
    )
    answerers: list[Answerer] = [ClaudeAnswerer(model, max_retries=3) for model in args.models]
    with fresh_database() as session:
        user, sources = load_corpus(session, embedder)
        questions = eval_questions(sources)
        top_scores, outcomes = evaluate(session, embedder, reranker, answerers, user, questions)

    markdown = report(top_scores, outcomes, questions)
    (EVALS_DIR / "ANSWERS.md").write_text(markdown)
    print(markdown)


if __name__ == "__main__":
    main()
