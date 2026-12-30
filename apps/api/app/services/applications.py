"""Database work for applications. Routers call these; they never build queries themselves."""

import base64
import re
import uuid
from datetime import UTC, datetime, time, timedelta

from sqlalchemy import ColumnElement, Select, case, func, or_, select, tuple_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import InstrumentedAttribute, Session, selectinload

from app.errors import APIError
from app.knowledge import indexing
from app.knowledge.embeddings import Embedder
from app.models import (
    APPLICATION_STATUSES,
    Application,
    ApplicationEvent,
    Company,
    JobPosting,
    User,
)
from app.schemas import ApplicationCreate, ApplicationFilters, ApplicationUpdate, StatusChange
from app.state_machine import can_transition


def _find_or_create_company(session: Session, name: str) -> Company:
    company = session.scalar(select(Company).where(func.lower(Company.name) == name.lower()))
    if company is None:
        company = Company(name=name)
        session.add(company)
    return company


def _find_or_create_posting(session: Session, data: ApplicationCreate) -> JobPosting:
    if data.url is not None:
        posting = session.scalar(select(JobPosting).where(JobPosting.url == data.url))
        if posting is not None:
            # Postings are shared between users: fill in a missing description,
            # but never overwrite one someone else saved.
            if posting.description is None and data.description is not None:
                posting.description = data.description
            return posting
    company = _find_or_create_company(session, data.company_name)
    posting = JobPosting(
        company=company,
        title=data.title,
        url=data.url,
        source=data.source,
        description=data.description,
    )
    session.add(posting)
    return posting


def create_application(
    session: Session, embedder: Embedder, user: User, data: ApplicationCreate
) -> Application:
    posting = _find_or_create_posting(session, data)
    application = Application(
        user_id=user.id, job_posting=posting, location=data.location, notes=data.notes
    )
    if data.applied_at is not None:
        application.applied_at = data.applied_at
    application.events.append(
        ApplicationEvent(type="created", to_status="applied", source="manual")
    )
    session.add(application)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise APIError(409, "duplicate_application", "You already logged this job") from exc

    indexing.index_posting(session, embedder, application.job_posting)
    indexing.index_application_notes(session, embedder, application)
    return application


def get_application(
    session: Session, user: User, application_id: uuid.UUID, *, for_update: bool = False
) -> Application:
    query = select(Application).where(
        Application.id == application_id,
        Application.user_id == user.id,
    )
    if for_update:
        query = query.with_for_update()
    application = session.scalar(query)
    if application is None:
        raise APIError(404, "not_found", "Application not found")
    return application


def set_status(
    application: Application, to_status: str, *, source: str, note: str | None = None
) -> None:
    """Move to another status and add it to the history. The caller commits."""
    result = can_transition(application.status, to_status, source)
    if not result.allowed:
        raise APIError(
            409,
            "invalid_transition",
            f"Can't move from {application.status} to {to_status}",
        )

    details: dict = {}
    if result.correction:
        details["correction"] = True
    if note:
        details["note"] = note

    now = datetime.now(UTC)
    application.events.append(
        ApplicationEvent(
            type="status_changed",
            from_status=application.status,
            to_status=to_status,
            source=source,
            occurred_at=now,
            details=details,
        )
    )
    application.status = to_status
    application.last_event_at = now
    application.updated_at = now


def change_status(
    session: Session, user: User, application_id: uuid.UUID, data: StatusChange
) -> Application:
    application = get_application(session, user, application_id, for_update=True)
    set_status(application, data.to_status, source="manual", note=data.note)
    session.commit()
    session.refresh(application)
    return application


def update_application(
    session: Session,
    embedder: Embedder,
    user: User,
    application_id: uuid.UUID,
    data: ApplicationUpdate,
) -> Application:
    application = get_application(session, user, application_id, for_update=True)
    changes = data.model_dump(exclude_unset=True)
    now = datetime.now(UTC)
    notes_changed = "notes" in changes and changes["notes"] != application.notes

    if notes_changed:
        # A note isn't a reply from the company, so last_event_at (the stale timer) stays.
        application.events.append(
            ApplicationEvent(
                type="note", source="manual", occurred_at=now, details={"notes": changes["notes"]}
            )
        )
    for field, value in changes.items():
        setattr(application, field, value)
    application.updated_at = now

    session.commit()
    session.refresh(application)
    if notes_changed:
        indexing.index_application_notes(session, embedder, application)
    return application


def delete_application(session: Session, user: User, application_id: uuid.UUID) -> None:
    application = get_application(session, user, application_id)
    indexing.delete_documents(session, "application_note", application.id)
    session.delete(application)
    session.commit()


def _encode_cursor(application: Application) -> str:
    """Application → opaque cursor string (base64 of "applied_at|created_at|id")."""
    raw = "|".join(
        [
            application.applied_at.isoformat(),
            application.created_at.isoformat(),
            str(application.id),
        ]
    )
    return base64.urlsafe_b64encode(raw.encode()).decode()


def _decode_cursor(cursor: str) -> tuple[datetime, datetime, uuid.UUID]:
    """Cursor string → (applied_at, created_at, id). Raises 422 if it's malformed."""
    try:
        raw = base64.urlsafe_b64decode(cursor.encode()).decode()
        applied_at, created_at, application_id = raw.split("|")
        return (
            datetime.fromisoformat(applied_at),
            datetime.fromisoformat(created_at),
            uuid.UUID(application_id),
        )
    except ValueError as exc:
        raise APIError(422, "invalid_cursor", "Invalid cursor") from exc


def _contains_word(column: InstrumentedAttribute, words: str) -> ColumnElement[bool]:
    """Whether the text has these exact words, in upper or lower case.

    "Java" must not match "JavaScript", and "C" must not match "C++" or "C#".
    """
    return column.regexp_match(rf"(?<!\w){re.escape(words)}(?![\w+#])", flags="i")


def _matching(user: User, filters: ApplicationFilters) -> Select[tuple[Application]]:
    """The user's applications that pass every filter, in no particular order."""
    conditions: list[ColumnElement[bool]] = [Application.user_id == user.id]
    if filters.status is not None:
        conditions.append(Application.status == filters.status)
    if filters.company is not None:
        conditions.append(Company.name.icontains(filters.company, autoescape=True))
    if filters.location is not None:
        conditions.append(_contains_word(Application.location, filters.location))
    if filters.mentions is not None:
        conditions.append(
            or_(
                _contains_word(JobPosting.title, filters.mentions),
                _contains_word(JobPosting.description, filters.mentions),
                _contains_word(Application.notes, filters.mentions),
            )
        )
    if filters.applied_from is not None:
        first_moment = datetime.combine(filters.applied_from, time.min, UTC)
        conditions.append(Application.applied_at >= first_moment)
    if filters.applied_to is not None:
        last_moment = datetime.combine(filters.applied_to, time.max, UTC)
        conditions.append(Application.applied_at <= last_moment)
    if filters.quiet_for_days is not None:
        # last_event_at starts as the day the user logged the job, which can be long
        # after they applied. Until the status changes, count from applied_at instead.
        quiet_since = case(
            (Application.status == "applied", Application.applied_at),
            else_=Application.last_event_at,
        )
        cutoff = datetime.now(UTC) - timedelta(days=filters.quiet_for_days)
        conditions.append(quiet_since <= cutoff)
    return (
        select(Application)
        .join(Application.job_posting)
        .join(JobPosting.company)
        .where(*conditions)
    )


def list_applications(
    session: Session,
    user: User,
    filters: ApplicationFilters,
    *,
    oldest_first: bool = False,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[list[Application], str | None]:
    query = (
        _matching(user, filters)
        .options(selectinload(Application.job_posting).selectinload(JobPosting.company))
        .limit(limit + 1)
    )
    # applied_at is only a day, so on the same day the last one added counts as newest.
    order = (Application.applied_at, Application.created_at, Application.id)
    if oldest_first:
        query = query.order_by(*order)
    else:
        query = query.order_by(*[column.desc() for column in order])
    if cursor is not None:
        position = tuple_(*order)
        last_seen = tuple_(*_decode_cursor(cursor))
        query = query.where(position > last_seen if oldest_first else position < last_seen)

    rows = list(session.scalars(query))
    items = rows[:limit]
    next_cursor = _encode_cursor(items[-1]) if len(rows) > limit else None
    return items, next_cursor


def count_matching(session: Session, user: User, filters: ApplicationFilters) -> int:
    """How many applications match, on all pages together."""
    matching = _matching(user, filters).subquery()
    return session.scalar(select(func.count()).select_from(matching)) or 0


def count_without_location(session: Session, user: User, filters: ApplicationFilters) -> int:
    """How many match the other filters but have no location, so nobody can say if they fit."""
    other_filters = filters.model_copy(update={"location": None})
    unknown = _matching(user, other_filters).where(Application.location.is_(None)).subquery()
    return session.scalar(select(func.count()).select_from(unknown)) or 0


def count_applications(session: Session, user: User) -> dict[str, int]:
    """How many of the user's applications are in each status, zeros included."""
    query = (
        select(Application.status, func.count())
        .where(Application.user_id == user.id)
        .group_by(Application.status)
    )
    # GROUP BY returns no row for a status nobody is in, so start every status at 0.
    counts = dict.fromkeys(APPLICATION_STATUSES, 0)
    for status, count in session.execute(query):
        counts[status] = count
    return counts


def recent_applications(session: Session, user: User, *, limit: int) -> list[Application]:
    """The applications the user added or changed last, newest change first."""
    query = (
        select(Application)
        .where(Application.user_id == user.id)
        .options(selectinload(Application.job_posting).selectinload(JobPosting.company))
        .order_by(Application.updated_at.desc(), Application.id.desc())
        .limit(limit)
    )
    return list(session.scalars(query))
