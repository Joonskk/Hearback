import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.knowledge.embeddings import EmbedderDep
from app.schemas import (
    ApplicationCreate,
    ApplicationDetail,
    ApplicationOut,
    ApplicationPage,
    ApplicationQuery,
    ApplicationStatus,
    ApplicationUpdate,
    StatusChange,
)
from app.services import applications as service

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_application(
    data: ApplicationCreate, user: CurrentUserDep, session: SessionDep, embedder: EmbedderDep
) -> ApplicationDetail:
    application = service.create_application(session, embedder, user, data)
    return ApplicationDetail.model_validate(application)


@router.get("")
def list_applications(
    user: CurrentUserDep,
    session: SessionDep,
    query: Annotated[ApplicationQuery, Query()],
) -> ApplicationPage:
    items, next_cursor = service.list_applications(
        session,
        user,
        query,
        oldest_first=query.oldest_first,
        cursor=query.cursor,
        limit=query.limit,
    )
    return ApplicationPage(
        items=[ApplicationOut.model_validate(application) for application in items],
        next_cursor=next_cursor,
    )


# /counts and /recent must come before /{application_id}, or they'd be read as an id.
@router.get("/counts")
def count_applications(user: CurrentUserDep, session: SessionDep) -> dict[ApplicationStatus, int]:
    return service.count_applications(session, user)


@router.get("/recent")
def recent_applications(
    user: CurrentUserDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=20)] = 4,
) -> list[ApplicationOut]:
    applications = service.recent_applications(session, user, limit=limit)
    return [ApplicationOut.model_validate(application) for application in applications]


@router.get("/{application_id}")
def get_application(
    application_id: uuid.UUID, user: CurrentUserDep, session: SessionDep
) -> ApplicationDetail:
    application = service.get_application(session, user, application_id)
    return ApplicationDetail.model_validate(application)


@router.post("/{application_id}/status")
def change_status(
    application_id: uuid.UUID, data: StatusChange, user: CurrentUserDep, session: SessionDep
) -> ApplicationDetail:
    application = service.change_status(session, user, application_id, data)
    return ApplicationDetail.model_validate(application)


@router.patch("/{application_id}")
def update_application(
    application_id: uuid.UUID,
    data: ApplicationUpdate,
    user: CurrentUserDep,
    session: SessionDep,
    embedder: EmbedderDep,
) -> ApplicationDetail:
    application = service.update_application(session, embedder, user, application_id, data)
    return ApplicationDetail.model_validate(application)


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(
    application_id: uuid.UUID, user: CurrentUserDep, session: SessionDep
) -> None:
    service.delete_application(session, user, application_id)
