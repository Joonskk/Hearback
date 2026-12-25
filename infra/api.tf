# The Hearback API (FastAPI) running on AWS Lambda from a Docker image.

locals {
  api_name = "hearback-api"
}

# ---------- Where the API's Docker images live ----------

resource "aws_ecr_repository" "api" {
  name                 = local.api_name
  image_tag_mutability = "MUTABLE"

  # Free basic scan for known vulnerabilities in each pushed image.
  image_scanning_configuration {
    scan_on_push = true
  }
}

# Old images cost storage money; keep only the 10 newest.
resource "aws_ecr_lifecycle_policy" "api" {
  repository = aws_ecr_repository.api.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the 10 newest images"
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 10
      }
      action = {
        type = "expire"
      }
    }]
  })
}

# ---------- Secrets ----------
# Created by hand with `aws ssm put-parameter`, never in git.
# Terraform only reads them and hands them to the function.

data "aws_ssm_parameter" "database_url" {
  name = "/hearback/prod/database_url"
}

data "aws_ssm_parameter" "jwt_secret" {
  name = "/hearback/prod/jwt_secret"
}

data "aws_ssm_parameter" "anthropic_api_key" {
  name = "/hearback/prod/anthropic_api_key"
}

data "aws_ssm_parameter" "openai_api_key" {
  name = "/hearback/prod/openai_api_key"
}

data "aws_ssm_parameter" "cohere_api_key" {
  name = "/hearback/prod/cohere_api_key"
}

# ---------- The identity the function runs as ----------

# Trust policy: only the Lambda service may "wear" this role.
data "aws_iam_policy_document" "lambda_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "api" {
  name               = local.api_name
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

# AWS's ready-made policy: write logs to CloudWatch.
resource "aws_iam_role_policy_attachment" "api_logs" {
  role       = aws_iam_role.api.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# Read/write resume files only (policy defined in resumes.tf).
resource "aws_iam_role_policy_attachment" "api_resumes" {
  role       = aws_iam_role.api.name
  policy_arn = aws_iam_policy.api_resumes.arn
}

# ---------- Logs ----------
# Lambda would create this group itself, but then logs would be kept forever.

resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${local.api_name}"
  retention_in_days = 14
}

# ---------- The function ----------

resource "aws_lambda_function" "api" {
  function_name = local.api_name
  role          = aws_iam_role.api.arn
  package_type  = "Image"
  image_uri     = "${aws_ecr_repository.api.repository_url}:initial"
  architectures = ["arm64"] # Graviton: ~20% cheaper, same chip family as an M-series Mac
  memory_size   = 1024      # MB; Lambda also gives more CPU with more memory
  timeout       = 180       # seconds; a resume parse can take up to ~2 minutes

  environment {
    variables = {
      ENVIRONMENT       = "production"
      DATABASE_URL      = data.aws_ssm_parameter.database_url.value
      JWT_SECRET        = data.aws_ssm_parameter.jwt_secret.value
      ANTHROPIC_API_KEY = data.aws_ssm_parameter.anthropic_api_key.value
      OPENAI_API_KEY    = data.aws_ssm_parameter.openai_api_key.value
      COHERE_API_KEY    = data.aws_ssm_parameter.cohere_api_key.value
      S3_BUCKET         = aws_s3_bucket.resumes.bucket
      # AWS_REGION is set by Lambda itself (and is reserved).
    }
  }

  # The deploy pipeline picks the image. Terraform must not
  # roll it back to :initial on the next apply.
  lifecycle {
    ignore_changes = [image_uri]
  }

  depends_on = [
    aws_iam_role_policy_attachment.api_logs,
    aws_cloudwatch_log_group.api,
  ]
}

# ---------- The public HTTPS address ----------
# Open to anyone on the internet; every route except /health requires the
# 5-minute JWT that only the Next.js server can mint.

resource "aws_lambda_function_url" "api" {
  function_name      = aws_lambda_function.api.function_name
  authorization_type = "NONE"
}

# Function URLs with auth NONE need two permissions (AWS rule since Oct 2025):
# InvokeFunctionUrl (this block) and InvokeFunction when called through the URL.
# The AWS provider adds the second one by itself when it creates the URL above.
resource "aws_lambda_permission" "api_url" {
  statement_id           = "FunctionURLAllowPublicAccess"
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = aws_lambda_function.api.function_name
  principal              = "*"
  function_url_auth_type = "NONE"
}
