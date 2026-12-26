"""Deleting a resume removes it from Postgres, the search index and S3, or not at all."""

import uuid

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError
from sqlalchemy import func, select

from app.config import settings
from app.models import Chunk, Document, Resume
from tests.test_resume_parsing import RESUME_TEXT, make_pdf, upload


def stored_files(s3_client) -> list[str]:
    response = s3_client.list_objects_v2(Bucket=settings.s3_bucket)
    return [item["Key"] for item in response.get("Contents", [])]


def count(db, model) -> int:
    return db.scalar(select(func.count()).select_from(model))


def test_delete_removes_the_row_the_chunks_and_the_file(client, headers_for, s3_client, db) -> None:
    headers = headers_for()
    resume = upload(client, headers, s3_client, make_pdf(RESUME_TEXT))
    assert count(db, Chunk) > 0
    assert len(stored_files(s3_client)) == 1

    response = client.delete(f"/resumes/{resume['id']}", headers=headers)

    assert response.status_code == 204
    assert client.get(f"/resumes/{resume['id']}", headers=headers).status_code == 404
    assert client.get("/resumes", headers=headers).json() == []
    assert count(db, Document) == 0
    assert count(db, Chunk) == 0
    assert stored_files(s3_client) == []


def test_search_no_longer_finds_a_deleted_resume(client, headers_for, s3_client) -> None:
    headers = headers_for()
    resume = upload(client, headers, s3_client, make_pdf(RESUME_TEXT))
    before = client.get("/search", params={"q": "Python"}, headers=headers).json()
    assert [hit["source_id"] for hit in before["results"]].count(resume["id"]) > 0

    client.delete(f"/resumes/{resume['id']}", headers=headers)

    after = client.get("/search", params={"q": "Python"}, headers=headers).json()
    assert after["results"] == []


def test_deleting_one_resume_keeps_the_others(client, headers_for, s3_client, db) -> None:
    first = upload(client, headers_for("sub-a"), s3_client, make_pdf(RESUME_TEXT))
    second = upload(client, headers_for("sub-b"), s3_client, make_pdf(RESUME_TEXT))

    client.delete(f"/resumes/{first['id']}", headers=headers_for("sub-a"))

    assert db.scalars(select(Resume.id)).all() == [uuid.UUID(second["id"])]
    assert db.scalars(select(Document.source_id)).all() == [uuid.UUID(second["id"])]
    assert len(stored_files(s3_client)) == 1


def test_other_users_resume_is_404_and_stays(client, headers_for, s3_client) -> None:
    owner = headers_for("sub-a")
    resume = upload(client, owner, s3_client, make_pdf(RESUME_TEXT))

    response = client.delete(f"/resumes/{resume['id']}", headers=headers_for("sub-b"))

    assert response.status_code == 404
    assert client.get(f"/resumes/{resume['id']}", headers=owner).status_code == 200
    assert len(stored_files(s3_client)) == 1


@pytest.mark.parametrize(
    "error",
    [
        ClientError({"Error": {"Code": "AccessDenied"}}, "DeleteObject"),
        EndpointConnectionError(endpoint_url="https://s3.example.com"),
    ],
)
def test_if_s3_fails_nothing_is_deleted(
    client, headers_for, s3_client, db, monkeypatch, error
) -> None:
    headers = headers_for()
    resume = upload(client, headers, s3_client, make_pdf(RESUME_TEXT))
    chunks_before = count(db, Chunk)

    def fail(**kwargs):
        raise error

    with monkeypatch.context() as patch:
        patch.setattr(s3_client, "delete_object", fail)
        response = client.delete(f"/resumes/{resume['id']}", headers=headers)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "storage_unavailable"
    assert client.get(f"/resumes/{resume['id']}", headers=headers).status_code == 200
    assert count(db, Chunk) == chunks_before
    assert len(stored_files(s3_client)) == 1

    # S3 is back, so trying again works.
    assert client.delete(f"/resumes/{resume['id']}", headers=headers).status_code == 204


def test_delete_works_when_the_file_is_already_gone(client, headers_for, s3_client) -> None:
    headers = headers_for()
    resume = upload(client, headers, s3_client, make_pdf(RESUME_TEXT))
    s3_client.delete_object(Bucket=settings.s3_bucket, Key=stored_files(s3_client)[0])

    assert client.delete(f"/resumes/{resume['id']}", headers=headers).status_code == 204


def test_name_can_be_used_again_after_a_delete(client, headers_for, s3_client) -> None:
    headers = headers_for()
    first = upload(client, headers, s3_client, make_pdf(RESUME_TEXT))
    client.delete(f"/resumes/{first['id']}", headers=headers)

    second = upload(client, headers, s3_client, make_pdf(RESUME_TEXT))

    assert second["name"] == first["name"]
    assert second["id"] != first["id"]
