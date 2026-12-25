"""Keeping the knowledge base in sync with postings, resumes and notes.

Indexing runs inside the request, right after the source is saved. Lambda can
freeze the process as soon as the response is sent, so work left for later might
never run. If embedding fails, the user's save still succeeds: the document is
marked failed and `python -m app.reindex` fixes it later.
"""

import hashlib
import logging
import uuid
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.knowledge.chunking import TextChunk, chunk_note, chunk_posting, chunk_resume
from app.knowledge.embeddings import Embedder, EmbeddingError
from app.models import Application, Chunk, Document, JobPosting, Resume
from app.schemas import ResumeProfile

logger = logging.getLogger(__name__)

IndexResult = Literal["indexed", "unchanged", "failed", "removed", "empty"]


def index_posting(session: Session, embedder: Embedder, posting: JobPosting) -> IndexResult:
    chunks = chunk_posting(posting.description or "")
    title = f"{posting.company.name} · {posting.title}"
    return _index(session, embedder, "job_posting", posting.id, None, title, chunks)


def index_resume(session: Session, embedder: Embedder, resume: Resume) -> IndexResult:
    profile = None
    if resume.parsed_profile is not None:
        profile = ResumeProfile.model_validate(resume.parsed_profile)
    chunks = chunk_resume(profile, resume.extracted_text)
    title = f"Resume · {resume.name}"
    return _index(session, embedder, "resume", resume.id, resume.user_id, title, chunks)


def index_application_notes(
    session: Session, embedder: Embedder, application: Application
) -> IndexResult:
    posting = application.job_posting
    chunks = chunk_note(application.notes or "")
    title = f"Notes · {posting.company.name} · {posting.title}"
    return _index(
        session, embedder, "application_note", application.id, application.user_id, title, chunks
    )


def delete_documents(session: Session, source_type: str, source_id: uuid.UUID) -> None:
    """Remove a source's document (its chunks go with it). The caller commits.

    source_id has no foreign key, so code that deletes a source must call this.
    """
    session.execute(
        delete(Document).where(Document.source_type == source_type, Document.source_id == source_id)
    )


def text_with_header(title: str, section: str | None, content: str) -> str:
    """A chunk with a short header, for the embedding model and the reranker.

    A chunk like "3+ years of Go" doesn't say which job it's about; the header puts
    that back. Only the models see the header; chunks.content stays clean.
    """
    header = title if section is None else f"{title} · {section}"
    return f"{header}\n\n{content}"


def _index(
    session: Session,
    embedder: Embedder,
    source_type: str,
    source_id: uuid.UUID,
    user_id: uuid.UUID | None,
    title: str,
    chunks: list[TextChunk],
) -> IndexResult:
    document = session.scalar(
        select(Document).where(Document.source_type == source_type, Document.source_id == source_id)
    )

    if len(chunks) == 0:
        # Nothing to search (e.g. the notes were cleared): drop any old document.
        if document is None:
            return "empty"
        session.delete(document)
        session.commit()
        return "removed"

    texts = [text_with_header(title, chunk.section, chunk.content) for chunk in chunks]
    content_hash = hashlib.sha256("\n\n".join(texts).encode()).hexdigest()

    if (
        document is not None
        and document.index_status == "indexed"
        and document.content_hash == content_hash
        and document.embedding_model == embedder.model
    ):
        return "unchanged"  # exactly what's stored already: no API call

    # Call the API before touching the database, so a slow or failed call never
    # leaves a half-written document behind.
    vectors: list[list[float]] | None = None
    try:
        vectors = embedder.embed_documents(texts)
    except EmbeddingError as exc:
        logger.warning("indexing %s %s failed: %s", source_type, source_id, exc)

    if document is None:
        document = Document(source_type=source_type, source_id=source_id, user_id=user_id)
        session.add(document)
    document.title = title
    document.content_hash = content_hash
    document.embedding_model = embedder.model

    # Remove the old chunks first. SQLAlchemy runs inserts before deletes in one
    # flush, so a new chunk 0 would clash with the old chunk 0 on the unique constraint.
    document.chunks.clear()

    if vectors is None:
        # No chunks, so search never returns text that no longer matches the source.
        document.index_status = "failed"
        document.indexed_at = None
        session.commit()
        return "failed"

    document.index_status = "indexed"
    document.indexed_at = datetime.now(UTC)
    session.flush()
    document.chunks = [
        Chunk(chunk_index=index, section=chunk.section, content=chunk.content, embedding=vector)
        for index, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True))
    ]
    session.commit()
    return "indexed"
