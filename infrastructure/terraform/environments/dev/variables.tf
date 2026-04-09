variable "environment" {
  description = "Environment name"
  type        = string
  default     = "dev"
}

variable "project" {
  description = "Project name"
  type        = string
  default     = "veridian"
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "ap-northeast-1"
}

variable "aurora_min_acu" {
  description = "Minimum ACU for Aurora Serverless v2"
  type        = number
  default     = 0.5
}

variable "aurora_max_acu" {
  description = "Maximum ACU for Aurora Serverless v2"
  type        = number
  default     = 8
}

variable "image_tag" {
  description = "Container image tag for Lambda and ECS"
  type        = string
  default     = "latest"
}
