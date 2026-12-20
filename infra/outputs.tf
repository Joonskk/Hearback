output "resume_bucket" {
  description = "Put this in the API's S3_BUCKET setting"
  value       = aws_s3_bucket.resumes.bucket
}

output "api_resumes_policy_arn" {
  value = aws_iam_policy.api_resumes.arn
}

output "api_url" {
  description = "Public HTTPS address of the API (the web app's API base URL)"
  value       = aws_lambda_function_url.api.function_url
}

output "api_function_name" {
  value = aws_lambda_function.api.function_name
}

output "ecr_repository_url" {
  description = "docker push target for API images"
  value       = aws_ecr_repository.api.repository_url
}

output "github_deploy_role_arn" {
  description = "Put this in the GitHub repository variable AWS_DEPLOY_ROLE_ARN"
  value       = aws_iam_role.github_deploy.arn
}
