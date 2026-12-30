"""The tools the agent can use: reading the user's job search, and suggesting a change.

Each public method is one tool. The model never runs them: it replies with a tool's
name and arguments, and our code calls the method. The model learns what a tool does
from the method's name, docstring and argument types, so those are written for the
model to read.

The user is set by our code when the tools are created. No tool takes a user id, so
the model has no way to ask for someone else's data.
"""

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from typing import Annotated, Any, Literal
from zoneinfo import ZoneInfo

from langchain_core.tools import StructuredTool, ToolException
from pydantic import Field, ValidationError
from sqlalchemy.orm import Session

from app.errors import APIError
from app.knowledge.chunking import chunk_resume
from app.knowledge.embeddings import Embedder
from app.knowledge.rerank import Reranker
from app.knowledge.search import hybrid_search
from app.models import AgentProposal, Application, ApplicationEvent, User
from app.schemas import ApplicationFilters, ApplicationStatus, ResumeProfile
from app.services import applications, resumes
from app.state_machine import can_transition

# Caps on what one call can return, so a run's cost stays predictable.
MAX_APPLICATIONS = 20
MAX_CHUNKS = 8
MAX_RESUMES = 5

SourceType = Literal["job_posting", "application_note", "resume"]
# Claude's format for a piece of text it can cite.
SearchResultBlock = dict[str, Any]


@dataclass
class JobList:
    """A list of applications that Claude chose to show on the page."""

    filters: ApplicationFilters
    oldest_first: bool
    total: int
    items: list[Application]
    next_cursor: str | None


class AgentTools:
    def __init__(
        self,
        session: Session,
        embedder: Embedder,
        reranker: Reranker,
        user: User,
        time_zone: ZoneInfo,
    ) -> None:
        self.session = session
        self.embedder = embedder
        self.reranker = reranker
        self.user = user
        self.time_zone = time_zone
        self.shown_lists: list[JobList] = []
        self.proposals: list[AgentProposal] = []

    def search_knowledge(
        self,
        query: Annotated[
            str, Field(min_length=1, max_length=500, description="What to look for, in words.")
        ],
        source_type: Annotated[
            SourceType | None,
            Field(description="Search only this kind of document. Leave out to search all."),
        ] = None,
    ) -> list[SearchResultBlock] | str:
        """Search the text of the user's saved job postings, application notes and resumes.

        Returns the 8 best passages, so it can miss some matches. Use it to find
        something by meaning or keyword, such as which jobs mention Kafka. To count
        applications, or to find every one that mentions a word, use list_applications.
        """
        hits = hybrid_search(
            self.session,
            self.embedder,
            self.reranker,
            self.user,
            query,
            source_types=None if source_type is None else (source_type,),
            limit=MAX_CHUNKS,
        )
        if len(hits) == 0:
            return "Nothing found."
        return [
            search_result(
                source=f"{hit.source_type}:{hit.source_id}",
                title=with_section(hit.title, hit.section),
                text=hit.content,
            )
            for hit in hits
        ]

    def list_applications(
        self,
        status: ApplicationStatus | None = None,
        company: Annotated[
            str | None,
            Field(min_length=1, max_length=200, description="Part of the company's name."),
        ] = None,
        location: Annotated[
            str | None,
            Field(
                min_length=1,
                max_length=200,
                description='A city, state or country as people write it, like "San Jose" or "CA".',
            ),
        ] = None,
        mentions: Annotated[
            str | None,
            Field(
                min_length=1,
                max_length=100,
                description=(
                    "An exact word or phrase in the job title, job description or notes, "
                    'like "Python".'
                ),
            ),
        ] = None,
        applied_from: Annotated[
            date | None, Field(description="Applied on this day or later, as YYYY-MM-DD.")
        ] = None,
        applied_to: Annotated[
            date | None, Field(description="Applied on this day or earlier, as YYYY-MM-DD.")
        ] = None,
        quiet_for_days: Annotated[
            int | None,
            Field(
                ge=0,
                le=3650,
                description="Only applications with no news for at least this many days.",
            ),
        ] = None,
        oldest_first: Annotated[
            bool, Field(description="Start from the oldest application instead of the newest.")
        ] = False,
        limit: Annotated[
            int, Field(ge=1, le=MAX_APPLICATIONS, description="How many to return.")
        ] = MAX_APPLICATIONS,
        cursor: Annotated[
            str | None,
            Field(description="Only to get more: the last call's cursor, same filters and order."),
        ] = None,
        show_to_user: Annotated[
            bool,
            Field(
                description=(
                    "Show this list on the page, below your answer. Use it when the list "
                    "itself is what the user asked for, not when you only need to look."
                )
            ),
        ] = False,
    ) -> list[SearchResultBlock]:
        """List the user's job applications. Finds every match, unlike a search.

        Use it when the user asks for all, every or how many. Filters are combined with
        AND. The first result has the exact total and how many applications the user has
        in each status. Returns at most 20 at a time. Doesn't include the job
        description; use get_application for that.
        """

        filters = ApplicationFilters(
            status=status,
            company=company,
            location=location,
            mentions=mentions,
            applied_from=applied_from,
            applied_to=applied_to,
            quiet_for_days=quiet_for_days,
        )
        try:
            found, next_cursor = applications.list_applications(
                self.session,
                self.user,
                filters,
                oldest_first=oldest_first,
                cursor=cursor,
                limit=limit,
            )
        except APIError as exc:
            raise ToolException("That cursor isn't valid. Call again without one.") from exc

        total = applications.count_matching(self.session, self.user, filters)
        if show_to_user and len(found) > 0:
            self.shown_lists.append(JobList(filters, oldest_first, total, found, next_cursor))
        counts = applications.count_applications(self.session, self.user)
        by_status = ", ".join(f"{name} {count}" for name, count in counts.items())
        lines = [
            f"Matching this request: {total} (showing {len(found)})",
            f"All applications: {sum(counts.values())}",
            f"By status: {by_status}",
        ]
        if location is not None:
            unknown = applications.count_without_location(self.session, self.user, filters)
            lines.append(f"Not checked, because no location is saved: {unknown}")
        totals = search_result(
            source="applications:totals", title="Application totals", text="\n".join(lines)
        )
        results = [
            totals,
            *[application_result(application, self.time_zone) for application in found],
        ]
        if next_cursor is not None:
            # On its own, so the page never shows the cursor as part of a source.
            text = f"Cursor for the next ones: {next_cursor}"
            results.append(search_result(source="applications:next", title="Next page", text=text))
        return results

    def get_application(
        self,
        application_id: Annotated[
            uuid.UUID, Field(description="The application's ID, from list_applications.")
        ],
    ) -> list[SearchResultBlock]:
        """Get one application in full: job description, the user's notes and status history."""
        application = self._find_application(application_id)

        name = application_name(application)
        posting = application.job_posting
        history = [event_line(event, self.time_zone) for event in application.events]
        results = [
            application_result(application, self.time_zone),
            search_result(
                source=f"application:{application.id}",
                title=f"{name} · History",
                text="\n".join(history),
            ),
            search_result(
                source=f"job_posting:{posting.id}",
                title=name,
                text=posting.description or "No job description was saved.",
            ),
        ]
        if application.notes:
            results.append(
                search_result(
                    source=f"application_note:{application.id}",
                    title=f"Notes · {name}",
                    text=application.notes,
                )
            )
        return results

    def get_resume(
        self,
        name: Annotated[
            str | None,
            Field(description="Only the resume with this name. Leave out to get all of them."),
        ] = None,
    ) -> list[SearchResultBlock] | str:
        """Read the user's resumes in full: experience, projects, education and skills.

        Returns every resume (at most the 5 newest) unless you give a name. Give one only
        if the user asked about that resume. The same job is often on several resumes.
        """
        saved = resumes.list_resumes(self.session, self.user)
        if len(saved) == 0:
            return "The user hasn't uploaded a resume."
        if name is not None:
            names = ", ".join(resume.name for resume in saved)
            saved = [resume for resume in saved if resume.name.lower() == name.strip().lower()]
            if len(saved) == 0:
                raise ToolException(f"No resume is named {name}. The user's resumes: {names}")

        results = []
        for resume in saved[:MAX_RESUMES]:
            profile = None
            if resume.parsed_profile is not None:
                profile = ResumeProfile.model_validate(resume.parsed_profile)
            for section in chunk_resume(profile, resume.extracted_text):
                results.append(
                    search_result(
                        source=f"resume:{resume.id}",
                        title=with_section(f"Resume · {resume.name}", section.section),
                        text=section.content,
                    )
                )
        if len(results) == 0:
            return "The resume has no readable text."
        return results

    def propose_status_change(
        self,
        application_id: Annotated[
            uuid.UUID, Field(description="The application's ID, from list_applications.")
        ],
        to_status: Annotated[ApplicationStatus, Field(description="The new status.")],
    ) -> str:
        """Suggest a new status for one application, such as interview after an invitation.

        This doesn't change anything. The page shows the suggestion below your answer with
        an Approve button, and the status changes only if the user presses it. Use it only
        when the user tells you about news or asks for the change.
        """
        application = self._find_application(application_id)
        result = can_transition(application.status, to_status, source="agent")
        if not result.allowed:
            raise ToolException(
                f"You can't suggest a change from {application.status} to {to_status}. "
                "The user can correct a status on the application's own page."
            )
        self.proposals.append(
            AgentProposal(
                position=len(self.proposals) + 1,
                application=application,
                from_status=application.status,
                to_status=to_status,
            )
        )
        return (
            f"Suggested: {application_name(application)}, {application.status} → {to_status}. "
            "Nothing has changed yet. The user has to approve it below your answer."
        )

    def _find_application(self, application_id: uuid.UUID) -> Application:
        try:
            return applications.get_application(self.session, self.user, application_id)
        except APIError as exc:
            raise ToolException(
                f"No application has the ID {application_id}. Use list_applications to find IDs."
            ) from exc

    def as_langchain_tools(self) -> list[StructuredTool]:
        """The tools in the form LangChain sends to the model.

        A tool's error goes back to the model as text, so it can correct itself and the
        run goes on.
        """
        methods = [
            self.search_knowledge,
            self.list_applications,
            self.get_application,
            self.get_resume,
            self.propose_status_change,
        ]
        return [
            StructuredTool.from_function(
                method,
                handle_tool_error=True,
                handle_validation_error=describe_bad_arguments,
            )
            for method in methods
        ]


def search_result(source: str, title: str, text: str) -> SearchResultBlock:
    return {
        "type": "search_result",
        "source": source,
        "title": title,
        "content": [{"type": "text", "text": text}],
        "citations": {"enabled": True},
    }


def with_section(title: str, section: str | None) -> str:
    return title if section is None else f"{title} · {section}"


def local_day(moment: datetime, time_zone: ZoneInfo) -> date:
    """The user's day at that moment: 2 AM on Dec 30 in UTC is still Dec 29 in California."""
    return moment.astimezone(time_zone).date()


def application_name(application: Application) -> str:
    posting = application.job_posting
    return f"{posting.company.name} · {posting.title}"


def application_result(application: Application, time_zone: ZoneInfo) -> SearchResultBlock:
    lines = [
        f"Application ID: {application.id}",
        f"Status: {application.status}",
        f"Applied: {application.applied_at:%Y-%m-%d}",
    ]
    if application.location is not None:
        lines.append(f"Location: {application.location}")
    if application.status != "applied":
        lines.append(f"Last status change: {local_day(application.last_event_at, time_zone)}")
    return search_result(
        source=f"application:{application.id}",
        title=application_name(application),
        text="\n".join(lines),
    )


def event_line(event: ApplicationEvent, time_zone: ZoneInfo) -> str:
    """One line of an application's history: '2026-12-01: applied → interview (manual)'."""
    day = local_day(event.occurred_at, time_zone)
    if event.type == "status_changed":
        line = f"{day}: {event.from_status} → {event.to_status} ({event.source})"
    elif event.type == "created":
        line = f"{day}: added as {event.to_status}"
    else:
        line = f"{day}: notes edited"
    note = event.details.get("note")
    return line if note is None else f"{line}: {note}"


def describe_bad_arguments(error: ValidationError) -> str:
    """What was wrong with the arguments, in words the model can act on."""
    problems = []
    for problem in error.errors():
        argument = ".".join(str(part) for part in problem["loc"])
        problems.append(f"{argument}: {problem['msg']}")
    return "Invalid arguments. " + "; ".join(problems)
