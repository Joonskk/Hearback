from dataclasses import asdict
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter
from sqlalchemy import func, select

from app.auth import CurrentUserDep
from app.config import settings
from app.db import SessionDep
from app.errors import APIError
from app.knowledge.answer import AnswererDep, AnswerError, ask
from app.knowledge.embeddings import EmbedderDep
from app.knowledge.rerank import RerankerDep
from app.models import AskLog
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
    # Every question costs money (embedding, rerank and Claude), so cap it per user.
    since = datetime.now(UTC) - timedelta(days=1)
    asked_today = session.scalar(
        select(func.count()).where(AskLog.user_id == user.id, AskLog.created_at >= since)
    )
    if asked_today >= settings.ask_daily_limit:
        raise APIError(
            429,
            "ask_limit_reached",
            f"You've asked {settings.ask_daily_limit} questions in the last 24 hours. "
            "Try again later.",
        )

    try:
        result = ask(session, embedder, reranker, answerer, user, body.question)
    except AnswerError as exc:
        raise APIError(
            503, "answer_failed", "The AI service couldn't answer right now. Try again later."
        ) from exc
    session.add(AskLog(user_id=user.id, found=result.found))
    session.commit()

    # asdict turns each hit into a dict of its fields; Pydantic ignores the ones
    # AskSource doesn't have.
    sources = [
        AskSource(number=number, **asdict(hit))
        for number, hit in enumerate(result.sources, start=1)
    ]
    return AskResponse(answer=result.answer, found=result.found, sources=sources)
