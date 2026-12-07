"""Resume uploads. S3 is faked with moto: nothing here touches real AWS."""

import pytest
import requests

from app.config import settings

PDF = {
    "name": "SWE resume",
    "filename": "resume.pdf",
    "content_type": "application/pdf",
    "size_bytes": 1234,
}


def start_upload(client, headers, body=PDF) -> dict:
    response = client.post("/resumes/upload-url", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def key_for(client, headers, resume_id: str) -> str:
    """Where the API puts a resume: resumes/{user_id}/{resume_id}.pdf."""
    me = client.get("/me", headers=headers).json()
    return f"resumes/{me['id']}/{resume_id}.pdf"


def finish_upload(client, headers, s3_client, name: str = "SWE resume") -> dict:
    """Start an upload, put the file in (fake) S3, complete it. Returns the resume."""
    body = start_upload(client, headers, PDF | {"name": name})
    s3_client.put_object(
        Bucket=settings.s3_bucket, Key=key_for(client, headers, body["resume_id"]), Body=b"%PDF"
    )
    response = client.post(f"/resumes/{body['resume_id']}/complete", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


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
    assert resume["name"] == "SWE resume"
    assert resume["uploaded_at"] is not None
    assert resume["size_bytes"] == 1234


def test_newest_resume_is_listed_first(client, headers_for, s3_client) -> None:
    headers = headers_for()
    finish_upload(client, headers, s3_client, name="SWE resume")
    finish_upload(client, headers, s3_client, name="Data resume")

    resumes = client.get("/resumes", headers=headers).json()

    assert [r["name"] for r in resumes] == ["Data resume", "SWE resume"]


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
        {"name": ""},
        {"name": "   "},  # only spaces: empty once they're stripped
        {"name": "x" * 101},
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


# --- Resume names ---------------------------------------------------------------


@pytest.mark.parametrize("name", ["SWE resume", "swe RESUME", "  SWE resume  "])
def test_name_already_used_is_409_before_upload(client, headers_for, s3_client, name) -> None:
    headers = headers_for()
    finish_upload(client, headers, s3_client, name="SWE resume")

    response = client.post("/resumes/upload-url", json=PDF | {"name": name}, headers=headers)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "resume_name_taken"


def test_name_is_stored_without_surrounding_spaces(client, headers_for, s3_client) -> None:
    resume = finish_upload(client, headers_for(), s3_client, name="  Data resume ")

    assert resume["name"] == "Data resume"


def test_abandoned_upload_does_not_block_its_name(client, headers_for, s3_client) -> None:
    headers = headers_for()
    start_upload(client, headers)  # never completed

    finish_upload(client, headers, s3_client, name="SWE resume")


def test_two_uploads_with_one_name_only_the_first_finishes(client, headers_for, s3_client) -> None:
    """Two tabs start "SWE resume" at once: both get a URL, only the first can complete."""
    headers = headers_for()
    first = start_upload(client, headers)
    second = start_upload(client, headers)
    for body in (first, second):
        s3_client.put_object(
            Bucket=settings.s3_bucket, Key=key_for(client, headers, body["resume_id"]), Body=b"%PDF"
        )

    assert (
        client.post(f"/resumes/{first['resume_id']}/complete", headers=headers).status_code == 200
    )
    response = client.post(f"/resumes/{second['resume_id']}/complete", headers=headers)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "resume_name_taken"


def test_other_users_can_use_the_same_name(client, headers_for, s3_client) -> None:
    finish_upload(client, headers_for("sub-a"), s3_client, name="SWE resume")

    finish_upload(client, headers_for("sub-b"), s3_client, name="SWE resume")


def test_rename(client, headers_for, s3_client) -> None:
    headers = headers_for()
    resume = finish_upload(client, headers, s3_client, name="SWE resume")

    response = client.patch(
        f"/resumes/{resume['id']}", json={"name": "Backend resume"}, headers=headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Backend resume"
    assert client.get("/resumes", headers=headers).json()[0]["name"] == "Backend resume"


def test_rename_to_a_name_in_use_is_409(client, headers_for, s3_client) -> None:
    headers = headers_for()
    finish_upload(client, headers, s3_client, name="SWE resume")
    data = finish_upload(client, headers, s3_client, name="Data resume")

    response = client.patch(f"/resumes/{data['id']}", json={"name": "swe resume"}, headers=headers)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "resume_name_taken"


def test_rename_can_change_only_the_case(client, headers_for, s3_client) -> None:
    headers = headers_for()
    resume = finish_upload(client, headers, s3_client, name="swe resume")

    response = client.patch(
        f"/resumes/{resume['id']}", json={"name": "SWE Resume"}, headers=headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "SWE Resume"


def test_rename_other_users_resume_is_404(client, headers_for, s3_client) -> None:
    resume = finish_upload(client, headers_for("sub-a"), s3_client)

    response = client.patch(
        f"/resumes/{resume['id']}", json={"name": "Mine now"}, headers=headers_for("sub-b")
    )

    assert response.status_code == 404
