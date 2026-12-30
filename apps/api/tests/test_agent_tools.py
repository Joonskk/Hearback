"""The agent's read tools, called the way the agent will call them.

No model runs here: each test plays the model's part and asks for a tool by name.
"""

import uuid
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from langchain_core.messages import ToolMessage
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.tools import MAX_APPLICATIONS, MAX_CHUNKS, AgentTools
from app.models import Application, Resume, User
from app.schemas import ProjectItem, ResumeHeader, ResumeProfile

CALIFORNIA = ZoneInfo("America/Los_Angeles")

KAFKA_POSTING = "Requirements\n- Experience with Kafka streaming\n"


def create_application(client, headers, **fields) -> dict:
    body = {"company_name": "Acme", "title": "Backend Intern", **fields}
    response = client.post("/applications", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def add_resume(db: Session, user: User, name: str, project: str) -> Resume:
    profile = ResumeProfile(
        is_resume=True,
        header=ResumeHeader(name="Jane Doe", phone="555-0100"),
        projects=[ProjectItem(name=project, bullets=["Built with Python"])],
        skills=["Python"],
    )
    resume = Resume(
        user_id=user.id,
        name=name,
        s3_key=f"resumes/{uuid.uuid4()}.pdf",
        filename="resume.pdf",
        content_type="application/pdf",
        size_bytes=1000,
        parse_status="parsed",
        parsed_profile=profile.model_dump(),
        uploaded_at=datetime.now(UTC),
    )
    db.add(resume)
    db.commit()
    return resume


@pytest.fixture
def user_for(client, db: Session, headers_for):
    def _user(sub: str = "sub-a") -> User:
        client.get("/me", headers=headers_for(sub))  # the first request creates the user
        return db.scalars(select(User).where(User.google_sub == sub)).one()

    return _user


@pytest.fixture
def call(db: Session, user_for, fake_embedder, fake_reranker):
    """Ask for a tool like the model does: by name, with JSON arguments."""

    def _call(name: str, args: dict | None = None, *, sub: str = "sub-a") -> ToolMessage:
        agent_tools = AgentTools(db, fake_embedder, fake_reranker, user_for(sub), CALIFORNIA)
        tools = {tool.name: tool for tool in agent_tools.as_langchain_tools()}
        return tools[name].invoke(
            {"type": "tool_call", "id": "call_1", "name": name, "args": args or {}}
        )

    return _call


def titles(message: ToolMessage) -> list[str]:
    assert isinstance(message.content, list), message.content
    return [result["title"] for result in message.content]


def text_of(message: ToolMessage) -> str:
    assert isinstance(message.content, list), message.content
    return "\n".join(result["content"][0]["text"] for result in message.content)


def test_the_model_sees_names_descriptions_and_arguments_but_no_user(
    db, user_for, fake_embedder, fake_reranker
) -> None:
    tools = AgentTools(
        db, fake_embedder, fake_reranker, user_for(), CALIFORNIA
    ).as_langchain_tools()

    assert {tool.name: set(tool.args) for tool in tools} == {
        "search_knowledge": {"query", "source_type"},
        "list_applications": {
            "status",
            "company",
            "location",
            "mentions",
            "applied_from",
            "applied_to",
            "quiet_for_days",
            "oldest_first",
            "limit",
            "cursor",
            "show_to_user",
        },
        "get_application": {"application_id"},
        "get_resume": {"name"},
        "propose_status_change": {"application_id", "to_status"},
    }
    assert all(tool.description for tool in tools)


def test_results_can_be_cited(client, headers_for, call) -> None:
    create_application(client, headers_for(), description=KAFKA_POSTING)

    message = call("search_knowledge", {"query": "kafka"})

    result = message.content[0]
    assert result["type"] == "search_result"
    assert result["source"].startswith("job_posting:")
    assert result["title"] == "Acme · Backend Intern · Requirements"
    assert result["content"] == [{"type": "text", "text": "- Experience with Kafka streaming"}]
    assert result["citations"] == {"enabled": True}


def test_search_can_be_limited_to_one_kind_of_document(client, headers_for, call) -> None:
    create_application(
        client, headers_for(), description=KAFKA_POSTING, notes="Recruiter asked about Kafka"
    )

    message = call("search_knowledge", {"query": "kafka", "source_type": "application_note"})

    assert titles(message) == ["Notes · Acme · Backend Intern · Notes"]


def test_search_returns_at_most_8_chunks(client, headers_for, call) -> None:
    for n in range(MAX_CHUNKS + 2):
        create_application(client, headers_for(), title=f"Intern {n}", description=KAFKA_POSTING)

    assert len(call("search_knowledge", {"query": "kafka"}).content) == MAX_CHUNKS


def test_search_without_matches_says_so(call) -> None:
    assert call("search_knowledge", {"query": "kafka"}).content == "Nothing found."


def test_applications_are_filtered_and_counted(client, headers_for, call) -> None:
    headers = headers_for()
    stripe = create_application(client, headers, company_name="Stripe")
    create_application(client, headers, company_name="Figma")
    client.post(
        f"/applications/{stripe['id']}/status", json={"to_status": "interview"}, headers=headers
    )

    by_company = call("list_applications", {"company": "stri"})
    by_status = call("list_applications", {"status": "applied"})

    assert titles(by_company) == ["Application totals", "Stripe · Backend Intern"]
    assert stripe["id"] in text_of(by_company)
    assert "Matching this request: 1 (showing 1)" in text_of(by_company)
    assert "All applications: 2" in text_of(by_company)
    assert "applied 1, assessment 0, interview 1" in text_of(by_company)
    assert titles(by_status) == ["Application totals", "Figma · Backend Intern"]


def test_percent_sign_in_a_company_name_is_not_a_wildcard(client, headers_for, call) -> None:
    create_application(client, headers_for(), company_name="Stripe")

    assert titles(call("list_applications", {"company": "%"})) == ["Application totals"]


def test_quiet_applications_count_from_the_day_the_user_applied(client, headers_for, call) -> None:
    headers = headers_for()
    month_ago = (datetime.now(UTC) - timedelta(days=30)).isoformat()
    create_application(client, headers, company_name="Quiet", applied_at=month_ago)
    replied = create_application(client, headers, company_name="Replied", applied_at=month_ago)
    client.post(
        f"/applications/{replied['id']}/status", json={"to_status": "interview"}, headers=headers
    )

    message = call("list_applications", {"quiet_for_days": 21})

    assert titles(message) == ["Application totals", "Quiet · Backend Intern"]


def test_long_lists_come_20_at_a_time(client, headers_for, call) -> None:
    for n in range(MAX_APPLICATIONS + 5):
        create_application(client, headers_for(), title=f"Intern {n}")

    first = call("list_applications", {"company": "Acme"})
    cursor = text_of(first).split("Cursor for the next ones: ")[1].split("\n")[0]
    second = call("list_applications", {"company": "Acme", "cursor": cursor})

    assert "Matching this request: 25 (showing 20)" in text_of(first)
    assert "Matching this request: 25 (showing 5)" in text_of(second)
    assert "Cursor" not in text_of(second)
    # The totals come first, and the cursor last.
    assert titles(first)[-1] == "Next page"
    shown = titles(first)[1:-1] + titles(second)[1:]
    assert set(shown) == {f"Acme · Intern {n}" for n in range(25)}


def test_applications_without_a_location_are_counted(client, headers_for, call) -> None:
    headers = headers_for()
    create_application(client, headers, company_name="Adobe", location="San Jose, CA")
    create_application(client, headers, company_name="Figma", location="San Francisco, CA")
    create_application(client, headers, company_name="Unknown")

    message = call("list_applications", {"location": "San Jose"})

    assert titles(message) == ["Application totals", "Adobe · Backend Intern"]
    assert "Location: San Jose, CA" in text_of(message)
    assert "Not checked, because no location is saved: 1" in text_of(message)


def test_word_and_date_filters(client, headers_for, call) -> None:
    headers = headers_for()
    create_application(
        client,
        headers,
        company_name="New",
        description=KAFKA_POSTING,
        applied_at="2026-10-24T00:00:00Z",
    )
    create_application(
        client,
        headers,
        company_name="Old",
        description=KAFKA_POSTING,
        applied_at="2026-10-23T00:00:00Z",
    )

    message = call("list_applications", {"mentions": "Kafka", "applied_from": "2026-10-24"})

    assert titles(message) == ["Application totals", "New · Backend Intern"]


def test_one_application_in_full(client, headers_for, call) -> None:
    headers = headers_for()
    created = create_application(
        client, headers, description=KAFKA_POSTING, notes="Met Sam at the fair"
    )
    client.post(
        f"/applications/{created['id']}/status",
        json={"to_status": "interview", "note": "Call on Monday"},
        headers=headers,
    )

    message = call("get_application", {"application_id": created["id"]})

    assert titles(message) == [
        "Acme · Backend Intern",
        "Acme · Backend Intern · History",
        "Acme · Backend Intern",
        "Notes · Acme · Backend Intern",
    ]
    text = text_of(message)
    assert "Status: interview" in text
    assert "applied → interview (manual): Call on Monday" in text
    assert "Experience with Kafka streaming" in text
    assert "Met Sam at the fair" in text


def test_every_resume_is_read_unless_one_is_named(db, user_for, call) -> None:
    add_resume(db, user_for(), "SWE", "Hearback")
    add_resume(db, user_for(), "Data", "Poisson model")

    everything = call("get_resume")
    one = call("get_resume", {"name": "swe"})

    assert set(titles(everything)) == {
        "Resume · SWE · Project · Hearback",
        "Resume · SWE · Skills",
        "Resume · Data · Project · Poisson model",
        "Resume · Data · Skills",
    }
    assert titles(one) == ["Resume · SWE · Project · Hearback", "Resume · SWE · Skills"]
    assert "555-0100" not in text_of(everything)  # contact details stay out


def test_no_resume_yet(call) -> None:
    assert call("get_resume").content == "The user hasn't uploaded a resume."


@pytest.mark.parametrize(
    ("name", "args", "message"),
    [
        ("get_application", {"application_id": "stripe"}, "application_id: Input should be"),
        ("get_application", {"application_id": str(uuid.uuid4())}, "No application has the ID"),
        ("get_application", {}, "application_id: Field required"),
        ("list_applications", {"status": "ghosted"}, "status: Input should be"),
        ("list_applications", {"applied_from": "October"}, "applied_from: Input should be"),
        ("list_applications", {"cursor": "abc"}, "That cursor isn't valid"),
        ("search_knowledge", {"query": ""}, "query: String should have at least 1"),
        ("search_knowledge", {"query": "x", "source_type": "email"}, "source_type: Input"),
    ],
)
def test_mistakes_come_back_as_text(call, name: str, args: dict, message: str) -> None:
    result = call(name, args)

    assert result.status == "error"
    assert message in result.content


def test_a_wrong_resume_name_lists_the_real_ones(db, user_for, call) -> None:
    add_resume(db, user_for(), "SWE", "Hearback")

    result = call("get_resume", {"name": "Backend"})

    assert result.status == "error"
    assert result.content == "No resume is named Backend. The user's resumes: SWE"


def test_no_tool_shows_another_users_data(client, db, headers_for, user_for, call) -> None:
    created = create_application(
        client, headers_for("sub-a"), description=KAFKA_POSTING, notes="Kafka call"
    )
    add_resume(db, user_for("sub-a"), "SWE", "Hearback")

    search = call("search_knowledge", {"query": "kafka"}, sub="sub-b")
    listed = call("list_applications", sub="sub-b")
    application = call("get_application", {"application_id": created["id"]}, sub="sub-b")
    resume = call("get_resume", {"name": "SWE"}, sub="sub-b")

    assert search.content == "Nothing found."
    assert titles(listed) == ["Application totals"]
    assert "All applications: 0" in text_of(listed)
    assert "No application has the ID" in application.content
    assert resume.content == "The user hasn't uploaded a resume."


def test_the_day_of_a_change_is_the_users_own(client, headers_for, db, call) -> None:
    body = {"company_name": "Acme", "title": "SWE", "applied_at": "2026-12-20T00:00:00Z"}
    created = client.post("/applications", json=body, headers=headers_for()).json()
    evening = datetime(2026, 12, 30, 2, tzinfo=UTC)  # 6 PM on Dec 29 in California
    application = db.get(Application, uuid.UUID(created["id"]))
    application.status = "interview"
    application.last_event_at = evening
    application.events[0].occurred_at = evening
    db.commit()

    text = text_of(call("get_application", {"application_id": created["id"]}))
    assert "Applied: 2026-12-20" in text  # a day the user picked, so it never moves
    assert "Last status change: 2026-12-29" in text
    assert "2026-12-29: added as applied" in text
