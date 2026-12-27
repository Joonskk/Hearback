"""The answer eval, run end to end with the fake embedder, reranker and answerer.

The real eval needs OpenAI, Cohere and Anthropic keys (`uv run python -m evals.answers`).
"""

import uuid

from app.knowledge.answer import AnswerPart, GeneratedAnswer
from app.knowledge.search import SearchHit
from evals.answers import (
    MyJobsQuestion,
    eval_questions,
    evaluate,
    evaluate_my_jobs,
    my_jobs_questions,
    report,
    run_my_jobs,
)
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
    my_jobs_asked = my_jobs_questions(sources)
    my_jobs = evaluate_my_jobs(
        db, fake_embedder, fake_reranker, [fake_answerer], user, my_jobs_asked
    )
    markdown = report(top_scores, outcomes, questions, my_jobs, my_jobs_asked)
    assert "| fake-answer " in markdown
    assert "## Not-found cutoff" in markdown
    assert "jobs vs resume" in markdown


def make_hit(source_type: str) -> SearchHit:
    return SearchHit(
        chunk_id=uuid.uuid4(),
        source_type=source_type,
        source_id=uuid.uuid4(),
        title="Acme",
        section=None,
        content="Python",
        score=0.9,
        reranked=True,
    )


class CitingAnswerer:
    """Answers with fixed citations."""

    model = "citing"

    def __init__(self, cited: list[int]) -> None:
        self.cited = cited

    def answer(self, question: str, hits: list[SearchHit]) -> GeneratedAnswer:
        parts = [AnswerPart(text="Acme.", cited=self.cited)]
        return GeneratedAnswer(parts=parts, input_tokens=0, output_tokens=0)


def test_my_jobs_grading() -> None:
    posting, resume = make_hit("job_posting"), make_hit("resume")
    hits = [posting, resume]
    question = MyJobsQuestion(
        id="m", question="?", expected={posting.source_id}, about_resume=False
    )

    assert run_my_jobs(CitingAnswerer([0]), question, hits).passed is True
    assert run_my_jobs(CitingAnswerer([0, 1]), question, hits).passed is False  # used a resume
    assert run_my_jobs(CitingAnswerer([]), question, hits).passed is False  # missed the job
