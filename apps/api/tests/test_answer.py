"""Answers with citations: numbering sources, the not-found path, and the
Claude call itself (with a stub client, never the real API).

The embedder, reranker and answerer are the fakes from conftest.py.
"""

import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import anthropic
import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.knowledge.answer import (
    NOT_FOUND,
    NOT_FOUND_REPLY,
    RESUME_CHUNKS,
    AnswerError,
    AnswerPart,
    ClaudeAnswerer,
    GeneratedAnswer,
    with_citations,
)
from app.knowledge.rerank import RerankError
from app.knowledge.search import SearchHit
from app.models import AskLog, User
from app.schemas import ProjectItem, ResumeHeader, ResumeProfile
from tests.test_resume_parsing import RESUME_TEXT, make_pdf, upload

KAFKA_POSTING = (
    "About the role\n"
    "You'll build payment APIs used by millions of businesses.\n"
    "\n"
    "Requirements\n"
    "- Experience with Kafka streaming\n"
)


def make_hit(content: str) -> SearchHit:
    return SearchHit(
        chunk_id=uuid.uuid4(),
        source_type="job_posting",
        source_id=uuid.uuid4(),
        title="Acme · Backend Intern",
        section="Requirements",
        content=content,
        score=0.9,
        reranked=True,
    )


def ask(client, headers, question: str):
    return client.post("/ask", json={"question": question}, headers=headers)


def create_application(client, headers, **fields) -> None:
    body = {"company_name": "Acme", "title": "Backend Intern", **fields}
    response = client.post("/applications", json=body, headers=headers)
    assert response.status_code == 201, response.text


def test_sources_are_numbered_in_the_order_they_are_cited() -> None:
    hits = [make_hit("a"), make_hit("b"), make_hit("c")]
    generated = GeneratedAnswer(
        parts=[
            AnswerPart(text="Two jobs use Go.", cited=[2, 0]),
            AnswerPart(text=" One is remote.", cited=[0]),
            AnswerPart(text=" Good luck!", cited=[]),
        ],
        input_tokens=0,
        output_tokens=0,
    )

    result = with_citations(generated, hits)

    assert result.answer == "Two jobs use Go.[1][2] One is remote.[2] Good luck!"
    assert result.sources == [hits[2], hits[0]]
    assert result.found is True


def test_an_answer_without_citations_is_not_found() -> None:
    generated = GeneratedAnswer(
        parts=[AnswerPart(text="I couldn't find that in your documents.", cited=[])],
        input_tokens=0,
        output_tokens=0,
    )

    result = with_citations(generated, [make_hit("a")])

    assert result.found is False
    assert result.sources == []


def test_not_found_reply_becomes_the_not_found_message() -> None:
    generated = GeneratedAnswer(
        parts=[AnswerPart(text=NOT_FOUND_REPLY, cited=[])], input_tokens=0, output_tokens=0
    )

    result = with_citations(generated, [make_hit("a")])

    assert result.answer == NOT_FOUND
    assert result.found is False


def test_ask_answers_with_sources(client, headers_for, fake_answerer) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)

    response = ask(client, headers, "kafka streaming")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["found"] is True
    assert body["answer"] == "From your documents: - Experience with Kafka streaming[1]"
    assert body["sources"][0]["number"] == 1
    assert body["sources"][0]["title"] == "Acme · Backend Intern"
    assert body["sources"][0]["section"] == "Requirements"
    assert len(fake_answerer.calls) == 1


def test_a_resume_cannot_crowd_out_the_postings(
    client, headers_for, s3_client, fake_parser, fake_answerer
) -> None:
    headers = headers_for()
    projects = [
        ProjectItem(name=f"Python project {n}", bullets=["Python kafka streaming"])
        for n in range(30)
    ]
    fake_parser.profile = ResumeProfile(
        is_resume=True, header=ResumeHeader(name="Jane Doe"), projects=projects
    )
    upload(client, headers, s3_client, make_pdf(RESUME_TEXT))
    create_application(client, headers, description=KAFKA_POSTING)

    ask(client, headers, "python kafka streaming")

    hits = fake_answerer.calls[0][1]
    types = [hit.source_type for hit in hits]
    assert types.count("resume") == RESUME_CHUNKS
    assert "Kafka" in hits[0].content
    assert hits[0].source_type == "job_posting"


def test_nothing_indexed_skips_claude(client, headers_for, fake_answerer) -> None:
    body = ask(client, headers_for(), "kafka").json()

    assert body == {"answer": NOT_FOUND, "found": False, "sources": []}
    assert fake_answerer.calls == []


def test_weak_matches_skip_claude(client, headers_for, fake_answerer) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)

    # The fake reranker scores by shared words: none of these are in the posting.
    body = ask(client, headers, "dress code and parking").json()

    assert body["found"] is False
    assert body["answer"] == NOT_FOUND
    assert fake_answerer.calls == []


def test_claude_still_answers_when_rerank_fails(
    client, headers_for, fake_reranker, fake_answerer
) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)
    fake_reranker.error = RerankError("Cohere is down")

    body = ask(client, headers, "kafka").json()

    # Merged scores are far below the cutoff, but they aren't reranker scores.
    assert body["found"] is True
    assert len(fake_answerer.calls) == 1


def test_answer_failure_is_a_503(client, headers_for, fake_answerer) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)
    fake_answerer.error = AnswerError("Claude is down")

    response = ask(client, headers, "kafka streaming")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "answer_failed"


def test_blank_question_is_rejected(client, headers_for) -> None:
    assert ask(client, headers_for(), "   ").status_code == 422


def test_ask_requires_sign_in(client) -> None:
    assert client.post("/ask", json={"question": "kafka"}).status_code == 401


def test_each_question_is_logged_without_its_text(client, headers_for, db: Session) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)

    ask(client, headers, "kafka streaming")
    ask(client, headers, "dress code and parking")

    logs = db.scalars(select(AskLog).order_by(AskLog.found)).all()
    assert [log.found for log in logs] == [False, True]


def test_daily_limit(client, headers_for, fake_answerer, monkeypatch) -> None:
    monkeypatch.setattr(settings, "ask_daily_limit", 2)
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)

    assert ask(client, headers, "kafka streaming").status_code == 200
    assert ask(client, headers, "kafka streaming").status_code == 200
    response = ask(client, headers, "kafka streaming")

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "ask_limit_reached"
    assert len(fake_answerer.calls) == 2  # the third question never reached Claude


def test_questions_older_than_a_day_do_not_count(
    client, headers_for, db: Session, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "ask_daily_limit", 1)
    headers = headers_for("sub-a")
    create_application(client, headers, description=KAFKA_POSTING)
    user = db.scalar(select(User).where(User.google_sub == "sub-a"))
    two_days_ago = datetime.now(UTC) - timedelta(days=2)
    db.add(AskLog(user_id=user.id, found=True, created_at=two_days_ago))
    db.commit()

    assert ask(client, headers, "kafka streaming").status_code == 200


def test_the_limit_is_per_user(client, headers_for, monkeypatch) -> None:
    monkeypatch.setattr(settings, "ask_daily_limit", 1)
    headers_a = headers_for("sub-a")
    headers_b = headers_for("sub-b")

    assert ask(client, headers_a, "kafka").status_code == 200
    assert ask(client, headers_b, "kafka").status_code == 200


def test_failed_answers_are_not_logged(client, headers_for, db: Session, fake_answerer) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)
    fake_answerer.error = AnswerError("Claude is down")

    ask(client, headers, "kafka streaming")

    assert db.scalar(select(func.count()).select_from(AskLog)) == 0


class StubMessages:
    """Returns a canned response shaped like the Messages API's."""

    def __init__(self, response: SimpleNamespace) -> None:
        self.response = response
        self.kwargs: dict = {}

    def create(self, **kwargs) -> SimpleNamespace:
        self.kwargs = kwargs
        return self.response


def claude_response(stop_reason: str = "end_turn") -> SimpleNamespace:
    citation = SimpleNamespace(type="search_result_location", search_result_index=1)
    return SimpleNamespace(
        model="claude-test",
        stop_reason=stop_reason,
        usage=SimpleNamespace(input_tokens=1200, output_tokens=80),
        content=[
            SimpleNamespace(type="thinking", thinking=""),
            SimpleNamespace(type="text", text="Acme uses Kafka.", citations=[citation]),
            SimpleNamespace(type="text", text=" Want more?", citations=None),
        ],
    )


def answerer_with(response: SimpleNamespace) -> tuple[ClaudeAnswerer, StubMessages]:
    answerer = ClaudeAnswerer(model="claude-test")
    stub = StubMessages(response)
    answerer.client = SimpleNamespace(messages=stub)  # type: ignore[assignment]
    return answerer, stub


def test_claude_answerer_reads_text_and_citations() -> None:
    answerer, stub = answerer_with(claude_response())
    hits = [make_hit("Python"), make_hit("Kafka streaming")]

    generated = answerer.answer("which job uses kafka?", hits)

    assert generated.parts == [
        AnswerPart(text="Acme uses Kafka.", cited=[1]),
        AnswerPart(text=" Want more?", cited=[]),
    ]
    assert (generated.input_tokens, generated.output_tokens) == (1200, 80)
    # Each hit becomes a search result with citations on, and the question comes last.
    content = stub.kwargs["messages"][0]["content"]
    assert content[0]["type"] == "search_result"
    assert content[0]["title"] == "Acme · Backend Intern · Requirements"
    assert content[0]["content"] == [{"type": "text", "text": "Python"}]
    assert content[0]["citations"] == {"enabled": True}
    assert content[-1] == {"type": "text", "text": "which job uses kafka?"}


def test_claude_answerer_rejects_incomplete_answers() -> None:
    answerer, _ = answerer_with(claude_response(stop_reason="max_tokens"))

    with pytest.raises(AnswerError):
        answerer.answer("which job uses kafka?", [make_hit("Kafka")])


class FailingMessages:
    def create(self, **kwargs) -> SimpleNamespace:
        request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
        raise anthropic.APIConnectionError(request=request)


def test_claude_api_errors_become_answer_errors() -> None:
    answerer = ClaudeAnswerer(model="claude-test")
    answerer.client = SimpleNamespace(messages=FailingMessages())  # type: ignore[assignment]

    with pytest.raises(AnswerError):
        answerer.answer("which job uses kafka?", [make_hit("Kafka")])
