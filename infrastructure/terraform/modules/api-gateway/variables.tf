variable "project" {
  description = "Project name prefix for resource naming"
  type        = string
  default     = "veridian"
}

variable "environment" {
  description = "Environment name (dev, staging, production)"
  type        = string
}

variable "api_lambda_invoke_arn" {
  description = "Invoke ARN of the API Lambda function"
  type        = string
}

variable "api_lambda_function_name" {
  description = "Name of the API Lambda function (for permission)"
  type        = string
}

variable "cors_allowed_origins" {
  description = "CORS allowed origins"
  type        = list(string)
  default     = ["*"]
}

variable "tags" {
  description = "Additional tags for all resources"
  type        = map(string)
  default     = {}
}
