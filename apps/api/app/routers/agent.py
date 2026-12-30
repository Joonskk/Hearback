import uuid
from datetime import datetime

from fastapi import APIRouter

from app.agent import runs
from app.agent.graph import AgentError, AgentModelDep, create_agent
from app.agent.tools import AgentTools
from app.auth import CurrentUserDep
from app.db import SessionDep
from app.errors import APIError
from app.knowledge.embeddings import EmbedderDep
from app.knowledge.rerank import RerankerDep
from app.schemas import (
    AgentRequest,
    AgentResponse,
    AgentSource,
    AgentStepOut,
    JobListBlock,
    StatusProposalBlock,
)
from app.services import proposals

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("")
def ask_agent(
    body: AgentRequest,
    user: CurrentUserDep,
    session: SessionDep,
    embedder: EmbedderDep,
    reranker: RerankerDep,
    model: AgentModelDep,
) -> AgentResponse:
    run = runs.start_run(session, user, body.question, body.conversation_id)
    tools = AgentTools(session, embedder, reranker, user, body.time_zone)
    agent = create_agent(model, tools.as_langchain_tools())
    try:
        today = datetime.now(body.time_zone).date()
        result = agent.run(runs.conversation(session, user, run), today)
    except AgentError as exc:
        raise APIError(
            503, "agent_failed", "The AI service couldn't answer right now. Try again later."
        ) from exc
    runs.finish_run(session, run, result, tools.shown_lists, tools.proposals)

    return AgentResponse(
        conversation_id=run.conversation_id,
        answer=result.answer,
        steps=[AgentStepOut.model_validate(step) for step in run.steps],
        sources=[AgentSource.model_validate(source) for source in result.sources],
        blocks=[
            *[JobListBlock.model_validate(shown) for shown in tools.shown_lists],
            *[StatusProposalBlock.model_validate(proposal) for proposal in tools.proposals],
        ],
        stopped_early=result.stopped_early,
    )


@router.post("/proposals/{proposal_id}/approve")
def approve_proposal(
    proposal_id: uuid.UUID, user: CurrentUserDep, session: SessionDep
) -> StatusProposalBlock:
    return StatusProposalBlock.model_validate(proposals.approve(session, user, proposal_id))


@router.post("/proposals/{proposal_id}/dismiss")
def dismiss_proposal(
    proposal_id: uuid.UUID, user: CurrentUserDep, session: SessionDep
) -> StatusProposalBlock:
    return StatusProposalBlock.model_validate(proposals.dismiss(session, user, proposal_id))
