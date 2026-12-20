# Private, encrypted bucket for resume PDFs. Browsers upload with presigned URLs.

resource "aws_s3_bucket" "resumes" {
  bucket = "hearback-resumes-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket_public_access_block" "resumes" {
  bucket                  = aws_s3_bucket.resumes.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "resumes" {
  bucket = aws_s3_bucket.resumes.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256" # SSE-S3: free; switch to KMS later if needed
    }
  }
}

resource "aws_s3_bucket_versioning" "resumes" {
  bucket = aws_s3_bucket.resumes.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "resumes" {
  bucket = aws_s3_bucket.resumes.id

  rule {
    id     = "clean-up"
    status = "Enabled"
    filter {}

    # Overwritten or deleted files are kept 30 days, then removed for good.
    noncurrent_version_expiration {
      noncurrent_days = 30
    }
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }

  depends_on = [aws_s3_bucket_versioning.resumes]
}

resource "aws_s3_bucket_cors_configuration" "resumes" {
  bucket = aws_s3_bucket.resumes.id

  cors_rule {
    allowed_methods = ["PUT"]
    allowed_origins = var.web_origins
    allowed_headers = ["Content-Type"]
    max_age_seconds = 3000
  }
}

# Refuse any request that isn't over HTTPS.
data "aws_iam_policy_document" "resumes_tls_only" {
  statement {
    sid     = "DenyInsecureTransport"
    effect  = "Deny"
    actions = ["s3:*"]
    resources = [
      aws_s3_bucket.resumes.arn,
      "${aws_s3_bucket.resumes.arn}/*",
    ]
    principals {
      type        = "*"
      identifiers = ["*"]
    }
    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket_policy" "resumes" {
  bucket = aws_s3_bucket.resumes.id
  policy = data.aws_iam_policy_document.resumes_tls_only.json

  # The public access block must exist first, or AWS may reject the policy.
  depends_on = [aws_s3_bucket_public_access_block.resumes]
}

# What the API is allowed to do: read and write files under resumes/, nothing else.
# Attached to the API's Lambda role in api.tf; locally the API uses your own login.
data "aws_iam_policy_document" "api_resumes" {
  statement {
    sid       = "ResumeObjects"
    actions   = ["s3:PutObject", "s3:GetObject", "s3:DeleteObject"]
    resources = ["${aws_s3_bucket.resumes.arn}/resumes/*"]
  }

  # Without ListBucket, S3 answers "403 Access Denied" (not "404 Not Found")
  # for a file that doesn't exist, and object_size() relies on the 404.
  statement {
    sid       = "ListBucketForNotFound"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.resumes.arn]
  }
}

resource "aws_iam_policy" "api_resumes" {
  name        = "hearback-api-resumes"
  description = "Hearback API: read/write resume files only"
  policy      = data.aws_iam_policy_document.api_resumes.json
}
