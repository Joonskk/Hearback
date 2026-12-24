"""The OpenAI embedder, with a fake HTTP server instead of the real API."""

import json

import httpx2
import openai
import pytest

from app.knowledge.embeddings import EmbeddingError, OpenAIEmbedder


def embedder_answering(status: int = 200) -> OpenAIEmbedder:
    """An OpenAIEmbedder whose HTTP requests get a canned answer."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        if status != 200:
            return httpx2.Response(status, json={"error": {"message": "down", "type": "server"}})
        texts = json.loads(request.content)["input"]
        # Answer in reverse order: the embedder must put them back by "index".
        data = [
            {"object": "embedding", "index": index, "embedding": [float(index), 0.5]}
            for index in reversed(range(len(texts)))
        ]
        return httpx2.Response(
            200,
            json={
                "object": "list",
                "data": data,
                "model": "text-embedding-3-small",
                "usage": {"prompt_tokens": 12, "total_tokens": 12},
            },
        )

    embedder = OpenAIEmbedder(api_key="test", model="text-embedding-3-small")
    embedder.client = openai.OpenAI(
        api_key="test",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )
    return embedder


def test_vectors_come_back_in_input_order() -> None:
    vectors = embedder_answering().embed_documents(["first", "second", "third"])

    assert vectors == [[0.0, 0.5], [1.0, 0.5], [2.0, 0.5]]


def test_embed_query_returns_one_vector() -> None:
    assert embedder_answering().embed_query("question") == [0.0, 0.5]


def test_api_error_becomes_an_embedding_error() -> None:
    with pytest.raises(EmbeddingError):
        embedder_answering(status=500).embed_documents(["text"])


def test_missing_key_is_an_embedding_error_not_a_crash() -> None:
    embedder = OpenAIEmbedder(api_key=None, model="text-embedding-3-small")

    with pytest.raises(EmbeddingError, match="OPENAI_API_KEY"):
        embedder.embed_documents(["text"])
