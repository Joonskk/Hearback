import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal
from zoneinfo import ZoneInfo

from pydantic import AliasPath, BaseModel, ConfigDict, Field, StringConstraints, field_validator


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    name: str | None
    created_at: datetime


VisaStatus = Literal[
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
]


class UserProfileFields(BaseModel):
    """Both the request and the response. null means the user hasn't answered."""

    model_config = ConfigDict(from_attributes=True)

    work_authorized: bool | None
    needs_sponsorship: bool | None
    citizenship: Literal["citizen", "permanent_resident", "neither"] | None
    visa_status: VisaStatus | None


JobSource = Literal["greenhouse", "lever", "ashby", "workday", "manual", "other"]


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    company_name: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=300)
    url: str | None = Field(default=None, max_length=2000)
    source: JobSource = "manual"
    applied_at: datetime | None = None
    location: str | None = Field(default=None, min_length=1, max_length=200)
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
    location: str | None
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


class ApplicationFilters(BaseModel):
    """Which applications to show. Filters that are set are combined with AND."""

    model_config = ConfigDict(str_strip_whitespace=True)

    status: ApplicationStatus | None = None
    company: str | None = Field(default=None, min_length=1, max_length=200)
    location: str | None = Field(default=None, min_length=1, max_length=200)
    mentions: str | None = Field(default=None, min_length=1, max_length=100)
    applied_from: date | None = None  # both days are included
    applied_to: date | None = None
    quiet_for_days: int | None = Field(default=None, ge=0, le=3650)


class ApplicationQuery(ApplicationFilters):
    """The query string of GET /applications."""

    oldest_first: bool = False
    cursor: str | None = None
    limit: int = Field(default=20, ge=1, le=100)


class StatusChange(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    to_status: ApplicationStatus
    note: str | None = Field(default=None, max_length=2000)


class ApplicationUpdate(BaseModel):
    # extra="forbid": unknown fields (like "status") are a 422, not silently ignored.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    applied_at: datetime | None = None
    location: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = None

    @field_validator("applied_at")
    @classmethod
    def applied_at_not_null(cls, value: datetime | None) -> datetime:
        # Runs only when the field is sent. Leaving it out is fine; sending null is not.
        if value is None:
            raise ValueError("applied_at can't be null")
        return value


MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB

# Spaces around the name are removed first, so "  SWE resume " is "SWE resume".
ResumeName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class ResumeUploadRequest(BaseModel):
    name: ResumeName
    filename: str = Field(min_length=1, max_length=255)
    # Only PDFs for now; anything else fails validation with 422.
    content_type: Literal["application/pdf"]
    size_bytes: int = Field(gt=0, le=MAX_RESUME_BYTES)


class ResumeUploadUrl(BaseModel):
    resume_id: uuid.UUID
    upload_url: str
    expires_in: int


class ResumeRename(BaseModel):
    name: ResumeName


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    filename: str
    content_type: str
    size_bytes: int
    parse_status: str
    parse_error: str | None
    uploaded_at: datetime | None
    created_at: datetime


Month = Annotated[int, Field(ge=1, le=12)]
Year = Annotated[int, Field(ge=1950, le=2100)]


class ResumeHeader(BaseModel):
    name: str | None = Field(default=None, max_length=200)
    name_prefix: str | None = Field(default=None, max_length=20)  # "Mr.", "Ms.", "Dr."
    name_suffix: str | None = Field(default=None, max_length=20)  # "Jr.", "III"
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)
    location: str | None = Field(default=None, max_length=200)  # as written, e.g. "Berkeley, CA"
    linkedin_url: str | None = Field(default=None, max_length=500)
    github_url: str | None = Field(default=None, max_length=500)
    portfolio_url: str | None = Field(default=None, max_length=500)
    other_urls: list[str] = Field(default_factory=list, max_length=10)


class EducationItem(BaseModel):
    school: str = Field(max_length=200)
    degree: str | None = Field(default=None, max_length=200)  # e.g. "Bachelor of Arts"
    major: str | None = Field(default=None, max_length=200)
    gpa: str | None = Field(default=None, max_length=20)  # text: "3.8" or "3.8/4.0"
    start_month: Month | None = None
    start_year: Year | None = None
    end_month: Month | None = None  # graduation (or expected graduation)
    end_year: Year | None = None
    coursework: list[str] = Field(default_factory=list, max_length=50)  # relevant courses


class ExperienceItem(BaseModel):
    title: str = Field(max_length=200)
    company: str = Field(max_length=200)
    location: str | None = Field(default=None, max_length=200)
    start_month: Month | None = None
    start_year: Year | None = None
    end_month: Month | None = None
    end_year: Year | None = None
    is_current: bool = False  # still working here: end is empty
    bullets: list[str] = Field(default_factory=list, max_length=30)  # every bullet, in order


class ProjectItem(BaseModel):
    name: str = Field(max_length=200)
    link: str | None = Field(default=None, max_length=500)
    start_month: Month | None = None
    start_year: Year | None = None
    end_month: Month | None = None
    end_year: Year | None = None
    is_current: bool = False
    bullets: list[str] = Field(default_factory=list, max_length=30)


class ActivityItem(BaseModel):
    # Clubs, leadership, volunteering: a role in an organization, like a job but unpaid.
    role: str = Field(max_length=200)
    organization: str = Field(max_length=200)
    location: str | None = Field(default=None, max_length=200)
    start_month: Month | None = None
    start_year: Year | None = None
    end_month: Month | None = None
    end_year: Year | None = None
    is_current: bool = False
    bullets: list[str] = Field(default_factory=list, max_length=30)


class AwardItem(BaseModel):
    title: str = Field(max_length=200)
    issuer: str | None = Field(default=None, max_length=200)  # who gave it
    month: Month | None = None
    year: Year | None = None
    description: str | None = Field(default=None, max_length=1000)


class ResumeProfile(BaseModel):
    # Lets the LLM say "this isn't a resume" instead of returning an empty profile.
    is_resume: bool
    header: ResumeHeader = Field(default_factory=ResumeHeader)
    # Lists: two schools (e.g. a community college transfer) are two entries.
    education: list[EducationItem] = Field(default_factory=list, max_length=10)
    experience: list[ExperienceItem] = Field(default_factory=list, max_length=30)
    projects: list[ProjectItem] = Field(default_factory=list, max_length=30)
    activities: list[ActivityItem] = Field(default_factory=list, max_length=30)
    awards: list[AwardItem] = Field(default_factory=list, max_length=30)
    skills: list[str] = Field(default_factory=list, max_length=150)
    certifications: list[str] = Field(default_factory=list, max_length=30)


class ResumeDetail(ResumeOut):
    # Only on single-resume responses: the list stays small.
    parsed_profile: ResumeProfile | None


class SearchResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chunk_id: uuid.UUID
    source_type: str
    source_id: uuid.UUID
    title: str
    section: str | None
    content: str
    score: float


class SearchResults(BaseModel):
    results: list[SearchResult]


class AgentRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    conversation_id: uuid.UUID | None = None  # from the last answer, to ask a follow-up
    time_zone: ZoneInfo = ZoneInfo("UTC")  # the user's, like "America/Los_Angeles"


class AgentSource(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source: str  # "job_posting:<id>"
    title: str
    text: str


class JobListBlock(BaseModel):
    """A list of applications for the page to show below the answer.

    It holds the first ones. The rest come from GET /applications, with the same
    filters and order, and this cursor.
    """

    model_config = ConfigDict(from_attributes=True)

    type: Literal["job_list"] = "job_list"
    filters: ApplicationFilters
    oldest_first: bool
    total: int
    items: list[ApplicationOut]
    next_cursor: str | None


class StatusProposalBlock(BaseModel):
    """A status change for the user to approve or dismiss."""

    model_config = ConfigDict(from_attributes=True)

    type: Literal["status_proposal"] = "status_proposal"
    id: uuid.UUID
    application: ApplicationOut
    from_status: str
    to_status: str
    decision: Literal["approved", "dismissed"] | None


class AgentStepOut(BaseModel):
    """A tool call the agent made on the way to its answer."""

    model_config = ConfigDict(from_attributes=True)

    tool: str
    arguments: dict[str, Any]


class AgentResponse(BaseModel):
    conversation_id: uuid.UUID
    answer: str
    steps: list[AgentStepOut]
    sources: list[AgentSource]  # sources[0] is [1] in the answer
    blocks: list[JobListBlock | StatusProposalBlock]
    stopped_early: bool
