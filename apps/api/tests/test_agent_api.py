"""POST /agent: the response, saved runs, follow-up questions and limits.

Claude is the scripted model from conftest.py. The tools and the database are real.
"""

import uuid
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy import func, select

from app.agent import runs
from app.agent.graph import PRICES
from app.config import settings
from app.models import AgentRun, AgentStep, User
from tests.test_agent_loop import answers, asks_for, cited, tool_call


def add_jobs(client, headers, count: int, company: str = "Acme") -> list[str]:
    """Applications for "<company> 0", "<company> 1"..., each a day newer than the last."""
    ids = []
    for i in range(count):
        day = datetime(2026, 11, 1, tzinfo=UTC) + timedelta(days=i)
        body = {
            "company_name": f"{company} {i}",
            "title": "SWE Intern",
            "applied_at": day.isoformat(),
        }
        ids.append(client.post("/applications", json=body, headers=headers).json()["id"])
    return ids


def ask(client, headers, question: str = "Go", conversation_id: str | None = None):
    body = {"question": question, "conversation_id": conversation_id}
    return client.post("/agent", json=body, headers=headers)


def names(items: list[dict]) -> list[str]:
    return [item["company_name"] for item in items]


def show(**args):
    return asks_for(tool_call("list_applications", show_to_user=True, **args))


def test_answers_with_sources(client, headers_for, fake_agent_model):
    headers = headers_for()
    add_jobs(client, headers, 1)
    fake_agent_model.replies = [
        asks_for(tool_call("list_applications")),
        answers([cited("One, at Acme.", 1)]),
    ]
    body = ask(client, headers, "What jobs do I have?").json()
    assert body["answer"] == "One, at Acme.[1]"
    assert body["sources"][0]["title"] == "Acme 0 · SWE Intern"
    assert body["steps"] == [{"tool": "list_applications", "arguments": {}}]
    assert body["blocks"] == []  # Claude only looked at the list
    assert body["stopped_early"] is False


def test_a_shown_list_continues_with_get_applications(client, headers_for, fake_agent_model):
    headers = headers_for()
    ids = add_jobs(client, headers, 25)
    fake_agent_model.replies = [show(company="Acme"), answers("You have 25.")]
    [block] = ask(client, headers, "Show me every Acme job").json()["blocks"]

    assert block["type"] == "job_list"
    assert block["total"] == 25
    assert len(block["items"]) == 20
    params = {**block["filters"], "cursor": block["next_cursor"]}
    params = {name: value for name, value in params.items() if value is not None}
    rest = client.get("/applications", params=params, headers=headers).json()
    shown = [item["id"] for item in [*block["items"], *rest["items"]]]
    assert shown == ids[::-1]
    # The same format in both, so the page needs one component.
    assert block["items"][0].keys() == rest["items"][0].keys()


def test_oldest_first_with_a_limit(client, headers_for, fake_agent_model):
    headers = headers_for()
    add_jobs(client, headers, 5)
    fake_agent_model.replies = [
        show(oldest_first=True, limit=2, applied_from="2026-11-02"),
        answers("Here."),
    ]
    [block] = ask(client, headers).json()["blocks"]
    assert names(block["items"]) == ["Acme 1", "Acme 2"]
    params = {"applied_from": "2026-11-02", "oldest_first": True, "cursor": block["next_cursor"]}
    rest = client.get("/applications", params=params, headers=headers).json()
    assert names(rest["items"]) == ["Acme 3", "Acme 4"]


def test_the_oldest_30_in_two_calls(client, headers_for, fake_agent_model):
    headers = headers_for()
    ids = add_jobs(client, headers, 35)
    cursor = client.get(
        "/applications", params={"oldest_first": True, "limit": 20}, headers=headers
    ).json()["next_cursor"]
    fake_agent_model.replies = [
        show(oldest_first=True),
        show(oldest_first=True, limit=10, cursor=cursor),
        answers("Your oldest 30."),
    ]
    blocks = ask(client, headers).json()["blocks"]
    assert [item["id"] for block in blocks for item in block["items"]] == ids[:30]


def test_an_empty_list_is_not_shown(client, headers_for, fake_agent_model):
    headers = headers_for()
    add_jobs(client, headers, 1)
    fake_agent_model.replies = [show(company="Acmee"), show(company="Acme"), answers("One.")]
    blocks = ask(client, headers).json()["blocks"]
    assert [block["total"] for block in blocks] == [1]


def test_the_run_and_its_steps_are_saved(client, db, headers_for, fake_agent_model):
    headers = headers_for()
    add_jobs(client, headers, 1)
    fake_agent_model.replies = [
        asks_for(tool_call("list_applications", "call_1", company="Acme")),
        asks_for(tool_call("get_application", "call_2", application_id=str(uuid.uuid4()))),
        answers("One."),
    ]
    body = ask(client, headers, "How many?").json()

    run = db.scalar(select(AgentRun))
    assert str(run.conversation_id) == body["conversation_id"]
    assert (run.question, run.answer) == ("How many?", "One.")
    assert run.model == settings.agent_model
    assert run.model_calls == 3
    # Each scripted reply reports 1,000 input tokens.
    assert float(run.cost) == pytest.approx(3000 * PRICES[settings.agent_model].input / 1_000_000)

    found, missing = run.steps
    assert (found.position, found.tool, found.failed) == (1, "list_applications", False)
    assert found.arguments == {"company": "Acme"}
    assert found.result[1]["title"] == "Acme 0 · SWE Intern"
    assert (missing.position, missing.tool, missing.failed) == (2, "get_application", True)
    assert "No application has the ID" in missing.result


def test_a_follow_up_reads_the_conversation(client, headers_for, fake_agent_model):
    headers = headers_for()
    ids = add_jobs(client, headers, 2)
    fake_agent_model.replies = [
        show(),
        answers([cited("You have 2.", 0)]),
        answers("It's Acme 0."),
        answers("Bye."),
    ]
    first = ask(client, headers, "Show me every job").json()
    second = ask(client, headers, "Which is the second one?", first["conversation_id"]).json()
    ask(client, headers, "Thanks", first["conversation_id"])

    assert second["conversation_id"] == first["conversation_id"]
    _, question, answer, follow_up = fake_agent_model.calls[2][0]
    assert question == HumanMessage("Show me every job", id=question.id)
    assert answer == AIMessage("You have 2.", id=answer.id)  # without [1]
    assert f"2. Acme 0 · SWE Intern, application ID {ids[0]}" in follow_up.content
    assert follow_up.content.endswith("Which is the second one?")

    # Every question starts the same way, or caching wouldn't work.
    last_call = [message.content for message in fake_agent_model.calls[3][0]]
    assert last_call[1:4] == [question.content, answer.content, follow_up.content]
    assert last_call[4:] == ["It's Acme 0.", "Thanks"]


def test_a_new_question_does_not_read_other_conversations(client, headers_for, fake_agent_model):
    headers = headers_for()
    fake_agent_model.replies = [answers("Hi."), answers("Hi again.")]
    first = ask(client, headers, "Hello").json()
    second = ask(client, headers, "Hello again").json()
    assert first["conversation_id"] != second["conversation_id"]
    assert len(fake_agent_model.calls[1][0]) == 2  # the instructions and the question


def test_the_oldest_messages_are_dropped_first(client, headers_for, fake_agent_model, monkeypatch):
    headers = headers_for()
    fake_agent_model.replies = [answers("a" * 50), answers("b" * 50), answers("Done.")]
    monkeypatch.setattr(runs, "MAX_HISTORY_CHARACTERS", 80)
    conversation_id = ask(client, headers, "One").json()["conversation_id"]
    ask(client, headers, "Two", conversation_id)
    ask(client, headers, "Three", conversation_id)
    texts = [message.content for message in fake_agent_model.calls[2][0]]
    assert texts[1:] == ["Two", "b" * 50, "Three"]


def test_another_users_conversation_is_not_found(client, headers_for, fake_agent_model):
    fake_agent_model.replies = [answers("Secret.")]
    conversation_id = ask(client, headers_for("sub-a")).json()["conversation_id"]
    response = ask(client, headers_for("sub-b"), "What did we say?", conversation_id)
    assert response.status_code == 404
    assert len(fake_agent_model.calls) == 1


def test_a_failed_run_is_an_error_and_still_counts(client, db, headers_for, fake_agent_model):
    fake_agent_model.replies = [answers("Half", stop_reason="max_tokens")]
    response = ask(client, headers_for())
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "agent_failed"
    assert db.scalar(select(AgentRun)).answer is None


def test_daily_limit_per_user(client, db, headers_for, fake_agent_model, monkeypatch):
    monkeypatch.setattr(settings, "agent_daily_limit", 1)
    fake_agent_model.replies = [answers("1"), answers("2"), answers("3")]
    assert ask(client, headers_for("sub-a")).status_code == 200
    response = ask(client, headers_for("sub-a"))
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "agent_limit_reached"
    assert ask(client, headers_for("sub-b")).status_code == 200

    for run in db.scalars(select(AgentRun)):
        run.created_at -= timedelta(days=1, minutes=1)
    db.commit()
    assert ask(client, headers_for("sub-a")).status_code == 200


def test_needs_a_token(client):
    assert client.post("/agent", json={"question": "Hi"}).status_code == 401


def test_deleting_a_user_deletes_their_runs(client, db, headers_for, fake_agent_model):
    fake_agent_model.replies = [asks_for(tool_call("list_applications")), answers("None.")]
    ask(client, headers_for())
    db.delete(db.scalar(select(User)))
    db.commit()
    assert db.scalar(select(func.count()).select_from(AgentRun)) == 0
    assert db.scalar(select(func.count()).select_from(AgentStep)) == 0


def test_today_is_the_users_own_day(client, headers_for, fake_agent_model):
    fake_agent_model.replies = [answers("Hi!"), answers("Hi!")]
    # These two are 25 hours apart, so they're never on the same day.
    for time_zone in ["Pacific/Kiritimati", "Pacific/Pago_Pago"]:
        body = {"question": "Hi", "time_zone": time_zone}
        assert client.post("/agent", json=body, headers=headers_for()).status_code == 200
        today = datetime.now(ZoneInfo(time_zone)).date()
        instructions = fake_agent_model.calls[-1][0][0].content
        assert f"Today is {today}." in instructions


def test_an_unknown_time_zone_is_422(client, headers_for):
    body = {"question": "Hi", "time_zone": "Mars/Olympus"}
    assert client.post("/agent", json=body, headers=headers_for()).status_code == 422
