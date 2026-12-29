"""Saving the agent's runs, and turning earlier ones into the conversation so far."""

import re
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agent.graph import AgentResult
from app.agent.tools import JobList, application_name
from app.config import settings
from app.errors import APIError
from app.models import AgentProposal, AgentRun, AgentStep, User

# How much of the earlier conversation Claude reads again: about 8,000 tokens.
MAX_HISTORY_CHARACTERS = 32_000


def start_run(
    session: Session, user: User, question: str, conversation_id: uuid.UUID | None
) -> AgentRun:
    """Save the question before running it, so it counts even if the run fails."""
    now = datetime.now(UTC)
    runs_today = session.scalar(
        select(func.count()).where(
            AgentRun.user_id == user.id, AgentRun.created_at >= now - timedelta(days=1)
        )
    )
    if runs_today >= settings.agent_daily_limit:
        raise APIError(
            429,
            "agent_limit_reached",
            f"You've asked {settings.agent_daily_limit} questions in the last 24 hours. "
            "Try again later.",
        )
    if conversation_id is not None and len(earlier_runs(session, user, conversation_id)) == 0:
        raise APIError(404, "not_found", "Conversation not found")

    run = AgentRun(
        user_id=user.id,
        conversation_id=conversation_id or uuid.uuid4(),
        created_at=now,
        question=question,
        model=settings.agent_model,
    )
    session.add(run)
    session.commit()
    return run


def earlier_runs(session: Session, user: User, conversation_id: uuid.UUID) -> list[AgentRun]:
    """The conversation's answered questions, oldest first."""
    query = (
        select(AgentRun)
        .where(
            AgentRun.user_id == user.id,
            AgentRun.conversation_id == conversation_id,
            AgentRun.answer.is_not(None),
        )
        .order_by(AgentRun.created_at)
    )
    return list(session.scalars(query))


def conversation(session: Session, user: User, run: AgentRun) -> list[AnyMessage]:
    """What Claude reads: earlier questions and answers as text, then the new question.

    Earlier tool results are left out, because they're long and may be out of date.
    """
    messages: list[AnyMessage] = []
    shown = ""  # goes with the next question, since the user has seen it by then
    recent = recent_enough(earlier_runs(session, user, run.conversation_id))
    for earlier in recent:
        messages.append(HumanMessage(shown + earlier.question))
        messages.append(AIMessage(without_marks(earlier.answer)))
        shown = describe_shown(earlier)
    messages.append(HumanMessage(shown + describe_decisions(recent) + run.question))
    return messages


def recent_enough(runs: list[AgentRun]) -> list[AgentRun]:
    """The newest runs that fit in the limit, still oldest first."""
    kept: list[AgentRun] = []
    characters = 0
    for run in reversed(runs):
        characters += len(run.question) + len(run.answer) + len(describe_shown(run))
        if characters > MAX_HISTORY_CHARACTERS:
            break
        kept.append(run)
    kept.reverse()
    return kept


def without_marks(answer: str) -> str:
    """The answer without [1], [2]...: their sources aren't in the conversation anymore."""
    return re.sub(r"\[\d+\]", "", answer)


def describe_shown(run: AgentRun) -> str:
    """What the page showed below an answer, in words for Claude."""
    text = ""
    for shown in run.shown_lists or []:
        text += f"(The page showed this list of {shown['total']} applications. "
        text += f"Filters: {shown['filters']}. Oldest first: {shown['oldest_first']}. "
        text += f"Cursor for the next ones: {shown['next_cursor']}.\n"
        for number, item in enumerate(shown["items"], start=1):
            text += f"{number}. {item['name']}, application ID {item['id']}\n"
        text += ")\n\n"
    for proposal in run.proposals:
        text += f"(The page showed your suggestion for {application_name(proposal.application)}, "
        text += f"application ID {proposal.application_id}: "
        text += f"{proposal.from_status} → {proposal.to_status}.)\n\n"
    return text


def describe_decisions(runs: list[AgentRun]) -> str:
    """What the user has decided by now. It goes with the new question, not with old messages,
    because the user may have decided after those were written."""
    decisions = [
        f"- {application_name(proposal.application)}, "
        f"{proposal.from_status} → {proposal.to_status}: {proposal.decision or 'no decision yet'}\n"
        for run in runs
        for proposal in run.proposals
    ]
    if not decisions:
        return ""
    return f"(The user's decisions on your suggestions, as of now:\n{''.join(decisions)})\n\n"


def finish_run(
    session: Session,
    run: AgentRun,
    result: AgentResult,
    shown_lists: list[JobList],
    proposals: list[AgentProposal],
) -> None:
    run.answer = result.answer
    run.model_calls = result.model_calls
    run.cost = Decimal(str(result.cost))
    run.stopped_early = result.stopped_early
    run.shown_lists = [
        {
            "filters": shown.filters.model_dump(mode="json", exclude_none=True),
            "oldest_first": shown.oldest_first,
            "total": shown.total,
            "next_cursor": shown.next_cursor,
            "items": [
                {"id": str(application.id), "name": application_name(application)}
                for application in shown.items
            ],
        }
        for shown in shown_lists
    ]
    run.steps = tool_steps(result.messages)
    run.proposals = proposals
    session.commit()


def tool_steps(messages: list[AnyMessage]) -> list[AgentStep]:
    """One step for each tool call, with its result."""
    results = {
        message.tool_call_id: message for message in messages if isinstance(message, ToolMessage)
    }
    steps: list[AgentStep] = []
    for message in messages:
        if not isinstance(message, AIMessage):
            continue
        for call in message.tool_calls:
            result = results[call["id"]]
            steps.append(
                AgentStep(
                    position=len(steps) + 1,
                    tool=call["name"],
                    arguments=call["args"],
                    result=result.content,
                    failed=result.status == "error",
                )
            )
    return steps
