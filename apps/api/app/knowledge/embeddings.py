"""Turning text into embedding vectors.

The rest of the app only knows about the Embedder interface, the same pattern as
ResumeParser, so tests use a fake and the provider can change without touching
the indexing code. The method names match LangChain's Embeddings interface.
"""

import logging
from typing import Annotated, Protocol, runtime_checkable

import openai
from fastapi import Depends

from app.config import settings
from app.models import EMBEDDING_DIMENSIONS

logger = logging.getLogger(__name__)


class EmbeddingError(Exception):
    """The embedding call failed. The text wasn't embedded and nothing was saved."""


@runtime_checkable
class Embedder(Protocol):
    # Stored on each document, so a model change can be detected and re-indexed.
    model: str

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class OpenAIEmbedder:
    def __init__(self, api_key: str | None, model: str) -> None:
        self.model = model
        # The SDK refuses to create a client without a key, so a missing key turns
        # into an EmbeddingError on first use instead of a crash when the app starts.
        self.client: openai.OpenAI | None = None
        if api_key is not None:
            self.client = openai.OpenAI(api_key=api_key, timeout=20.0, max_retries=2)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if self.client is None:
            raise EmbeddingError("OPENAI_API_KEY is not set")
        try:
            # One request for all the texts: much faster than one request per text.
            # `dimensions` matches the vector column, so larger models (3,072 numbers
            # by default) fit too: OpenAI shortens their embeddings for us.
            response = self.client.embeddings.create(
                model=self.model, input=texts, dimensions=EMBEDDING_DIMENSIONS
            )
        except openai.APIError as exc:
            logger.warning("embedding request failed: %s", exc)
            raise EmbeddingError(str(exc)) from exc

        logger.info(
            "embedded %d texts: model=%s tokens=%d",
            len(texts),
            response.model,
            response.usage.total_tokens,
        )
        # Each result carries the position of its input, so sort by it to be safe.
        results = sorted(response.data, key=lambda item: item.index)
        return [item.embedding for item in results]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


# One client for the whole app, reused for every request (same idea as resume_parser).
embedder = OpenAIEmbedder(api_key=settings.openai_api_key, model=settings.embedding_model)


def get_embedder() -> Embedder:
    return embedder


EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
