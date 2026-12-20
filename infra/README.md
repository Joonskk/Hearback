# Infrastructure (Terraform)

AWS resources for Hearback, defined as code. Region: `us-east-2`.

| Folder | What it manages | State stored in |
|---|---|---|
| `bootstrap/` | The S3 bucket that holds Terraform state (run once) | Local file (git-ignored) |
| `.` (this folder) | Resume bucket, budget alert, API on Lambda (ECR, role, function, URL), GitHub deploy role (OIDC) | S3, `hearback-tfstate-<account id>` |

## Prerequisites

- AWS CLI 2.32+ and Terraform 1.10+ (`brew install awscli hashicorp/tap/terraform`)
- Signed in: `aws login --profile <profile>`

```bash
export AWS_PROFILE=<profile>
eval "$(aws configure export-credentials --format env)"
```

## First-time setup

```bash
cd infra/bootstrap
terraform init && terraform apply          # prints state_bucket

cd ..
cp terraform.tfvars.example terraform.tfvars   # set budget_email
terraform init -backend-config="bucket=<state_bucket from above>"
terraform apply
```

The state bucket name contains the AWS account ID, so it's passed at `init` time
instead of being written in `versions.tf`. Anyone using their own AWS account
gets their own bucket name.

## Day to day

```bash
terraform fmt -recursive
terraform plan     # review before every apply
terraform apply
```

CI runs `terraform fmt -check` and `terraform validate` (no AWS access).
