"""Reranking: a second, more careful pass over the search results.

Search finds about 40 candidate chunks quickly, but it judges the question and
each chunk separately. A reranker reads the question and a chunk together, so it
can tell "remote Rust job" from "Rust job in Seattle". It's too slow to run over
every chunk, so it only reorders the candidates.
"""

import logging
from dataclasses import dataclass
from typing import Annotated, Protocol, runtime_checkable

import cohere
import httpx
from cohere.core.api_error import ApiError
from fastapi import Depends

from app.config import settings

logger = logging.getLogger(__name__)


class RerankError(Exception):
    """The rerank call failed. Search still works, in its original order."""


@dataclass
class RerankResult:
    index: int  # position of the document in the list that was sent
    score: float  # relevance from 0 to 1


@runtime_checkable
class Reranker(Protocol):
    model: str

    def rerank(self, query: str, documents: list[str], top_n: int) -> list[RerankResult]: ...


class CohereReranker:
    def __init__(self, api_key: str | None, model: str, max_retries: int = 1) -> None:
        self.model = model
        self.client: cohere.ClientV2 | None = None
        if api_key is not None:
            self.client = cohere.ClientV2(api_key=api_key, timeout=10.0, max_retries=max_retries)

    def rerank(self, query: str, documents: list[str], top_n: int) -> list[RerankResult]:
        """The top_n documents, most relevant first."""
        if self.client is None:
            raise RerankError("COHERE_API_KEY is not set")
        try:
            response = self.client.rerank(
                model=self.model, query=query, documents=documents, top_n=top_n
            )
        except (ApiError, httpx.HTTPError) as exc:
            logger.warning("rerank request failed: %s", exc)
            raise RerankError(str(exc)) from exc

        logger.info("reranked %d documents: model=%s", len(documents), self.model)
        return [
            RerankResult(index=result.index, score=result.relevance_score)
            for result in response.results
        ]


reranker = CohereReranker(api_key=settings.cohere_api_key, model=settings.rerank_model)


def get_reranker() -> Reranker:
    return reranker


RerankerDep = Annotated[Reranker, Depends(get_reranker)]
