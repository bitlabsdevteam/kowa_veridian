variable "project" {
  description = "Project name prefix for resource naming"
  type        = string
  default     = "veridian"
}

variable "environment" {
  description = "Environment name (dev, staging, production)"
  type        = string
}

variable "allowed_origins" {
  description = "CORS allowed origins for presigned URL uploads"
  type        = list(string)
  default     = ["*"]
}

variable "tags" {
  description = "Additional tags for all resources"
  type        = map(string)
  default     = {}
}
