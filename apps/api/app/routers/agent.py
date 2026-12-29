from fastapi import APIRouter

from app.agent import runs
from app.agent.graph import AgentError, AgentModelDep, create_agent
from app.agent.tools import AgentTools
from app.auth import CurrentUserDep
from app.db import SessionDep
from app.errors import APIError
from app.knowledge.embeddings import EmbedderDep
from app.knowledge.rerank import RerankerDep
from app.schemas import AgentRequest, AgentResponse, AgentSource, JobListBlock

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
    tools = AgentTools(session, embedder, reranker, user)
    agent = create_agent(model, tools.as_langchain_tools())
    try:
        result = agent.run(runs.conversation(session, user, run))
    except AgentError as exc:
        raise APIError(
            503, "agent_failed", "The AI service couldn't answer right now. Try again later."
        ) from exc
    runs.finish_run(session, run, result, tools.shown_lists)

    return AgentResponse(
        conversation_id=run.conversation_id,
        answer=result.answer,
        sources=[AgentSource.model_validate(source) for source in result.sources],
        blocks=[JobListBlock.model_validate(shown) for shown in tools.shown_lists],
        stopped_early=result.stopped_early,
    )
