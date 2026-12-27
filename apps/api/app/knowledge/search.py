"""Hybrid search over the knowledge base.

Two searches run side by side, and their rankings are merged:
- keyword search (Postgres full text search) finds exact words such as "Kafka"
  or "SOC 2", which embeddings can miss;
- vector search (pgvector) finds chunks that mean the same thing in other words,
  such as "machine learning" for "ML".

A reranker then reads the question with each candidate and picks the best few.

A user only ever sees their own resumes and notes, plus the postings of jobs
they logged an application for.
"""

import logging
import re
import uuid
from dataclasses import dataclass, replace

from sqlalchemy import ColumnElement, and_, func, or_, select, text
from sqlalchemy.orm import Session

from app.knowledge.embeddings import Embedder, EmbeddingError
from app.knowledge.indexing import text_with_header
from app.knowledge.rerank import Reranker, RerankError
from app.models import Application, Chunk, Document, User

logger = logging.getLogger(__name__)

# How many chunks each search hands to the merge step.
CANDIDATES = 20
# The k in reciprocal rank fusion. 60 is the value from the original paper.
RRF_K = 60


@dataclass
class SearchHit:
    chunk_id: uuid.UUID
    source_type: str
    source_id: uuid.UUID
    title: str
    section: str | None
    content: str
    # The reranker's relevance (0 to 1), or the merged rank score if reranking failed.
    score: float
    reranked: bool = False


def visible_to(user: User) -> ColumnElement[bool]:
    """The documents this user is allowed to search."""
    applied_postings = select(Application.job_posting_id).where(Application.user_id == user.id)
    return or_(
        Document.user_id == user.id,
        and_(Document.source_type == "job_posting", Document.source_id.in_(applied_postings)),
    )


def searchable(user: User, source_types: tuple[str, ...] | None) -> ColumnElement[bool]:
    """The documents one search looks in: visible to the user, of the wanted types."""
    if source_types is None:
        return visible_to(user)
    return and_(visible_to(user), Document.source_type.in_(source_types))


def keyword_search(
    session: Session,
    user: User,
    query: str,
    source_types: tuple[str, ...] | None = None,
    limit: int = CANDIDATES,
) -> list[uuid.UUID]:
    """Chunk ids that contain any of the query's words, best match first.

    The words are joined with OR: Postgres would otherwise require every word in
    the same chunk, and a question like "what tech stack does the team use"
    would match almost nothing. Chunks with more of the words still rank higher.
    """
    any_word = " or ".join(re.findall(r"\w+", query))
    tsquery = func.websearch_to_tsquery("english", any_word)
    rank = func.ts_rank_cd(Chunk.search_vector, tsquery)
    statement = (
        select(Chunk.id)
        .join(Document)
        .where(searchable(user, source_types), Chunk.search_vector.bool_op("@@")(tsquery))
        .order_by(rank.desc(), Document.title, Chunk.chunk_index)  # keyword_search
        .limit(limit)
    )
    return list(session.scalars(statement))


def vector_search(
    session: Session,
    user: User,
    query_vector: list[float],
    source_types: tuple[str, ...] | None = None,
    limit: int = CANDIDATES,
) -> list[uuid.UUID]:
    """Chunk ids whose embeddings are closest to the query's, closest first."""
    # The HNSW index finds the nearest chunks first and applies the WHERE filter
    # after, so a filter that removes most chunks can leave fewer than `limit`.
    # Iterative scan keeps searching the index until it has enough.
    session.execute(text("SET LOCAL hnsw.iterative_scan = strict_order"))
    distance = Chunk.embedding.cosine_distance(query_vector)
    statement = (
        select(Chunk.id)
        .join(Document)
        .where(searchable(user, source_types))
        .order_by(distance, Document.title, Chunk.chunk_index)  # vector_search
        .limit(limit)
    )
    return list(session.scalars(statement))


def reciprocal_rank_fusion(
    rankings: list[list[uuid.UUID]], k: int = RRF_K
) -> dict[uuid.UUID, float]:
    """Merge ranked lists: each list gives an item 1 / (k + its rank).

    Items near the top of several lists score highest. Only ranks are used, so the
    two searches' scores, which aren't on the same scale, never need comparing.
    """
    scores: dict[uuid.UUID, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return scores


def hybrid_search(
    session: Session,
    embedder: Embedder,
    reranker: Reranker,
    user: User,
    query: str,
    source_types: tuple[str, ...] | None = None,
    limit: int = 8,
) -> list[SearchHit]:
    candidates = merged_candidates(session, embedder, user, query, source_types)
    try:
        return rerank(reranker, query, candidates, limit)
    except RerankError as exc:
        # The merged order is still a good answer, just a less careful one.
        logger.warning("rerank failed, using the merged order: %s", exc)
        return candidates[:limit]


def merged_candidates(
    session: Session,
    embedder: Embedder,
    user: User,
    query: str,
    source_types: tuple[str, ...] | None = None,
) -> list[SearchHit]:
    """Keyword and vector results merged with RRF, best first, before reranking."""
    rankings = [keyword_search(session, user, query, source_types)]
    try:
        query_vector = embedder.embed_query(query)
    except EmbeddingError as exc:
        # Keyword results are still useful, so search without vectors.
        logger.warning("query embedding failed, using keyword search only: %s", exc)
    else:
        rankings.append(vector_search(session, user, query_vector, source_types))

    scores = reciprocal_rank_fusion(rankings)
    merged = sorted(scores, key=lambda chunk_id: scores[chunk_id], reverse=True)
    return load_hits(session, merged, scores)


def rerank(reranker: Reranker, query: str, hits: list[SearchHit], limit: int) -> list[SearchHit]:
    """The best `limit` hits by the reranker's judgment, with its scores."""
    if len(hits) == 0:
        return []  # no API call for nothing
    documents = [text_with_header(hit.title, hit.section, hit.content) for hit in hits]
    results = reranker.rerank(query, documents, top_n=limit)
    return [replace(hits[result.index], score=result.score, reranked=True) for result in results]


def load_hits(
    session: Session, chunk_ids: list[uuid.UUID], scores: dict[uuid.UUID, float]
) -> list[SearchHit]:
    """Fetch the chunks with their documents, in the order of chunk_ids."""
    if len(chunk_ids) == 0:
        return []
    rows = session.execute(
        select(Chunk, Document).join(Document).where(Chunk.id.in_(chunk_ids))
    ).all()
    by_id = {chunk.id: (chunk, document) for chunk, document in rows}
    hits = []
    for chunk_id in chunk_ids:
        chunk, document = by_id[chunk_id]
        hits.append(
            SearchHit(
                chunk_id=chunk.id,
                source_type=document.source_type,
                source_id=document.source_id,
                title=document.title,
                section=chunk.section,
                content=chunk.content,
                score=scores[chunk_id],
            )
        )
    return hits
