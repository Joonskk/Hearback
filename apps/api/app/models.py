"""SQLAlchemy ORM models: one class per table (design doc 6.2)."""

import uuid
from datetime import datetime
from decimal import Decimal

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TSVECTOR, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# Allowed values live in Python so the API, the state machine and the CHECK
# constraints all share one list.
APPLICATION_STATUSES = ("applied", "assessment", "interview", "offer", "rejected", "stale")
EVENT_SOURCES = ("manual", "extension", "email", "system", "agent")
PROPOSAL_DECISIONS = ("approved", "dismissed")
EVENT_TYPES = ("created", "status_changed", "note")
JOB_SOURCES = ("greenhouse", "lever", "ashby", "workday", "manual", "other")
PARSE_STATUSES = ("pending", "parsed", "failed")
DOCUMENT_SOURCE_TYPES = ("job_posting", "resume", "application_note")
INDEX_STATUSES = ("indexed", "failed")
CITIZENSHIPS = ("citizen", "permanent_resident", "neither")
VISA_STATUSES = (
    "f1",
    "f1_cpt",
    "f1_opt",
    "f1_stem_opt",
    "j1",
    "j1_academic_training",
    "h1b",
    "h4",
    "h4_ead",
    "l1",
    "l2",
    "e3",
    "tn",
    "o1",
    "green_card_pending",
    "refugee_or_asylee",
    "asylum_pending",
    "tps",
    "daca",
    "other",
)

EMBEDDING_DIMENSIONS = 1536


def _in_list(column: str, values: tuple[str, ...]) -> str:
    quoted = ", ".join(f"'{v}'" for v in values)
    return f"{column} IN ({quoted})"


class Base(DeclarativeBase):
    # Predictable constraint names make migrations reviewable and reversible.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = _uuid_pk()
    google_sub: Mapped[str] = mapped_column(String(255), unique=True)
    email: Mapped[str] = mapped_column(String(320))
    name: Mapped[str | None] = mapped_column(String(200))
    settings: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))

    __table_args__ = (
        # Case-insensitive uniqueness: Foo@x.com and foo@x.com are one user.
        Index("uq_users_email_lower", func.lower(email), unique=True),
    )


class UserProfile(Base):
    """The user's own answers that postings have rules about. Empty means not answered."""

    __tablename__ = "user_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    work_authorized: Mapped[bool | None] = mapped_column(Boolean)  # in the U.S., right now
    needs_sponsorship: Mapped[bool | None] = mapped_column(Boolean)  # now or in the future
    citizenship: Mapped[str | None] = mapped_column(String(20))  # in the U.S.
    visa_status: Mapped[str | None] = mapped_column(String(20))

    __table_args__ = (
        CheckConstraint(_in_list("citizenship", CITIZENSHIPS), name="citizenship_valid"),
        CheckConstraint(_in_list("visa_status", VISA_STATUSES), name="visa_status_valid"),
    )


class Company(TimestampMixin, Base):
    __tablename__ = "companies"

    id: Mapped[uuid.UUID] = _uuid_pk()
    name: Mapped[str] = mapped_column(String(200))
    domains: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'::text[]"))
    size: Mapped[str | None] = mapped_column(String(50))

    __table_args__ = (Index("uq_companies_name_lower", func.lower(name), unique=True),)


class JobPosting(TimestampMixin, Base):
    __tablename__ = "job_postings"

    id: Mapped[uuid.UUID] = _uuid_pk()
    company_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("companies.id", ondelete="RESTRICT"), index=True
    )
    title: Mapped[str] = mapped_column(String(300))
    url: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(20), server_default="manual")
    description: Mapped[str | None] = mapped_column(Text)
    company: Mapped[Company] = relationship()

    __table_args__ = (
        CheckConstraint(_in_list("source", JOB_SOURCES), name="source_valid"),
        Index("uq_job_postings_url", "url", unique=True, postgresql_where=text("url IS NOT NULL")),
    )


class Application(TimestampMixin, Base):
    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = _uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    job_posting_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("job_postings.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[str] = mapped_column(String(20), server_default="applied")
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_event_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    location: Mapped[str | None] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    job_posting: Mapped[JobPosting] = relationship()
    events: Mapped[list["ApplicationEvent"]] = relationship(
        order_by="ApplicationEvent.occurred_at.desc()",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    __table_args__ = (
        CheckConstraint(_in_list("status", APPLICATION_STATUSES), name="status_valid"),
        # One application per user per posting.
        UniqueConstraint("user_id", "job_posting_id"),
        # Matches the dashboard query: "my applications, newest first".
        Index("ix_applications_user_applied_at", "user_id", applied_at.desc()),
        # Matches the daily stale scan: "applied, no event for 30 days".
        Index("ix_applications_status_last_event_at", "status", "last_event_at"),
    )


class ApplicationEvent(Base):
    __tablename__ = "application_events"

    id: Mapped[uuid.UUID] = _uuid_pk()
    application_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE")
    )
    type: Mapped[str] = mapped_column(String(20))
    from_status: Mapped[str | None] = mapped_column(String(20))
    to_status: Mapped[str | None] = mapped_column(String(20))
    source: Mapped[str] = mapped_column(String(20))
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    details: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))

    __table_args__ = (
        CheckConstraint(_in_list("type", EVENT_TYPES), name="type_valid"),
        CheckConstraint(_in_list("source", EVENT_SOURCES), name="source_valid"),
        Index("ix_application_events_app_occurred", "application_id", "occurred_at"),
    )


class Resume(TimestampMixin, Base):
    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = _uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # The user's own label, e.g. "SWE resume". Unique per user (ignoring case).
    name: Mapped[str] = mapped_column(String(100))
    s3_key: Mapped[str] = mapped_column(Text)
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    parse_status: Mapped[str] = mapped_column(String(20), server_default="pending")
    parsed_profile: Mapped[dict | None] = mapped_column(JSONB)
    # Set by POST /resumes/{id}/complete once the file is confirmed in S3.
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Plain text pulled out of the PDF; reused later for search (Phase 2).
    extracted_text: Mapped[str | None] = mapped_column(Text)
    # Why parsing failed, in words the user can act on. NULL unless parse_status is "failed".
    parse_error: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint(_in_list("parse_status", PARSE_STATUSES), name="parse_status_valid"),
        # No two finished resumes of one user can share a name; "SWE Resume" and
        # "swe resume" count as the same. Unfinished uploads don't count, so an
        # abandoned upload never blocks a name.
        Index(
            "uq_resumes_user_name",
            "user_id",
            func.lower(name),
            unique=True,
            postgresql_where=uploaded_at.is_not(None),
        ),
    )


class Document(TimestampMixin, Base):
    """One indexed source (a posting description, a resume or an application's notes).

    The knowledge base is a copy derived from those rows, so it can always be rebuilt.
    """

    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = _uuid_pk()
    source_type: Mapped[str] = mapped_column(String(20))
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64))
    embedding_model: Mapped[str] = mapped_column(String(50))
    index_status: Mapped[str] = mapped_column(String(20))
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    chunks: Mapped[list["Chunk"]] = relationship(
        order_by="Chunk.chunk_index",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    __table_args__ = (
        CheckConstraint(_in_list("source_type", DOCUMENT_SOURCE_TYPES), name="source_type_valid"),
        CheckConstraint(_in_list("index_status", INDEX_STATUSES), name="index_status_valid"),
        # One document per source.
        UniqueConstraint("source_type", "source_id"),
    )


class Chunk(Base):
    """A search-sized piece of a document, with its embedding and keyword index."""

    __tablename__ = "chunks"

    id: Mapped[uuid.UUID] = _uuid_pk()
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    chunk_index: Mapped[int] = mapped_column(Integer)
    section: Mapped[str | None] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIMENSIONS))
    search_vector: Mapped[str] = mapped_column(
        TSVECTOR, Computed("to_tsvector('english', content)", persisted=True)
    )

    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index"),
        # Vector search: nearest embeddings by cosine distance.
        Index(
            "ix_chunks_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        # Keyword search over search_vector.
        Index("ix_chunks_search_vector", "search_vector", postgresql_using="gin"),
    )


class AgentRun(Base):
    """One question to the agent and its answer. Also counted for the daily limit."""

    __tablename__ = "agent_runs"

    id: Mapped[uuid.UUID] = _uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # A follow-up has the same conversation_id as the questions before it.
    conversation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    question: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(100))
    # Saved when the run ends. A run without an answer failed or was cut off.
    answer: Mapped[str | None] = mapped_column(Text)
    model_calls: Mapped[int | None] = mapped_column(Integer)
    cost: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))  # dollars
    stopped_early: Mapped[bool | None] = mapped_column(Boolean)
    # What the page showed below the answer, so a follow-up can say "the second one".
    shown_lists: Mapped[list | None] = mapped_column(JSONB)

    steps: Mapped[list["AgentStep"]] = relationship(order_by="AgentStep.position")
    proposals: Mapped[list["AgentProposal"]] = relationship(order_by="AgentProposal.position")

    __table_args__ = (
        Index("ix_agent_runs_user_created", "user_id", "created_at"),
        Index("ix_agent_runs_conversation_created", "conversation_id", "created_at"),
    )


class AgentStep(Base):
    """One tool call of a run: what Claude asked for and what it got back."""

    __tablename__ = "agent_steps"

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agent_runs.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    tool: Mapped[str] = mapped_column(String(100))
    arguments: Mapped[dict] = mapped_column(JSONB)
    result: Mapped[list | str] = mapped_column(JSONB)
    failed: Mapped[bool] = mapped_column(Boolean)

    __table_args__ = (UniqueConstraint("run_id", "position"),)


class AgentProposal(Base):
    """A status change the agent suggested. Nothing changes until the user approves it."""

    __tablename__ = "agent_proposals"

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agent_runs.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    application_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    from_status: Mapped[str] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20))
    decision: Mapped[str | None] = mapped_column(String(20))  # empty until the user decides
    application: Mapped[Application] = relationship()

    __table_args__ = (
        CheckConstraint(_in_list("decision", PROPOSAL_DECISIONS), name="decision_valid"),
        UniqueConstraint("run_id", "position"),
    )
