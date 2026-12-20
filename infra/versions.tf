terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.28" # recent 6.x adds the Function URL invoke permission itself (api.tf)
    }
  }

  # State lives in the bucket made by bootstrap/. `bucket` is passed at init time
  # (see README) because it contains your account ID.
  backend "s3" {
    key          = "hearback/terraform.tfstate"
    region       = "us-east-2"
    encrypt      = true
    use_lockfile = true # S3-native locking: two applies can't run at once
  }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project   = "hearback"
      ManagedBy = "terraform"
    }
  }
}

data "aws_caller_identity" "current" {}
