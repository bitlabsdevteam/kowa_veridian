variable "project" {
  description = "Project name prefix for resource naming"
  type        = string
  default     = "veridian"
}

variable "environment" {
  description = "Environment name (dev, staging, production)"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID for ECS security group"
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for ECS tasks"
  type        = list(string)
}

variable "vpc_cidr" {
  description = "VPC CIDR block for security group rules"
  type        = string
}

variable "ecr_repository_url" {
  description = "ECR repository URL for container images"
  type        = string
}

variable "image_tag" {
  description = "Container image tag to deploy"
  type        = string
  default     = "latest"
}

variable "raw_bucket_arn" {
  description = "ARN of the raw documents S3 bucket"
  type        = string
}

variable "processed_bucket_arn" {
  description = "ARN of the processed data S3 bucket"
  type        = string
}

variable "processing_queue_arn" {
  description = "ARN of the processing SQS queue"
  type        = string
}

variable "processing_queue_url" {
  description = "URL of the processing SQS queue"
  type        = string
}

variable "processing_queue_name" {
  description = "Name of the processing SQS queue (for auto-scaling metric)"
  type        = string
}

variable "aurora_secret_arn" {
  description = "ARN of the Secrets Manager secret for Aurora credentials"
  type        = string
}

variable "database_url" {
  description = "Database connection URL"
  type        = string
  sensitive   = true
}

variable "ecr_repository_arn" {
  description = "ARN of the ECR repository"
  type        = string
}

variable "task_cpu" {
  description = "CPU units for the task (1024 = 1 vCPU)"
  type        = number
  default     = 1024
}

variable "task_memory" {
  description = "Memory in MiB for the task"
  type        = number
  default     = 2048
}

variable "min_capacity" {
  description = "Minimum number of tasks (0 for scale-to-zero)"
  type        = number
  default     = 0
}

variable "max_capacity" {
  description = "Maximum number of tasks"
  type        = number
  default     = 4
}

variable "tags" {
  description = "Additional tags for all resources"
  type        = map(string)
  default     = {}
}
