from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import StringConstraints

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.knowledge.embeddings import EmbedderDep
from app.knowledge.rerank import RerankerDep
from app.knowledge.search import hybrid_search
from app.schemas import SearchResult, SearchResults

router = APIRouter(prefix="/search", tags=["search"])


@router.get("")
def search(
    q: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500), Query()
    ],
    user: CurrentUserDep,
    session: SessionDep,
    embedder: EmbedderDep,
    reranker: RerankerDep,
    limit: Annotated[int, Query(ge=1, le=20)] = 8,
) -> SearchResults:
    hits = hybrid_search(session, embedder, reranker, user, q, limit=limit)
    return SearchResults(results=[SearchResult.model_validate(hit) for hit in hits])
