import uuid

from fastapi import APIRouter, status

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.knowledge.embeddings import EmbedderDep
from app.llm import ResumeParserDep
from app.schemas import ResumeDetail, ResumeOut, ResumeRename, ResumeUploadRequest, ResumeUploadUrl
from app.services import resumes as service
from app.storage import UPLOAD_URL_EXPIRES_SECONDS, S3Dep

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload-url", status_code=status.HTTP_201_CREATED)
def create_upload_url(
    data: ResumeUploadRequest, user: CurrentUserDep, session: SessionDep, s3_client: S3Dep
) -> ResumeUploadUrl:
    resume, url = service.create_upload(session, s3_client, user, data)
    return ResumeUploadUrl(
        resume_id=resume.id, upload_url=url, expires_in=UPLOAD_URL_EXPIRES_SECONDS
    )


@router.post("/{resume_id}/complete")
def complete_upload(
    resume_id: uuid.UUID,
    user: CurrentUserDep,
    session: SessionDep,
    s3_client: S3Dep,
    parser: ResumeParserDep,
    embedder: EmbedderDep,
) -> ResumeDetail:
    resume = service.complete_upload(session, s3_client, parser, embedder, user, resume_id)
    return ResumeDetail.model_validate(resume)


@router.get("")
def list_resumes(user: CurrentUserDep, session: SessionDep) -> list[ResumeOut]:
    return [ResumeOut.model_validate(resume) for resume in service.list_resumes(session, user)]


@router.get("/{resume_id}")
def get_resume(resume_id: uuid.UUID, user: CurrentUserDep, session: SessionDep) -> ResumeDetail:
    return ResumeDetail.model_validate(service.get_resume(session, user, resume_id))


@router.patch("/{resume_id}")
def rename_resume(
    resume_id: uuid.UUID,
    data: ResumeRename,
    user: CurrentUserDep,
    session: SessionDep,
    embedder: EmbedderDep,
) -> ResumeDetail:
    return ResumeDetail.model_validate(
        service.rename_resume(session, embedder, user, resume_id, data)
    )


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: uuid.UUID, user: CurrentUserDep, session: SessionDep, s3_client: S3Dep
) -> None:
    service.delete_resume(session, s3_client, user, resume_id)
