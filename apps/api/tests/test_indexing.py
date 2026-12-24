"""Keeping documents and chunks in sync with postings and notes.

The embedder is always the fake from conftest.py, so nothing here calls OpenAI.
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.knowledge import indexing
from app.knowledge.embeddings import EmbeddingError
from app.models import Application, Chunk, Document, JobPosting
from app.reindex import reindex_all

DESCRIPTION = (
    "About the role\n"
    "You'll build payment APIs used by millions of businesses.\n"
    "\n"
    "Requirements\n"
    "- Python and PostgreSQL\n"
    "- Experience with Kafka streaming\n"
)


def create_application(client, headers, **fields) -> dict:
    body = {"company_name": "Acme", "title": "Backend Intern", **fields}
    response = client.post("/applications", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def posting_id(db: Session, application: dict) -> str:
    application_id = uuid.UUID(application["id"])
    return str(
        db.scalar(select(Application.job_posting_id).where(Application.id == application_id))
    )


def document_for(db: Session, source_type: str, source_id: str) -> Document | None:
    return db.scalar(
        select(Document).where(
            Document.source_type == source_type, Document.source_id == uuid.UUID(source_id)
        )
    )


def count_chunks(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Chunk))


def test_posting_description_is_indexed(client, headers_for, db, fake_embedder) -> None:
    created = create_application(client, headers_for(), description=DESCRIPTION)

    document = document_for(db, "job_posting", posting_id(db, created))
    assert document is not None
    assert document.user_id is None  # postings are shared
    assert document.title == "Acme · Backend Intern"
    assert document.index_status == "indexed"
    assert document.embedding_model == "fake-embedding"
    assert [chunk.section for chunk in document.chunks] == ["About the role", "Requirements"]
    # One batched call for all the chunks.
    assert len(fake_embedder.calls) == 1
    assert len(fake_embedder.calls[0]) == 2


def test_header_is_embedded_but_not_stored(client, headers_for, db, fake_embedder) -> None:
    created = create_application(client, headers_for(), description=DESCRIPTION)

    embedded = fake_embedder.calls[0][1]
    assert embedded.startswith("Acme · Backend Intern · Requirements\n\n")
    document = document_for(db, "job_posting", posting_id(db, created))
    assert document.chunks[1].content.startswith("- Python and PostgreSQL")


def test_posting_without_description_has_no_document(client, headers_for, db) -> None:
    create_application(client, headers_for())

    assert db.scalar(select(func.count()).select_from(Document)) == 0


def test_same_text_again_makes_no_embedding_call(client, headers_for, db, fake_embedder) -> None:
    created = create_application(client, headers_for(), description=DESCRIPTION)
    posting = db.get(JobPosting, uuid.UUID(posting_id(db, created)))

    result = indexing.index_posting(db, fake_embedder, posting)

    assert result == "unchanged"
    assert len(fake_embedder.calls) == 1  # still only the call from the save


def test_changed_text_replaces_the_chunks(client, headers_for, db, fake_embedder) -> None:
    created = create_application(client, headers_for(), description=DESCRIPTION)
    posting = db.get(JobPosting, uuid.UUID(posting_id(db, created)))

    posting.description = "Requirements\n- Go and Kubernetes"
    result = indexing.index_posting(db, fake_embedder, posting)

    assert result == "indexed"
    document = document_for(db, "job_posting", posting_id(db, created))
    assert [chunk.content for chunk in document.chunks] == ["- Go and Kubernetes"]
    assert count_chunks(db) == 1  # the old chunks are gone


def test_embedding_failure_keeps_the_save(client, headers_for, db, fake_embedder) -> None:
    fake_embedder.error = EmbeddingError("OpenAI is down")

    created = create_application(client, headers_for(), description=DESCRIPTION)

    document = document_for(db, "job_posting", posting_id(db, created))
    assert document.index_status == "failed"
    assert document.indexed_at is None
    assert count_chunks(db) == 0


def test_reindex_fixes_failed_and_skips_the_rest(client, headers_for, db, fake_embedder) -> None:
    create_application(client, headers_for(), description=DESCRIPTION, url="https://a.example")
    fake_embedder.error = EmbeddingError("OpenAI is down")
    created = create_application(
        client, headers_for(), company_name="Globex", description=DESCRIPTION
    )
    fake_embedder.error = None

    results = reindex_all(db, fake_embedder)

    assert results["indexed"] == 1  # the failed one
    assert results["unchanged"] == 1  # the one that worked the first time
    document = document_for(db, "job_posting", posting_id(db, created))
    assert document.index_status == "indexed"
    assert len(document.chunks) == 2


def test_reindex_backfills_sources_with_no_document(client, headers_for, db, fake_embedder) -> None:
    created = create_application(client, headers_for(), description=DESCRIPTION)
    db.execute(Document.__table__.delete())  # as if it was saved before indexing existed

    results = reindex_all(db, fake_embedder)

    assert results["indexed"] == 1
    assert document_for(db, "job_posting", posting_id(db, created)) is not None


def test_model_change_reindexes(client, headers_for, db, fake_embedder) -> None:
    create_application(client, headers_for(), description=DESCRIPTION)
    fake_embedder.model = "fake-embedding-v2"

    results = reindex_all(db, fake_embedder)

    assert results["indexed"] == 1


def test_notes_are_indexed_for_their_owner(client, headers_for, db) -> None:
    created = create_application(client, headers_for(), notes="Recruiter said they use Go.")

    document = document_for(db, "application_note", created["id"])
    assert document.user_id is not None
    assert document.title == "Notes · Acme · Backend Intern"
    assert [chunk.content for chunk in document.chunks] == ["Recruiter said they use Go."]


def test_editing_notes_reindexes_them(client, headers_for, db) -> None:
    headers = headers_for()
    created = create_application(client, headers, notes="First call went well.")

    client.patch(
        f"/applications/{created['id']}", json={"notes": "Onsite next week."}, headers=headers
    )

    document = document_for(db, "application_note", created["id"])
    assert [chunk.content for chunk in document.chunks] == ["Onsite next week."]


def test_other_edits_make_no_embedding_call(client, headers_for, fake_embedder) -> None:
    headers = headers_for()
    created = create_application(client, headers, notes="First call went well.")

    client.patch(
        f"/applications/{created['id']}",
        json={"applied_at": "2026-12-01T00:00:00Z"},
        headers=headers,
    )

    assert len(fake_embedder.calls) == 1  # only the note from the create


def test_clearing_notes_removes_their_document(client, headers_for, db) -> None:
    headers = headers_for()
    created = create_application(client, headers, notes="First call went well.")

    client.patch(f"/applications/{created['id']}", json={"notes": None}, headers=headers)

    assert document_for(db, "application_note", created["id"]) is None
    assert count_chunks(db) == 0


def test_deleting_an_application_removes_its_notes(client, headers_for, db) -> None:
    headers = headers_for()
    created = create_application(
        client, headers, notes="First call went well.", description=DESCRIPTION
    )
    shared_posting_id = posting_id(db, created)

    response = client.delete(f"/applications/{created['id']}", headers=headers)

    assert response.status_code == 204
    assert document_for(db, "application_note", created["id"]) is None
    # The posting is shared with other users, so its document stays.
    assert document_for(db, "job_posting", shared_posting_id) is not None
