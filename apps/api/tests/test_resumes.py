"""Resume uploads. S3 is faked with moto: nothing here touches real AWS."""

from collections.abc import Iterator

import boto3
import pytest
import requests
from moto import mock_aws

from app.config import settings
from app.main import app
from app.storage import get_s3

PDF = {"filename": "resume.pdf", "content_type": "application/pdf", "size_bytes": 1234}


@pytest.fixture
def s3_client(monkeypatch) -> Iterator:
    """A fake S3 with an empty resume bucket, swapped in for the real client."""
    # Fake credentials so boto3 never looks for (or uses) your real AWS login.
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    # Leftovers from `aws login` / `export-credentials` in your terminal would
    # override the fakes (and expire after 12 h), so remove them for the test.
    monkeypatch.delenv("AWS_CREDENTIAL_EXPIRATION", raising=False)
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    with mock_aws():
        client = boto3.client("s3", region_name=settings.aws_region)
        client.create_bucket(
            Bucket=settings.s3_bucket,
            CreateBucketConfiguration={"LocationConstraint": settings.aws_region},
        )
        app.dependency_overrides[get_s3] = lambda: client
        yield client
        app.dependency_overrides.pop(get_s3, None)


def start_upload(client, headers, body=PDF) -> dict:
    response = client.post("/resumes/upload-url", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def key_for(client, headers, resume_id: str) -> str:
    """Where the API puts a resume: resumes/{user_id}/{resume_id}.pdf."""
    me = client.get("/me", headers=headers).json()
    return f"resumes/{me['id']}/{resume_id}.pdf"


def test_upload_url_is_a_signed_s3_put(client, headers_for, s3_client) -> None:
    body = start_upload(client, headers_for())

    assert body["expires_in"] == 300
    assert settings.s3_bucket in body["upload_url"]
    assert f"{body['resume_id']}.pdf" in body["upload_url"]
    assert "X-Amz-Signature=" in body["upload_url"]
    # Content type and size are part of the signature, so the browser can't change them.
    assert "content-length%3Bcontent-type" in body["upload_url"]


def test_full_upload_flow(client, headers_for, s3_client) -> None:
    headers = headers_for()
    body = start_upload(client, headers)
    # The browser would PUT to upload_url; here we put the object directly.
    s3_client.put_object(
        Bucket=settings.s3_bucket,
        Key=key_for(client, headers, body["resume_id"]),
        Body=b"%PDF" + b"x" * 1230,
    )

    response = client.post(f"/resumes/{body['resume_id']}/complete", headers=headers)

    assert response.status_code == 200
    resume = response.json()
    assert resume["version"] == 1
    assert resume["parse_status"] == "pending"
    assert resume["uploaded_at"] is not None
    assert resume["size_bytes"] == 1234


def test_second_upload_is_version_2_and_listed_first(client, headers_for, s3_client) -> None:
    headers = headers_for()
    for _ in range(2):
        body = start_upload(client, headers)
        s3_client.put_object(
            Bucket=settings.s3_bucket,
            Key=key_for(client, headers, body["resume_id"]),
            Body=b"%PDF",
        )
        client.post(f"/resumes/{body['resume_id']}/complete", headers=headers)

    resumes = client.get("/resumes", headers=headers).json()

    assert [r["version"] for r in resumes] == [2, 1]


def test_list_hides_uploads_that_never_finished(client, headers_for, s3_client) -> None:
    headers = headers_for()
    start_upload(client, headers)

    assert client.get("/resumes", headers=headers).json() == []


def test_presigned_url_accepts_the_file(client, headers_for, s3_client) -> None:
    """Upload the way the browser does: a plain HTTP PUT to the URL, no AWS credentials."""
    headers = headers_for()
    body = start_upload(client, headers)
    pdf = b"%PDF" + b"x" * 1230  # exactly the 1234 bytes we asked for

    response = requests.put(
        body["upload_url"], data=pdf, headers={"Content-Type": "application/pdf"}
    )

    assert response.status_code == 200
    stored = s3_client.get_object(
        Bucket=settings.s3_bucket, Key=key_for(client, headers, body["resume_id"])
    )
    assert stored["Body"].read() == pdf


def test_file_over_5mb_is_rejected_on_complete(client, headers_for, s3_client) -> None:
    headers = headers_for()
    body = start_upload(client, headers)
    s3_client.put_object(
        Bucket=settings.s3_bucket,
        Key=key_for(client, headers, body["resume_id"]),
        Body=b"x" * (5 * 1024 * 1024 + 1),
    )

    response = client.post(f"/resumes/{body['resume_id']}/complete", headers=headers)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "file_too_large"


def test_complete_before_file_arrives_is_409(client, headers_for, s3_client) -> None:
    headers = headers_for()
    body = start_upload(client, headers)

    response = client.post(f"/resumes/{body['resume_id']}/complete", headers=headers)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "upload_missing"


@pytest.mark.parametrize(
    "change",
    [
        {"content_type": "image/png"},
        {"size_bytes": 5 * 1024 * 1024 + 1},
        {"size_bytes": 0},
        {"filename": ""},
    ],
)
def test_bad_upload_requests_are_422(client, headers_for, s3_client, change) -> None:
    response = client.post("/resumes/upload-url", json=PDF | change, headers=headers_for())

    assert response.status_code == 422


def test_other_users_resume_is_404(client, headers_for, s3_client) -> None:
    body = start_upload(client, headers_for("sub-a"))
    other = headers_for("sub-b")

    assert client.get(f"/resumes/{body['resume_id']}", headers=other).status_code == 404
    response = client.post(f"/resumes/{body['resume_id']}/complete", headers=other)
    assert response.status_code == 404


def test_resumes_need_sign_in(client, s3_client) -> None:
    assert client.get("/resumes").status_code == 401
