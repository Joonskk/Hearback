"""Status changes the agent suggests, and what happens when the user decides.

Claude is the scripted model from conftest.py. The tools and the database are real.
"""

import uuid

import pytest
from sqlalchemy import func, select

from app.models import AgentProposal
from tests.test_agent_api import add_jobs, ask
from tests.test_agent_loop import answers, asks_for, tool_call


def suggest(application_id: str, to_status: str = "interview", call_id: str = "call_1"):
    return tool_call(
        "propose_status_change", call_id, application_id=application_id, to_status=to_status
    )


def decide(client, headers, proposal_id: str, decision: str):
    return client.post(f"/agent/proposals/{proposal_id}/{decision}", headers=headers)


def get_job(client, headers, application_id: str) -> dict:
    return client.get(f"/applications/{application_id}", headers=headers).json()


def set_status(client, headers, application_id: str, to_status: str) -> None:
    body = {"to_status": to_status}
    response = client.post(f"/applications/{application_id}/status", json=body, headers=headers)
    assert response.status_code == 200


@pytest.fixture
def headers(headers_for) -> dict[str, str]:
    return headers_for()


@pytest.fixture
def job_id(client, headers) -> str:
    return add_jobs(client, headers, 1)[0]


@pytest.fixture
def run(client, headers, job_id, fake_agent_model) -> dict:
    """The response to a question where the agent suggested applied → interview."""
    fake_agent_model.replies = [asks_for(suggest(job_id)), answers("Approve it below.")]
    return ask(client, headers, "Acme invited me to an interview").json()


def test_a_suggestion_changes_nothing(client, headers, job_id, run):
    [block] = run["blocks"]
    assert block["type"] == "status_proposal"
    assert block["application"]["id"] == job_id
    assert (block["from_status"], block["to_status"]) == ("applied", "interview")
    assert block["decision"] is None

    job = get_job(client, headers, job_id)
    assert job["status"] == "applied"
    assert len(job["events"]) == 1


def test_approving_changes_the_status(client, headers, job_id, run):
    response = decide(client, headers, run["blocks"][0]["id"], "approve")
    assert response.status_code == 200
    assert response.json()["decision"] == "approved"
    assert response.json()["application"]["status"] == "interview"

    job = get_job(client, headers, job_id)
    assert job["status"] == "interview"
    event = job["events"][0]
    assert (event["from_status"], event["to_status"]) == ("applied", "interview")
    assert event["source"] == "agent"
    assert job["last_event_at"] == event["occurred_at"]


def test_dismissing_changes_nothing(client, headers, job_id, run):
    response = decide(client, headers, run["blocks"][0]["id"], "dismiss")
    assert response.status_code == 200
    assert response.json()["decision"] == "dismissed"
    assert get_job(client, headers, job_id)["status"] == "applied"


@pytest.mark.parametrize("first", ["approve", "dismiss"])
@pytest.mark.parametrize("second", ["approve", "dismiss"])
def test_only_one_decision(client, headers, job_id, run, first, second):
    proposal_id = run["blocks"][0]["id"]
    decide(client, headers, proposal_id, first)
    before = get_job(client, headers, job_id)

    response = decide(client, headers, proposal_id, second)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "proposal_decided"
    assert get_job(client, headers, job_id) == before


def test_an_outdated_suggestion_cannot_be_approved(client, headers, job_id, run):
    set_status(client, headers, job_id, "assessment")
    proposal_id = run["blocks"][0]["id"]

    response = decide(client, headers, proposal_id, "approve")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "proposal_outdated"
    assert get_job(client, headers, job_id)["status"] == "assessment"
    assert decide(client, headers, proposal_id, "dismiss").status_code == 200


@pytest.mark.parametrize("decision", ["approve", "dismiss"])
def test_another_users_proposal_is_not_found(client, headers_for, headers, job_id, run, decision):
    response = decide(client, headers_for("sub-b"), run["blocks"][0]["id"], decision)
    assert response.status_code == 404
    assert get_job(client, headers, job_id)["status"] == "applied"


def test_a_decision_needs_a_token(client):
    assert client.post(f"/agent/proposals/{uuid.uuid4()}/approve").status_code == 401


@pytest.mark.parametrize(
    ("current", "to_status"),
    [
        ("applied", "applied"),  # already there
        ("rejected", "interview"),  # a correction, only by hand
        ("interview", "stale"),  # only set by the system
    ],
)
def test_the_state_machine_checks_suggestions(
    client, headers, job_id, fake_agent_model, current, to_status
):
    if current != "applied":
        set_status(client, headers, job_id, current)
    fake_agent_model.replies = [asks_for(suggest(job_id, to_status)), answers("I can't.")]
    assert ask(client, headers).json()["blocks"] == []
    result = fake_agent_model.calls[1][0][-1]
    assert result.status == "error"
    assert f"from {current} to {to_status}" in result.content


def test_the_agent_cannot_suggest_changes_to_another_users_job(
    client, headers_for, job_id, fake_agent_model
):
    fake_agent_model.replies = [asks_for(suggest(job_id)), answers("I can't find it.")]
    assert ask(client, headers_for("sub-b")).json()["blocks"] == []
    assert "No application has the ID" in fake_agent_model.calls[1][0][-1].content


def test_several_suggestions_keep_their_order(client, headers, fake_agent_model):
    ids = add_jobs(client, headers, 3)
    calls = [suggest(id_, "rejected", f"call_{n}") for n, id_ in enumerate(ids)]
    fake_agent_model.replies = [asks_for(*calls), answers("Three.")]
    blocks = ask(client, headers).json()["blocks"]
    assert [block["application"]["id"] for block in blocks] == ids


def test_a_failed_run_leaves_no_suggestion(client, db, headers, job_id, fake_agent_model):
    fake_agent_model.replies = [
        asks_for(suggest(job_id)),
        answers("Half", stop_reason="max_tokens"),
    ]
    assert ask(client, headers).status_code == 503
    assert db.scalar(select(func.count()).select_from(AgentProposal)) == 0


@pytest.mark.parametrize(
    ("decision", "words"),
    [(None, "no decision yet"), ("approve", "approved"), ("dismiss", "dismissed")],
)
def test_a_follow_up_knows_the_decision(
    client, headers, job_id, run, fake_agent_model, decision, words
):
    if decision is not None:
        decide(client, headers, run["blocks"][0]["id"], decision)
    fake_agent_model.replies.append(answers("Yes."))
    ask(client, headers, "Did it change?", run["conversation_id"])
    question = fake_agent_model.calls[2][0][-1].content
    assert f"Acme 0 · SWE Intern, application ID {job_id}: applied → interview" in question
    assert f"- Acme 0 · SWE Intern, applied → interview: {words}" in question


def test_deleting_an_application_deletes_its_suggestions(client, db, headers, job_id, run):
    assert client.delete(f"/applications/{job_id}", headers=headers).status_code == 204
    assert db.scalar(select(func.count()).select_from(AgentProposal)) == 0
