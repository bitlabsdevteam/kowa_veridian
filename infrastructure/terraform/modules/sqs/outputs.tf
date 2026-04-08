output "ingestion_queue_url" {
  description = "URL of the ingestion SQS queue"
  value       = aws_sqs_queue.ingestion.url
}

output "ingestion_queue_arn" {
  description = "ARN of the ingestion SQS queue"
  value       = aws_sqs_queue.ingestion.arn
}

output "ingestion_dlq_url" {
  description = "URL of the ingestion dead-letter queue"
  value       = aws_sqs_queue.ingestion_dlq.url
}

output "ingestion_dlq_arn" {
  description = "ARN of the ingestion dead-letter queue"
  value       = aws_sqs_queue.ingestion_dlq.arn
}

output "processing_queue_url" {
  description = "URL of the processing SQS queue"
  value       = aws_sqs_queue.processing.url
}

output "processing_queue_arn" {
  description = "ARN of the processing SQS queue"
  value       = aws_sqs_queue.processing.arn
}

output "processing_queue_name" {
  description = "Name of the processing SQS queue (for ECS auto-scaling)"
  value       = aws_sqs_queue.processing.name
}

output "processing_dlq_url" {
  description = "URL of the processing dead-letter queue"
  value       = aws_sqs_queue.processing_dlq.url
}

output "processing_dlq_arn" {
  description = "ARN of the processing dead-letter queue"
  value       = aws_sqs_queue.processing_dlq.arn
}
