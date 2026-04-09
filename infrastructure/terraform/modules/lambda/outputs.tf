output "api_function_name" {
  description = "Name of the API Lambda function"
  value       = aws_lambda_function.api.function_name
}

output "api_function_arn" {
  description = "ARN of the API Lambda function"
  value       = aws_lambda_function.api.arn
}

output "api_invoke_arn" {
  description = "Invoke ARN of the API Lambda function (for API Gateway)"
  value       = aws_lambda_function.api.invoke_arn
}

output "ingestion_function_name" {
  description = "Name of the Ingestion Lambda function"
  value       = aws_lambda_function.ingestion.function_name
}

output "ingestion_function_arn" {
  description = "ARN of the Ingestion Lambda function"
  value       = aws_lambda_function.ingestion.arn
}

output "dlq_processor_function_name" {
  description = "Name of the DLQ Processor Lambda function"
  value       = aws_lambda_function.dlq_processor.function_name
}

output "dlq_processor_function_arn" {
  description = "ARN of the DLQ Processor Lambda function"
  value       = aws_lambda_function.dlq_processor.arn
}

output "security_group_id" {
  description = "Security group ID for Lambda functions"
  value       = aws_security_group.lambda.id
}
