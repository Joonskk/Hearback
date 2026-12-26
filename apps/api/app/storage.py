"""Talking to S3. Everything AWS-specific lives here so the rest of the app stays plain Python."""

from typing import Annotated

import boto3
from botocore.client import BaseClient
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import Depends

from app.config import settings

UPLOAD_URL_EXPIRES_SECONDS = 300  # 5 minutes


class StorageError(Exception):
    """S3 couldn't be reached, or refused the request."""


# Created once when the app starts and reused for every request.
# boto3 finds credentials on its own: your `aws login` session locally,
# the server's IAM role once deployed. No keys in code or .env.
s3_client = boto3.client(
    "s3",
    region_name=settings.aws_region,
    # Sign with the bucket's region so the browser talks to us-east-2 directly.
    config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
)


def get_s3() -> BaseClient:
    return s3_client


S3Dep = Annotated[BaseClient, Depends(get_s3)]


def presigned_put_url(s3_client: BaseClient, key: str, content_type: str, size_bytes: int) -> str:
    """A URL that lets whoever holds it PUT exactly this file, once, for 5 minutes."""
    return s3_client.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.s3_bucket,
            "Key": key,
            # Both are signed: the browser must send these exact values or S3 refuses.
            "ContentType": content_type,
            "ContentLength": size_bytes,
        },
        ExpiresIn=UPLOAD_URL_EXPIRES_SECONDS,
    )


def object_size(s3_client: BaseClient, key: str) -> int | None:
    """Size of the object in bytes, or None if it isn't there."""
    try:
        head = s3_client.head_object(Bucket=settings.s3_bucket, Key=key)
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "404":
            return None
        raise
    return head["ContentLength"]


def download(s3_client: BaseClient, key: str) -> bytes:
    """The whole file. Fine for resumes, which are at most 5 MB."""
    response = s3_client.get_object(Bucket=settings.s3_bucket, Key=key)
    return response["Body"].read()


def delete(s3_client: BaseClient, key: str) -> None:
    """Delete the object. Deleting one that isn't there also succeeds, so retrying is safe."""
    try:
        s3_client.delete_object(Bucket=settings.s3_bucket, Key=key)
    except (BotoCoreError, ClientError) as exc:
        raise StorageError(f"Could not delete {key}") from exc
