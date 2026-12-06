import uuid
from datetime import datetime
from typing import Literal

from pydantic import AliasPath, BaseModel, ConfigDict, Field, field_validator


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    name: str | None
    created_at: datetime


JobSource = Literal["greenhouse", "lever", "ashby", "workday", "manual", "other"]


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    company_name: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=300)
    url: str | None = Field(default=None, max_length=2000)
    source: JobSource = "manual"
    applied_at: datetime | None = None
    notes: str | None = None
    description: str | None = Field(default=None, max_length=50_000)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: str
    from_status: str | None
    to_status: str | None
    source: str
    occurred_at: datetime
    details: dict


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: str
    company_name: str = Field(validation_alias=AliasPath("job_posting", "company", "name"))
    title: str = Field(validation_alias=AliasPath("job_posting", "title"))
    url: str | None = Field(validation_alias=AliasPath("job_posting", "url"))
    source: str = Field(validation_alias=AliasPath("job_posting", "source"))
    applied_at: datetime
    last_event_at: datetime
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ApplicationDetail(ApplicationOut):
    description: str | None = Field(validation_alias=AliasPath("job_posting", "description"))
    events: list[EventOut]


class ApplicationPage(BaseModel):
    items: list[ApplicationOut]
    next_cursor: str | None


ApplicationStatus = Literal["applied", "assessment", "interview", "offer", "rejected", "stale"]


class StatusChange(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    to_status: ApplicationStatus
    note: str | None = Field(default=None, max_length=2000)


class ApplicationUpdate(BaseModel):
    # extra="forbid": unknown fields (like "status") are a 422, not silently ignored.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    applied_at: datetime | None = None
    notes: str | None = None

    @field_validator("applied_at")
    @classmethod
    def applied_at_not_null(cls, value: datetime | None) -> datetime:
        # Runs only when the field is sent. Leaving it out is fine; sending null is not.
        if value is None:
            raise ValueError("applied_at can't be null")
        return value


MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB


class ResumeUploadRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    # Only PDFs for now; anything else fails validation with 422.
    content_type: Literal["application/pdf"]
    size_bytes: int = Field(gt=0, le=MAX_RESUME_BYTES)


class ResumeUploadUrl(BaseModel):
    resume_id: uuid.UUID
    upload_url: str
    expires_in: int


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version: int
    filename: str
    content_type: str
    size_bytes: int
    parse_status: str
    uploaded_at: datetime | None
    created_at: datetime
