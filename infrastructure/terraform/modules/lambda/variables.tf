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
  description = "VPC ID for Lambda security group"
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for VPC-attached Lambda functions"
  type        = list(string)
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

variable "ingestion_queue_arn" {
  description = "ARN of the ingestion SQS queue"
  type        = string
}

variable "ingestion_queue_url" {
  description = "URL of the ingestion SQS queue"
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

variable "ingestion_dlq_arn" {
  description = "ARN of the ingestion dead-letter queue"
  type        = string
}

variable "processing_dlq_arn" {
  description = "ARN of the processing dead-letter queue"
  type        = string
}

variable "aurora_cluster_arn" {
  description = "ARN of the Aurora cluster"
  type        = string
}

variable "aurora_secret_arn" {
  description = "ARN of the Secrets Manager secret for Aurora credentials"
  type        = string
}

variable "database_url" {
  description = "Database connection URL for Lambda environment"
  type        = string
  sensitive   = true
}

variable "vpc_cidr" {
  description = "VPC CIDR block for security group rules"
  type        = string
}

variable "tags" {
  description = "Additional tags for all resources"
  type        = map(string)
  default     = {}
}
