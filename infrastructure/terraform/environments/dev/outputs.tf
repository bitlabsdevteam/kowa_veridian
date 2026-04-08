# VPC
output "vpc_id" {
  description = "VPC ID"
  value       = module.vpc.vpc_id
}

output "private_subnet_ids" {
  description = "Private subnet IDs"
  value       = module.vpc.private_subnet_ids
}

output "public_subnet_ids" {
  description = "Public subnet IDs"
  value       = module.vpc.public_subnet_ids
}

# Aurora
output "aurora_cluster_endpoint" {
  description = "Aurora cluster writer endpoint"
  value       = module.aurora.cluster_endpoint
}

output "aurora_secret_arn" {
  description = "ARN of Aurora credentials secret"
  value       = module.aurora.secret_arn
}

# S3
output "raw_bucket_name" {
  description = "Raw documents S3 bucket name"
  value       = module.s3.raw_bucket_name
}

output "processed_bucket_name" {
  description = "Processed data S3 bucket name"
  value       = module.s3.processed_bucket_name
}

# SQS
output "ingestion_queue_url" {
  description = "Ingestion SQS queue URL"
  value       = module.sqs.ingestion_queue_url
}

output "processing_queue_url" {
  description = "Processing SQS queue URL"
  value       = module.sqs.processing_queue_url
}

# ECR
output "ecr_repository_url" {
  description = "ECR repository URL"
  value       = module.ecr.repository_url
}
