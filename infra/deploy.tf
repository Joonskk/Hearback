# Lets GitHub Actions deploy the API with short-lived credentials (OIDC),
# so no AWS access keys are ever stored in GitHub.

locals {
  # GitHub's OIDC subject for this repo: owner and repo names, each with its
  # numeric ID (the format GitHub uses for repos created after July 2026).
  github_repo_subject = "repo:Joonskk@6724466/Hearback@1459495272"

  # Neon's direct (non-pooled) URL, used only for migrations. Set by hand with
  # `aws ssm put-parameter`. Built as an ARN instead of a data block so
  # Terraform never reads the value into its state.
  migration_url_parameter_arn = "arn:aws:ssm:${var.region}:${data.aws_caller_identity.current.account_id}:parameter/hearback/prod/migration_database_url"
}

# ---------- Trust GitHub as a sign-in provider ----------

resource "aws_iam_openid_connect_provider" "github" {
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

# Trust policy: only workflow runs on the main branch of this repo may wear the role.
data "aws_iam_policy_document" "github_assume" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.github.arn]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["${local.github_repo_subject}:ref:refs/heads/main"]
    }
  }
}

resource "aws_iam_role" "github_deploy" {
  name               = "hearback-github-deploy"
  assume_role_policy = data.aws_iam_policy_document.github_assume.json
}

# ---------- What a deploy may do, and nothing more ----------

data "aws_iam_policy_document" "github_deploy" {
  # docker login to ECR. This action can't be limited to one repository.
  statement {
    sid       = "EcrLogin"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }

  # Push images to the API repository only.
  statement {
    sid = "EcrPushApiImages"
    actions = [
      "ecr:BatchCheckLayerAvailability",
      "ecr:BatchGetImage",
      "ecr:CompleteLayerUpload",
      "ecr:GetDownloadUrlForLayer",
      "ecr:InitiateLayerUpload",
      "ecr:PutImage",
      "ecr:UploadLayerPart",
      # Lambda checks that it may pull from the repository when the image changes.
      "ecr:GetRepositoryPolicy",
      "ecr:SetRepositoryPolicy",
    ]
    resources = [aws_ecr_repository.api.arn]
  }

  # Point the function at a new image, wait for it, and look up its URL.
  statement {
    sid = "ReleaseApi"
    actions = [
      "lambda:GetFunction",
      "lambda:GetFunctionConfiguration",
      "lambda:GetFunctionUrlConfig",
      "lambda:UpdateFunctionCode",
    ]
    resources = [aws_lambda_function.api.arn]
  }

  # Read the migration database URL (decrypted with the free AWS-managed key).
  statement {
    sid       = "ReadMigrationDatabaseUrl"
    actions   = ["ssm:GetParameter"]
    resources = [local.migration_url_parameter_arn]
  }
}

resource "aws_iam_role_policy" "github_deploy" {
  name   = "deploy-api"
  role   = aws_iam_role.github_deploy.id
  policy = data.aws_iam_policy_document.github_deploy.json
}
