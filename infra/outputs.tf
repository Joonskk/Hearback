output "resume_bucket" {
  description = "Put this in the API's S3_BUCKET setting (M4-3)"
  value       = aws_s3_bucket.resumes.bucket
}

output "api_resumes_policy_arn" {
  value = aws_iam_policy.api_resumes.arn
}
