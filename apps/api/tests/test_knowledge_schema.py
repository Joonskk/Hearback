import uuid

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from app.models import EMBEDDING_DIMENSIONS, Chunk, Document


def make_document(db: Session, source_type: str = "job_posting") -> Document:
    document = Document(
        source_type=source_type,
        source_id=uuid.uuid4(),
        title="Stripe · Software Engineer Intern",
        content_hash="0" * 64,
        embedding_model="text-embedding-3-small",
        index_status="indexed",
    )
    db.add(document)
    db.flush()
    return document


def make_chunk(db: Session, document: Document, content: str, index: int = 0) -> Chunk:
    chunk = Chunk(
        document_id=document.id,
        chunk_index=index,
        content=content,
        embedding=[0.1] * EMBEDDING_DIMENSIONS,
    )
    db.add(chunk)
    db.flush()
    return chunk


def test_keyword_index_is_filled_in_automatically(db: Session) -> None:
    chunk = make_chunk(db, make_document(db), "Experience with Kafka streams")
    db.refresh(chunk)

    # Words are stored in a normalized form: lowercase, "streams" becomes "stream".
    assert chunk.search_vector == "'experi':1 'kafka':3 'stream':4"


def test_keyword_search_matches_other_forms_of_a_word(db: Session) -> None:
    make_chunk(db, make_document(db), "Experience with Kafka streams")

    query = func.websearch_to_tsquery("english", "streaming kafka")
    found = db.scalars(select(Chunk.content).where(Chunk.search_vector.op("@@")(query))).all()

    assert found == ["Experience with Kafka streams"]


def test_embedding_must_have_the_right_size(db: Session) -> None:
    chunk = Chunk(
        document_id=make_document(db).id, chunk_index=0, content="x", embedding=[0.1, 0.2]
    )
    db.add(chunk)

    with pytest.raises(DataError, match="expected 1536 dimensions"):
        db.flush()


def test_unknown_source_type_is_rejected(db: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_documents_source_type_valid"):
        make_document(db, source_type="email")


def test_one_document_per_source(db: Session) -> None:
    first = make_document(db)
    db.add(
        Document(
            source_type=first.source_type,
            source_id=first.source_id,
            title="Duplicate",
            content_hash="1" * 64,
            embedding_model="text-embedding-3-small",
            index_status="indexed",
        )
    )

    with pytest.raises(IntegrityError, match="uq_documents_source_type_source_id"):
        db.flush()


def test_deleting_a_document_deletes_its_chunks(db: Session) -> None:
    document = make_document(db)
    make_chunk(db, document, "first", index=0)
    make_chunk(db, document, "second", index=1)

    db.execute(text("DELETE FROM documents WHERE id = :id"), {"id": document.id})

    assert db.scalar(select(func.count()).select_from(Chunk)) == 0
