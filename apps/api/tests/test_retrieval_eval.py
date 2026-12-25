"""The retrieval eval: its data, its math, and a full run with the fake embedder.

The real eval needs OpenAI and Cohere keys (`uv run python -m evals.retrieval`);
these tests make sure it works and that every question can be answered.
"""

import pytest

from app.knowledge.chunking import chunk_note, chunk_posting, chunk_resume
from app.schemas import ResumeProfile
from evals.retrieval import (
    MODES,
    evaluate,
    hit_rate,
    load_corpus,
    load_json,
    load_questions,
    mean_reciprocal_rank,
    report,
)


def chunks_by_source() -> dict[str, list[str]]:
    """The chunk texts of every eval document, keyed like Question.source."""
    sources: dict[str, list[str]] = {}
    for item in load_json("postings.json"):
        posting_chunks = chunk_posting(item["description"])
        sources[f"posting:{item['key']}"] = [chunk.content for chunk in posting_chunks]
        if item.get("notes") is not None:
            sources[f"note:{item['key']}"] = [c.content for c in chunk_note(item["notes"])]
    for item in load_json("resumes.json"):
        profile = ResumeProfile.model_validate(item["profile"])
        sources[f"resume:{item['key']}"] = [c.content for c in chunk_resume(profile, None)]
    return sources


def test_every_question_has_an_answer_in_one_chunk() -> None:
    sources = chunks_by_source()
    for question in load_questions():
        assert question.source in sources, question.id
        chunks = sources[question.source]
        assert any(question.contains.lower() in chunk.lower() for chunk in chunks), question.id


def test_question_ids_are_unique() -> None:
    ids = [question.id for question in load_questions()]
    assert len(ids) == len(set(ids))


def test_hit_rate() -> None:
    ranks = [1, 3, None, 7]

    assert hit_rate(ranks, 1) == 0.25
    assert hit_rate(ranks, 5) == 0.5
    assert hit_rate(ranks, 10) == 0.75


def test_mean_reciprocal_rank() -> None:
    assert mean_reciprocal_rank([1, 2, None, 4]) == pytest.approx((1 + 0.5 + 0 + 0.25) / 4)


def test_full_run_with_fakes(db, fake_embedder, fake_reranker) -> None:
    questions = load_questions()

    user, sources = load_corpus(db, fake_embedder)
    ranks = evaluate(db, fake_embedder, fake_reranker, user, sources, questions)

    for mode in MODES:
        assert len(ranks[mode]) == len(questions)
    # Exact-term questions are what keyword search is for.
    exact = [ranks["keyword"][q.id] for q in questions if q.kind == "exact"]
    assert hit_rate(exact, 5) >= 0.9
    # Two rerank calls per question: one for each rerank mode.
    assert len(fake_reranker.calls) == 2 * len(questions)
    assert "| hybrid+rerank " in report({"fake-embedding": ranks}, questions)
