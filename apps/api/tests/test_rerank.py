"""The Cohere reranker, without calling Cohere."""

from types import SimpleNamespace

import pytest
from cohere.core.api_error import ApiError

from app.knowledge.rerank import CohereReranker, RerankError


def test_missing_key_raises_rerank_error() -> None:
    reranker = CohereReranker(api_key=None, model="rerank-v5.0-pro")

    with pytest.raises(RerankError):
        reranker.rerank("kafka", ["a", "b"], top_n=1)


class StubClient:
    """Returns a canned response shaped like Cohere's."""

    def __init__(self) -> None:
        self.kwargs: dict = {}

    def rerank(self, **kwargs) -> SimpleNamespace:
        self.kwargs = kwargs
        return SimpleNamespace(
            results=[
                SimpleNamespace(index=2, relevance_score=0.91),
                SimpleNamespace(index=0, relevance_score=0.40),
            ]
        )


def test_results_keep_cohere_order_and_scores() -> None:
    reranker = CohereReranker(api_key="test-key", model="rerank-v5.0-pro")
    stub = StubClient()
    reranker.client = stub  # type: ignore[assignment]

    results = reranker.rerank("kafka", ["a", "b", "c"], top_n=2)

    assert [(result.index, result.score) for result in results] == [(2, 0.91), (0, 0.40)]
    assert stub.kwargs == {
        "model": "rerank-v5.0-pro",
        "query": "kafka",
        "documents": ["a", "b", "c"],
        "top_n": 2,
    }


class FailingClient:
    def rerank(self, **kwargs) -> SimpleNamespace:
        raise ApiError(status_code=429, body="too many requests")


def test_api_errors_become_rerank_errors() -> None:
    reranker = CohereReranker(api_key="test-key", model="rerank-v5.0-pro")
    reranker.client = FailingClient()  # type: ignore[assignment]

    with pytest.raises(RerankError):
        reranker.rerank("kafka", ["a"], top_n=1)
