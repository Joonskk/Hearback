"""Hybrid search as a LangChain retriever.

LangChain chains and agents accept any BaseRetriever,
so wrapping our search in one lets them use it without knowing how it works.
"""

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document as LangChainDocument
from langchain_core.retrievers import BaseRetriever
from sqlalchemy.orm import Session

from app.knowledge.embeddings import Embedder
from app.knowledge.rerank import Reranker
from app.knowledge.search import hybrid_search
from app.models import User


class HearbackRetriever(BaseRetriever):
    session: Session
    embedder: Embedder
    reranker: Reranker
    user: User
    k: int = 8

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> list[LangChainDocument]:
        hits = hybrid_search(
            self.session, self.embedder, self.reranker, self.user, query, limit=self.k
        )
        return [
            LangChainDocument(
                page_content=hit.content,
                metadata={
                    "chunk_id": str(hit.chunk_id),
                    "source_type": hit.source_type,
                    "source_id": str(hit.source_id),
                    "title": hit.title,
                    "section": hit.section,
                    "score": hit.score,
                },
            )
            for hit in hits
        ]
