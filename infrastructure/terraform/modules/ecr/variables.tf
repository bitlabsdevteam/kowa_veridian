variable "project" {
  description = "Project name prefix for resource naming"
  type        = string
  default     = "veridian"
}

variable "environment" {
  description = "Environment name (dev, staging, production)"
  type        = string
}

variable "image_retention_count" {
  description = "Number of images to keep per lifecycle policy"
  type        = number
  default     = 10
}

variable "tags" {
  description = "Additional tags for all resources"
  type        = map(string)
  default     = {}
}
