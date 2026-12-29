"""Shared test setup.

Every test run creates a fresh `<db>_test` database next to the dev database,
migrates it to the latest version, and drops it at the end. Dev data is never
touched.
"""

import hashlib
import math
import re
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import boto3
import jwt
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from moto import mock_aws
from pydantic import Field
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from alembic import command
from app.agent.graph import get_agent_model
from app.config import settings
from app.db import get_session
from app.knowledge.answer import AnswerError, AnswerPart, GeneratedAnswer, get_answerer
from app.knowledge.embeddings import EmbeddingError, get_embedder
from app.knowledge.rerank import RerankError, RerankResult, get_reranker
from app.knowledge.search import SearchHit
from app.llm import ProfileExtractionError, get_resume_parser
from app.main import app
from app.models import EMBEDDING_DIMENSIONS
from app.schemas import ResumeHeader, ResumeProfile
from app.storage import get_s3

API_DIR = Path(__file__).resolve().parent.parent

DEV_URL = make_url(settings.database_url)
TEST_DB_NAME = f"{DEV_URL.database}_test"
TEST_URL = DEV_URL.set(database=TEST_DB_NAME)


@pytest.fixture
def s3_client(monkeypatch) -> Iterator:
    """A fake S3 with an empty resume bucket, swapped in for the real client."""
    # Fake credentials so boto3 never looks for (or uses) your real AWS login.
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    # Leftovers from `aws login` / `export-credentials` in your terminal would
    # override the fakes (and expire after 12 h), so remove them for the test.
    monkeypatch.delenv("AWS_CREDENTIAL_EXPIRATION", raising=False)
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    with mock_aws():
        client = boto3.client("s3", region_name=settings.aws_region)
        client.create_bucket(
            Bucket=settings.s3_bucket,
            CreateBucketConfiguration={"LocationConstraint": settings.aws_region},
        )
        app.dependency_overrides[get_s3] = lambda: client
        yield client
        app.dependency_overrides.pop(get_s3, None)


@pytest.fixture(scope="session")
def alembic_cfg() -> Config:
    cfg = Config(str(API_DIR / "alembic.ini"))
    # alembic.ini is read by configparser, where "%" is special, so escape it.
    url = TEST_URL.render_as_string(hide_password=False).replace("%", "%%")
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


@pytest.fixture(scope="session")
def engine(alembic_cfg: Config) -> Iterator[Engine]:
    # Connect to the built-in "postgres" database to create/drop the test database.
    admin = create_engine(DEV_URL.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{TEST_DB_NAME}" WITH (FORCE)'))
        conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))

    command.upgrade(alembic_cfg, "head")
    test_engine = create_engine(TEST_URL)
    yield test_engine

    test_engine.dispose()
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{TEST_DB_NAME}" WITH (FORCE)'))
    admin.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """A session whose changes are rolled back when the test ends."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """HTTP client for the app, using the test session instead of the dev database."""
    app.dependency_overrides[get_session] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def make_token():
    def _make(
        sub: str = "sub-a",
        email: str = "a@example.com",
        *,
        aud: str = settings.jwt_audience,
        exp_in: int = 300,
        secret: str = settings.jwt_secret,
    ) -> str:
        now = int(time.time())
        payload = {"sub": sub, "email": email, "aud": aud, "iat": now, "exp": now + exp_in}
        return jwt.encode(payload, secret, algorithm="HS256")

    return _make


@pytest.fixture
def headers_for(make_token):
    def _headers(sub: str = "sub-a") -> dict[str, str]:
        token = make_token(sub=sub, email=f"{sub}@example.com")
        return {"Authorization": f"Bearer {token}"}

    return _headers


class FakeResumeParser:
    """Stands in for the real LLM: instant, free, and does what the test says."""

    def __init__(self) -> None:
        self.profile = ResumeProfile(
            is_resume=True, header=ResumeHeader(name="Jane Doe"), skills=["Python", "FastAPI"]
        )
        self.error: ProfileExtractionError | None = None
        self.calls: list[str] = []  # the text it was given, one entry per call

    def extract_profile(self, resume_text: str) -> ResumeProfile:
        self.calls.append(resume_text)
        if self.error is not None:
            raise self.error
        return self.profile


@pytest.fixture(autouse=True)
def fake_parser() -> Iterator[FakeResumeParser]:
    """Used by every test automatically, so no test can ever call the real LLM."""
    parser = FakeResumeParser()
    app.dependency_overrides[get_resume_parser] = lambda: parser
    yield parser
    app.dependency_overrides.pop(get_resume_parser, None)


def fake_vector(text: str) -> list[float]:
    """A stand-in embedding: each word adds 1 to a slot picked by its hash.

    Texts that share words get similar vectors, so search tests behave sensibly,
    and the same text always gives the same vector.
    """
    vector = [0.0] * EMBEDDING_DIMENSIONS
    for word in re.findall(r"\w+", text.lower()):
        slot = int(hashlib.sha256(word.encode()).hexdigest(), 16) % EMBEDDING_DIMENSIONS
        vector[slot] += 1.0
    length = math.sqrt(sum(value * value for value in vector))
    if length == 0:
        vector[0] = 1.0  # no words at all: any fixed direction will do
        return vector
    return [value / length for value in vector]


class FakeEmbedder:
    """Stands in for OpenAI: instant, free, offline, and records every call."""

    model = "fake-embedding"

    def __init__(self) -> None:
        self.error: EmbeddingError | None = None
        self.calls: list[list[str]] = []  # the texts of each embed_documents call

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(texts)
        if self.error is not None:
            raise self.error
        return [fake_vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return fake_vector(text)


@pytest.fixture(autouse=True)
def fake_embedder() -> Iterator[FakeEmbedder]:
    """Used by every test automatically, so no test can ever call the real API."""
    embedder = FakeEmbedder()
    app.dependency_overrides[get_embedder] = lambda: embedder
    yield embedder
    app.dependency_overrides.pop(get_embedder, None)


class FakeReranker:
    """Stands in for Cohere: scores each document by how many query words it has."""

    model = "fake-rerank"

    def __init__(self) -> None:
        self.error: RerankError | None = None
        self.calls: list[list[str]] = []  # the documents of each call

    def rerank(self, query: str, documents: list[str], top_n: int) -> list[RerankResult]:
        self.calls.append(documents)
        if self.error is not None:
            raise self.error
        query_words = set(re.findall(r"\w+", query.lower()))
        results = []
        for index, document in enumerate(documents):
            document_words = set(re.findall(r"\w+", document.lower()))
            shared = len(query_words & document_words)
            results.append(RerankResult(index=index, score=shared / max(len(query_words), 1)))
        # sorted() keeps the original order for equal scores, so ties stay put.
        results = sorted(results, key=lambda result: result.score, reverse=True)
        return results[:top_n]


@pytest.fixture(autouse=True)
def fake_reranker() -> Iterator[FakeReranker]:
    """Used by every test automatically, so no test can ever call the real API."""
    reranker = FakeReranker()
    app.dependency_overrides[get_reranker] = lambda: reranker
    yield reranker
    app.dependency_overrides.pop(get_reranker, None)


class FakeAnswerer:
    """Stands in for Claude: answers with the best hit's text and cites it."""

    model = "fake-answer"

    def __init__(self) -> None:
        self.error: AnswerError | None = None
        self.calls: list[tuple[str, list[SearchHit]]] = []

    def answer(self, question: str, hits: list[SearchHit]) -> GeneratedAnswer:
        self.calls.append((question, hits))
        if self.error is not None:
            raise self.error
        return GeneratedAnswer(
            parts=[AnswerPart(text=f"From your documents: {hits[0].content}", cited=[0])],
            input_tokens=100,
            output_tokens=20,
        )


@pytest.fixture(autouse=True)
def fake_answerer() -> Iterator[FakeAnswerer]:
    """Used by every test automatically, so no test can ever call the real API."""
    answerer = FakeAnswerer()
    app.dependency_overrides[get_answerer] = lambda: answerer
    yield answerer
    app.dependency_overrides.pop(get_answerer, None)


class ScriptedModel(BaseChatModel):
    """Stands in for Claude: returns the test's replies in order and records each call.

    A reply is an AIMessage to return, or an error to raise.
    """

    replies: list[Any] = Field(default_factory=list)
    calls: list[tuple[list[BaseMessage], dict[str, Any]]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        self.calls.append((messages, kwargs))
        reply = self.replies[len(self.calls) - 1]
        if isinstance(reply, Exception):
            raise reply
        return ChatResult(generations=[ChatGeneration(message=reply)])


@pytest.fixture(autouse=True)
def fake_agent_model() -> Iterator[ScriptedModel]:
    """Used by every test automatically, so no test can ever call the real API."""
    model = ScriptedModel()
    app.dependency_overrides[get_agent_model] = lambda: model
    yield model
    app.dependency_overrides.pop(get_agent_model, None)
