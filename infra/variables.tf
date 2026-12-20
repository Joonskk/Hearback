variable "region" {
  description = "AWS region for everything"
  type        = string
  default     = "us-east-2"
}

variable "budget_email" {
  description = "Where AWS Budgets sends cost alerts"
  type        = string
}

variable "monthly_budget_usd" {
  description = "Alert when actual spend passes this many dollars in a month"
  type        = number
  default     = 10
}

variable "web_origins" {
  description = "Sites allowed to upload straight to the resume bucket from the browser"
  type        = list(string)
  default = [
    "http://localhost:3000",
    "https://hearback-alpha.vercel.app",
  ]
}
