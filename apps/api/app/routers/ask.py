from dataclasses import asdict

from fastapi import APIRouter

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.errors import APIError
from app.knowledge.answer import AnswererDep, AnswerError, ask
from app.knowledge.embeddings import EmbedderDep
from app.knowledge.rerank import RerankerDep
from app.schemas import AskRequest, AskResponse, AskSource

router = APIRouter(prefix="/ask", tags=["ask"])


@router.post("")
def ask_question(
    body: AskRequest,
    user: CurrentUserDep,
    session: SessionDep,
    embedder: EmbedderDep,
    reranker: RerankerDep,
    answerer: AnswererDep,
) -> AskResponse:
    try:
        result = ask(session, embedder, reranker, answerer, user, body.question)
    except AnswerError as exc:
        raise APIError(
            503, "answer_failed", "The AI service couldn't answer right now. Try again later."
        ) from exc
    # asdict turns each hit into a dict of its fields; Pydantic ignores the ones
    # AskSource doesn't have.
    sources = [
        AskSource(number=number, **asdict(hit))
        for number, hit in enumerate(result.sources, start=1)
    ]
    return AskResponse(answer=result.answer, found=result.found, sources=sources)
