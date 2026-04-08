###############################################################################
# SQS Queues — Ingestion, Processing, and their DLQs
###############################################################################

locals {
  name_prefix = "${var.project}-${var.environment}"

  common_tags = merge(var.tags, {
    Project     = var.project
    Environment = var.environment
    ManagedBy   = "terraform"
  })
}

# -----------------------------------------------------------------------------
# Ingestion DLQ
# -----------------------------------------------------------------------------
resource "aws_sqs_queue" "ingestion_dlq" {
  name                      = "${local.name_prefix}-ingestion-dlq"
  message_retention_seconds = 1209600 # 14 days

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-ingestion-dlq"
  })
}

# -----------------------------------------------------------------------------
# Ingestion Queue — 120s visibility, 4d retention, max receive 3 → DLQ
# -----------------------------------------------------------------------------
resource "aws_sqs_queue" "ingestion" {
  name                       = "${local.name_prefix}-ingestion-queue"
  visibility_timeout_seconds = 120
  message_retention_seconds  = 345600 # 4 days
  receive_wait_time_seconds  = 20     # Long polling

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.ingestion_dlq.arn
    maxReceiveCount     = 3
  })

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-ingestion-queue"
  })
}

# -----------------------------------------------------------------------------
# Processing DLQ
# -----------------------------------------------------------------------------
resource "aws_sqs_queue" "processing_dlq" {
  name                      = "${local.name_prefix}-processing-dlq"
  message_retention_seconds = 1209600 # 14 days

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-processing-dlq"
  })
}

# -----------------------------------------------------------------------------
# Processing Queue — 300s visibility, 4d retention, max receive 3 → DLQ
# -----------------------------------------------------------------------------
resource "aws_sqs_queue" "processing" {
  name                       = "${local.name_prefix}-processing-queue"
  visibility_timeout_seconds = 300
  message_retention_seconds  = 345600 # 4 days
  receive_wait_time_seconds  = 20     # Long polling

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.processing_dlq.arn
    maxReceiveCount     = 3
  })

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-processing-queue"
  })
}
