"""The answer eval, run end to end with the fake embedder, reranker and answerer.

The real eval needs OpenAI, Cohere and Anthropic keys (`uv run python -m evals.answers`).
"""

from evals.answers import eval_questions, evaluate, report
from evals.retrieval import load_corpus, load_json, load_questions


def test_unanswerable_ids_are_unique_and_new() -> None:
    ids = [item["id"] for item in load_json("unanswerable.json")]
    answerable_ids = {question.id for question in load_questions()}

    assert len(ids) == len(set(ids))
    assert answerable_ids.isdisjoint(ids)


def test_full_run_with_fakes(db, fake_embedder, fake_reranker, fake_answerer) -> None:
    user, sources = load_corpus(db, fake_embedder)
    questions = eval_questions(sources)

    top_scores, outcomes = evaluate(
        db, fake_embedder, fake_reranker, [fake_answerer], user, questions
    )

    assert len(top_scores) == len(questions)
    assert len(outcomes["fake-answer"]) == len(questions)
    # The fake always cites the top chunk, so it never says "not found".
    assert all(outcome.found for outcome in outcomes["fake-answer"].values())
    markdown = report(top_scores, outcomes, questions)
    assert "| fake-answer " in markdown
    assert "## Not-found cutoff" in markdown
