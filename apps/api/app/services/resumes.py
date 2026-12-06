"""Database work for resumes. The file itself lives in S3; this table only records it."""

import uuid
from datetime import UTC, datetime

from botocore.client import BaseClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import storage
from app.errors import APIError
from app.models import Resume, User
from app.schemas import MAX_RESUME_BYTES, ResumeUploadRequest


def create_upload(
    session: Session, s3_client: BaseClient, user: User, data: ResumeUploadRequest
) -> tuple[Resume, str]:
    latest = session.scalar(select(func.max(Resume.version)).where(Resume.user_id == user.id))
    next_version = 1 if latest is None else latest + 1

    resume_id = uuid.uuid4()
    resume = Resume(
        id=resume_id,
        user_id=user.id,
        version=next_version,
        s3_key=f"resumes/{user.id}/{resume_id}.pdf",
        filename=data.filename,
        content_type=data.content_type,
        size_bytes=data.size_bytes,
    )
    session.add(resume)
    try:
        session.commit()
    except IntegrityError as exc:
        # Two uploads started at the same moment both picked the same version.
        session.rollback()
        raise APIError(409, "upload_conflict", "Another upload is in progress, try again") from exc

    url = storage.presigned_put_url(s3_client, resume.s3_key, data.content_type, data.size_bytes)
    return resume, url


def get_resume(session: Session, user: User, resume_id: uuid.UUID) -> Resume:
    resume = session.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id))
    if resume is None:
        # Same answer for "doesn't exist" and "someone else's": don't reveal which.
        raise APIError(404, "not_found", "Resume not found")
    return resume


def complete_upload(
    session: Session, s3_client: BaseClient, user: User, resume_id: uuid.UUID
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
    session.commit()
    return resume


def list_resumes(session: Session, user: User) -> list[Resume]:
    # Only finished uploads; a URL that was never used shouldn't show up as a resume.
    return list(
        session.scalars(
            select(Resume)
            .where(Resume.user_id == user.id, Resume.uploaded_at.is_not(None))
            .order_by(Resume.version.desc())
        )
    )
