"""Database work for resumes. The file itself lives in S3; this table only records it."""

import uuid
from datetime import UTC, datetime

from botocore.client import BaseClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import storage
from app.errors import APIError
from app.knowledge import indexing
from app.knowledge.embeddings import Embedder
from app.llm import ProfileExtractionError, ResumeParser
from app.models import Resume, User
from app.pdf import PdfTextError, extract_text
from app.schemas import MAX_RESUME_BYTES, ResumeRename, ResumeUploadRequest


def create_upload(
    session: Session, s3_client: BaseClient, user: User, data: ResumeUploadRequest
) -> tuple[Resume, str]:
    _check_name_is_free(session, user, data.name)
    resume_id = uuid.uuid4()
    resume = Resume(
        id=resume_id,
        user_id=user.id,
        name=data.name,
        s3_key=f"resumes/{user.id}/{resume_id}.pdf",
        filename=data.filename,
        content_type=data.content_type,
        size_bytes=data.size_bytes,
    )
    session.add(resume)
    session.commit()

    url = storage.presigned_put_url(s3_client, resume.s3_key, data.content_type, data.size_bytes)
    return resume, url


def get_resume(session: Session, user: User, resume_id: uuid.UUID) -> Resume:
    resume = session.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id))
    if resume is None:
        # Same answer for "doesn't exist" and "someone else's": don't reveal which.
        raise APIError(404, "not_found", "Resume not found")
    return resume


def complete_upload(
    session: Session,
    s3_client: BaseClient,
    parser: ResumeParser,
    embedder: Embedder,
    user: User,
    resume_id: uuid.UUID,
) -> Resume:
    resume = get_resume(session, user, resume_id)
    if resume.uploaded_at is not None:
        return resume  # calling complete twice is harmless

    size = storage.object_size(s3_client, resume.s3_key)
    if size is None:
        raise APIError(409, "upload_missing", "The file hasn't reached storage yet")
    if size > MAX_RESUME_BYTES:
        raise APIError(422, "file_too_large", "Resumes can be at most 5 MB")

    resume.size_bytes = size
    resume.uploaded_at = datetime.now(UTC)
    try:
        session.commit()
    except IntegrityError as exc:
        # Another upload with the same name finished first (two tabs, same name).
        session.rollback()
        raise _name_taken(resume.name) from exc

    # Synchronous for now: the request waits for parsing (a queue comes in Phase 4).
    _parse(session, s3_client, parser, resume)
    indexing.index_resume(session, embedder, resume)
    return resume


def _parse(session: Session, s3_client: BaseClient, parser: ResumeParser, resume: Resume) -> None:
    """Fill in parsed_profile, or mark the resume failed with a message. Never raises."""
    try:
        text = extract_text(storage.download(s3_client, resume.s3_key))
        resume.extracted_text = text
        profile = parser.extract_profile(text)
    except (PdfTextError, ProfileExtractionError) as exc:
        resume.parse_status = "failed"
        resume.parse_error = str(exc)
    else:
        resume.parse_status = "parsed"
        resume.parse_error = None
        resume.parsed_profile = profile.model_dump()
    session.commit()


def rename_resume(
    session: Session, embedder: Embedder, user: User, resume_id: uuid.UUID, data: ResumeRename
) -> Resume:
    resume = get_resume(session, user, resume_id)
    _check_name_is_free(session, user, data.name, except_id=resume.id)
    resume.name = data.name
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise _name_taken(data.name) from exc
    # The name is in every chunk's header, so the embeddings change with it.
    indexing.index_resume(session, embedder, resume)
    return resume


def delete_resume(
    session: Session, s3_client: BaseClient, user: User, resume_id: uuid.UUID
) -> None:
    """Delete a resume everywhere: its row, its indexed chunks and its PDF.

    S3 can't join a database transaction, so the order matters. The database deletes
    are sent first but not committed, then the file is deleted, then we commit. If S3
    fails, the rollback brings everything back and the user can try again.
    """
    resume = get_resume(session, user, resume_id)
    indexing.delete_documents(session, "resume", resume.id)
    s3_key = resume.s3_key
    session.delete(resume)
    session.flush()  # a database error shows up here, while the file still exists

    try:
        storage.delete(s3_client, s3_key)
    except storage.StorageError as exc:
        session.rollback()
        raise APIError(
            503, "storage_unavailable", "Couldn't delete the resume. Please try again."
        ) from exc
    session.commit()


def _check_name_is_free(
    session: Session, user: User, name: str, except_id: uuid.UUID | None = None
) -> None:
    """Raise 409 if another finished resume of this user has this name (ignoring case).

    The unique index in the database is the real guarantee; this check just gives a
    friendly error before anything is uploaded.
    """
    query = select(Resume.id).where(
        Resume.user_id == user.id,
        Resume.uploaded_at.is_not(None),
        func.lower(Resume.name) == name.lower(),
    )
    if except_id is not None:
        query = query.where(Resume.id != except_id)
    if session.scalar(query) is not None:
        raise _name_taken(name)


def _name_taken(name: str) -> APIError:
    return APIError(409, "resume_name_taken", f'You already have a resume named "{name}"')


def list_resumes(session: Session, user: User) -> list[Resume]:
    # Only finished uploads; a URL that was never used shouldn't show up as a resume.
    return list(
        session.scalars(
            select(Resume)
            .where(Resume.user_id == user.id, Resume.uploaded_at.is_not(None))
            .order_by(Resume.uploaded_at.desc())
        )
    )
