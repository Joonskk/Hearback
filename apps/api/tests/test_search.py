"""Hybrid search: keyword + vector search merged with reciprocal rank fusion,
then reranked.

The embedder and reranker are the fakes from conftest.py: they compare words,
so search works offline.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.knowledge.embeddings import EmbeddingError
from app.knowledge.rerank import RerankError
from app.knowledge.retriever import HearbackRetriever
from app.knowledge.search import (
    SearchHit,
    hybrid_search,
    keyword_search,
    reciprocal_rank_fusion,
    rerank,
)
from app.models import Chunk, User

KAFKA_POSTING = (
    "About the role\n"
    "You'll build payment APIs used by millions of businesses.\n"
    "\n"
    "Requirements\n"
    "- Experience with Kafka streaming\n"
)
REACT_POSTING = (
    "About the role\n"
    "Build dashboards for our design tools.\n"
    "\n"
    "Requirements\n"
    "- React and TypeScript\n"
)


def create_application(client, headers, **fields) -> dict:
    body = {"company_name": "Acme", "title": "Backend Intern", **fields}
    response = client.post("/applications", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def search(client, headers, q: str, **params) -> list[dict]:
    response = client.get("/search", params={"q": q, **params}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["results"]


def test_rrf_rewards_items_ranked_high_in_both_lists() -> None:
    a, b, c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()

    scores = reciprocal_rank_fusion([[a, b], [b, c]], k=60)

    assert scores[a] == 1 / 61
    assert scores[b] == 1 / 62 + 1 / 61
    assert scores[c] == 1 / 62
    assert max(scores, key=lambda item: scores[item]) == b


def test_search_finds_the_matching_posting_chunk(client, headers_for) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)
    create_application(
        client, headers, company_name="Figma", title="Frontend Intern", description=REACT_POSTING
    )

    results = search(client, headers, "kafka")

    assert results[0]["title"] == "Acme · Backend Intern"
    assert results[0]["section"] == "Requirements"
    assert results[0]["content"] == "- Experience with Kafka streaming"
    assert results[0]["source_type"] == "job_posting"


def test_search_covers_notes(client, headers_for) -> None:
    headers = headers_for()
    create_application(client, headers, notes="Recruiter said the team uses Rust.")

    results = search(client, headers, "rust")

    assert results[0]["source_type"] == "application_note"
    assert results[0]["title"] == "Notes · Acme · Backend Intern"


def test_word_forms_match(client, headers_for) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)

    # "streams" and "streaming" both stem to "stream".
    results = search(client, headers, "streams")

    assert results[0]["content"] == "- Experience with Kafka streaming"


def test_keyword_search_matches_any_word_of_a_question(client, headers_for, db: Session) -> None:
    create_application(client, headers_for("sub-a"), description=KAFKA_POSTING)
    user = db.scalar(select(User).where(User.google_sub == "sub-a"))

    chunk_ids = keyword_search(db, user, "which streaming tools does the team want")

    assert len(chunk_ids) == 1
    assert db.get(Chunk, chunk_ids[0]).content == "- Experience with Kafka streaming"


def test_other_users_notes_are_hidden(client, headers_for) -> None:
    create_application(client, headers_for("sub-a"), notes="Recruiter said the team uses Rust.")
    headers_b = headers_for("sub-b")
    create_application(client, headers_b, company_name="Figma", notes="Nothing yet")

    results = search(client, headers_b, "rust")

    assert not any("Rust" in result["content"] for result in results)


def test_postings_are_visible_only_after_logging_them(client, headers_for) -> None:
    url = "https://jobs.example.com/acme/backend"
    create_application(client, headers_for("sub-a"), url=url, description=KAFKA_POSTING)
    headers_b = headers_for("sub-b")
    create_application(client, headers_b, company_name="Figma", description=REACT_POSTING)

    assert not any("Kafka" in result["content"] for result in search(client, headers_b, "kafka"))

    # User B logs the same job: the shared posting becomes searchable for them too.
    create_application(client, headers_b, url=url)
    assert any("Kafka" in result["content"] for result in search(client, headers_b, "kafka"))


def test_search_falls_back_to_keywords_when_embedding_fails(
    client, headers_for, fake_embedder
) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)
    fake_embedder.error = EmbeddingError("OpenAI is down")

    results = search(client, headers, "kafka")

    assert results[0]["content"] == "- Experience with Kafka streaming"


def test_odd_queries_do_not_crash(client, headers_for) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)

    # Only stop words, search operators, and punctuation: no error, just results.
    for q in ["the", '"kafka streaming" -java', "C++ OR (Go)", "'; DROP TABLE chunks; --"]:
        search(client, headers, q)


def test_limit_caps_the_results(client, headers_for) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)

    assert len(search(client, headers, "role requirements", limit=1)) == 1


def test_search_with_nothing_indexed_is_empty(client, headers_for) -> None:
    assert search(client, headers_for(), "kafka") == []


def test_blank_query_is_rejected(client, headers_for) -> None:
    response = client.get("/search", params={"q": "   "}, headers=headers_for())
    assert response.status_code == 422


def test_search_requires_sign_in(client) -> None:
    assert client.get("/search", params={"q": "kafka"}).status_code == 401


def test_retriever_returns_langchain_documents(
    client, headers_for, db: Session, fake_embedder, fake_reranker
) -> None:
    create_application(client, headers_for("sub-a"), description=KAFKA_POSTING)
    user = db.scalar(select(User).where(User.google_sub == "sub-a"))
    retriever = HearbackRetriever(
        session=db, embedder=fake_embedder, reranker=fake_reranker, user=user, k=2
    )

    documents = retriever.invoke("kafka")

    assert len(documents) <= 2
    assert documents[0].page_content == "- Experience with Kafka streaming"
    assert documents[0].metadata["title"] == "Acme · Backend Intern"
    assert documents[0].metadata["section"] == "Requirements"
    assert documents[0].metadata["source_type"] == "job_posting"


def test_source_types_limits_the_search(
    client, headers_for, db: Session, fake_embedder, fake_reranker
) -> None:
    create_application(
        client, headers_for("sub-a"), description=KAFKA_POSTING, notes="Asked about Kafka"
    )
    user = db.scalar(select(User).where(User.google_sub == "sub-a"))

    def found(source_types: tuple[str, ...] | None) -> set[str]:
        hits = hybrid_search(
            db, fake_embedder, fake_reranker, user, "kafka", source_types=source_types
        )
        return {hit.source_type for hit in hits}

    assert found(None) == {"job_posting", "application_note"}
    assert found(("application_note",)) == {"application_note"}
    assert found(("resume",)) == set()


def make_hit(content: str) -> SearchHit:
    return SearchHit(
        chunk_id=uuid.uuid4(),
        source_type="job_posting",
        source_id=uuid.uuid4(),
        title="Acme · Backend Intern",
        section="Requirements",
        content=content,
        score=0.01,
    )


def test_rerank_reorders_hits_and_uses_its_scores(fake_reranker) -> None:
    hits = [make_hit("Python and SQL"), make_hit("Rust, fully remote"), make_hit("Go")]

    reranked = rerank(fake_reranker, "remote rust job", hits, limit=2)

    assert [hit.content for hit in reranked] == ["Rust, fully remote", "Python and SQL"]
    assert reranked[0].score == 2 / 3  # 2 of the 3 query words
    # The reranker sees the same header the embedding model saw.
    assert fake_reranker.calls[0][0] == "Acme · Backend Intern · Requirements\n\nPython and SQL"


def test_rerank_with_no_hits_makes_no_call(fake_reranker) -> None:
    assert rerank(fake_reranker, "kafka", [], limit=8) == []
    assert fake_reranker.calls == []


def test_search_returns_reranker_scores(client, headers_for) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)

    results = search(client, headers, "kafka streaming")

    assert results[0]["content"] == "- Experience with Kafka streaming"
    assert results[0]["score"] == 1.0  # both query words are in the chunk


def test_search_keeps_the_merged_order_when_rerank_fails(
    client, headers_for, fake_reranker
) -> None:
    headers = headers_for()
    create_application(client, headers, description=KAFKA_POSTING)
    fake_reranker.error = RerankError("Cohere is down")

    results = search(client, headers, "kafka")

    assert results[0]["content"] == "- Experience with Kafka streaming"
    assert results[0]["score"] < 1 / 30  # a merged rank score, not a relevance score
