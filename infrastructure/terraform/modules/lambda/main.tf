###############################################################################
# Lambda Functions — API (FastAPI+Mangum), Ingestion (SQS), DLQ Processor
###############################################################################

locals {
  name_prefix = "${var.project}-${var.environment}"

  common_tags = merge(var.tags, {
    Project     = var.project
    Environment = var.environment
    ManagedBy   = "terraform"
  })

  image_uri = "${var.ecr_repository_url}:${var.image_tag}"

  common_env_vars = {
    ENVIRONMENT          = var.environment
    AWS_REGION_NAME      = data.aws_region.current.id
    DATABASE_URL         = var.database_url
    RAW_BUCKET           = split(":", var.raw_bucket_arn)[5]
    PROCESSED_BUCKET     = split(":", var.processed_bucket_arn)[5]
    INGESTION_QUEUE_URL  = var.ingestion_queue_url
    PROCESSING_QUEUE_URL = var.processing_queue_url
    LOG_LEVEL            = var.environment == "dev" ? "DEBUG" : "INFO"
  }
}

data "aws_region" "current" {}
data "aws_caller_identity" "current" {}

# -----------------------------------------------------------------------------
# Security Group — Lambda functions (VPC-attached)
# -----------------------------------------------------------------------------
resource "aws_security_group" "lambda" {
  name_prefix = "${local.name_prefix}-lambda-"
  description = "Security group for VPC-attached Lambda functions"
  vpc_id      = var.vpc_id

  egress {
    description = "All outbound traffic"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-lambda-sg"
  })

  lifecycle {
    create_before_destroy = true
  }
}

# =============================================================================
# IAM — Shared execution role with per-function inline policies
# =============================================================================

# -----------------------------------------------------------------------------
# Base execution role (shared by all Lambda functions)
# -----------------------------------------------------------------------------
data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

# -----------------------------------------------------------------------------
# API Lambda — Role + Policies
# -----------------------------------------------------------------------------
resource "aws_iam_role" "api" {
  name               = "${local.name_prefix}-lambda-api"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
  tags               = local.common_tags
}

resource "aws_iam_role_policy_attachment" "api_vpc" {
  role       = aws_iam_role.api.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

resource "aws_iam_role_policy" "api" {
  name = "${local.name_prefix}-lambda-api-policy"
  role = aws_iam_role.api.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "S3Access"
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          var.raw_bucket_arn,
          "${var.raw_bucket_arn}/*",
          var.processed_bucket_arn,
          "${var.processed_bucket_arn}/*"
        ]
      },
      {
        Sid    = "SQSSend"
        Effect = "Allow"
        Action = [
          "sqs:SendMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = [
          var.ingestion_queue_arn,
          var.processing_queue_arn
        ]
      },
      {
        Sid    = "SecretsManager"
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = [var.aurora_secret_arn]
      },
      {
        Sid    = "CloudWatchLogs"
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:*"
      }
    ]
  })
}

# -----------------------------------------------------------------------------
# Ingestion Lambda — Role + Policies
# -----------------------------------------------------------------------------
resource "aws_iam_role" "ingestion" {
  name               = "${local.name_prefix}-lambda-ingestion"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
  tags               = local.common_tags
}

resource "aws_iam_role_policy_attachment" "ingestion_vpc" {
  role       = aws_iam_role.ingestion.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

resource "aws_iam_role_policy" "ingestion" {
  name = "${local.name_prefix}-lambda-ingestion-policy"
  role = aws_iam_role.ingestion.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "S3Read"
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:HeadObject"
        ]
        Resource = [
          "${var.raw_bucket_arn}/*"
        ]
      },
      {
        Sid    = "SQSConsume"
        Effect = "Allow"
        Action = [
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = [var.ingestion_queue_arn]
      },
      {
        Sid    = "SQSSendToProcessing"
        Effect = "Allow"
        Action = [
          "sqs:SendMessage"
        ]
        Resource = [var.processing_queue_arn]
      },
      {
        Sid    = "BedrockInvoke"
        Effect = "Allow"
        Action = [
          "bedrock:InvokeModel"
        ]
        Resource = "arn:aws:bedrock:${data.aws_region.current.id}::foundation-model/anthropic.*"
      },
      {
        Sid    = "SecretsManager"
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = [var.aurora_secret_arn]
      },
      {
        Sid    = "CloudWatchLogs"
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:*"
      }
    ]
  })
}

# -----------------------------------------------------------------------------
# DLQ Processor Lambda — Role + Policies
# -----------------------------------------------------------------------------
resource "aws_iam_role" "dlq_processor" {
  name               = "${local.name_prefix}-lambda-dlq-processor"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
  tags               = local.common_tags
}

resource "aws_iam_role_policy_attachment" "dlq_processor_vpc" {
  role       = aws_iam_role.dlq_processor.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

resource "aws_iam_role_policy" "dlq_processor" {
  name = "${local.name_prefix}-lambda-dlq-processor-policy"
  role = aws_iam_role.dlq_processor.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "SQSConsumeDLQ"
        Effect = "Allow"
        Action = [
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes"
        ]
        Resource = [
          var.ingestion_dlq_arn,
          var.processing_dlq_arn
        ]
      },
      {
        Sid    = "SQSRequeue"
        Effect = "Allow"
        Action = [
          "sqs:SendMessage"
        ]
        Resource = [
          var.ingestion_queue_arn,
          var.processing_queue_arn
        ]
      },
      {
        Sid    = "SecretsManager"
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = [var.aurora_secret_arn]
      },
      {
        Sid    = "CloudWatchLogs"
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:*"
      }
    ]
  })
}

# =============================================================================
# Lambda Functions
# =============================================================================

# -----------------------------------------------------------------------------
# API Lambda — FastAPI + Mangum (1024MB, 30s)
# -----------------------------------------------------------------------------
resource "aws_lambda_function" "api" {
  function_name = "${local.name_prefix}-api"
  role          = aws_iam_role.api.arn
  package_type  = "Image"
  image_uri     = local.image_uri
  timeout       = 30
  memory_size   = 1024

  image_config {
    command = ["veridian.handlers.api.handler"]
  }

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = local.common_env_vars
  }

  reserved_concurrent_executions = 10

  tags = merge(local.common_tags, {
    Name     = "${local.name_prefix}-api"
    Function = "api"
  })
}

# -----------------------------------------------------------------------------
# Ingestion Lambda — SQS Trigger (2048MB, 120s)
# -----------------------------------------------------------------------------
resource "aws_lambda_function" "ingestion" {
  function_name = "${local.name_prefix}-ingestion"
  role          = aws_iam_role.ingestion.arn
  package_type  = "Image"
  image_uri     = local.image_uri
  timeout       = 120
  memory_size   = 2048

  image_config {
    command = ["veridian.handlers.ingestion.handler"]
  }

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = local.common_env_vars
  }

  reserved_concurrent_executions = 5

  tags = merge(local.common_tags, {
    Name     = "${local.name_prefix}-ingestion"
    Function = "ingestion"
  })
}

resource "aws_lambda_event_source_mapping" "ingestion_sqs" {
  event_source_arn = var.ingestion_queue_arn
  function_name    = aws_lambda_function.ingestion.arn
  batch_size       = 1
  enabled          = true
}

# -----------------------------------------------------------------------------
# DLQ Processor Lambda (512MB, 60s)
# -----------------------------------------------------------------------------
resource "aws_lambda_function" "dlq_processor" {
  function_name = "${local.name_prefix}-dlq-processor"
  role          = aws_iam_role.dlq_processor.arn
  package_type  = "Image"
  image_uri     = local.image_uri
  timeout       = 60
  memory_size   = 512

  image_config {
    command = ["veridian.handlers.dlq_processor.handler"]
  }

  vpc_config {
    subnet_ids         = var.private_subnet_ids
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = local.common_env_vars
  }

  reserved_concurrent_executions = 1

  tags = merge(local.common_tags, {
    Name     = "${local.name_prefix}-dlq-processor"
    Function = "dlq-processor"
  })
}

# -----------------------------------------------------------------------------
# CloudWatch Log Groups (explicit for retention control)
# -----------------------------------------------------------------------------
resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${aws_lambda_function.api.function_name}"
  retention_in_days = var.environment == "dev" ? 7 : 90
  tags              = local.common_tags
}

resource "aws_cloudwatch_log_group" "ingestion" {
  name              = "/aws/lambda/${aws_lambda_function.ingestion.function_name}"
  retention_in_days = var.environment == "dev" ? 7 : 90
  tags              = local.common_tags
}

resource "aws_cloudwatch_log_group" "dlq_processor" {
  name              = "/aws/lambda/${aws_lambda_function.dlq_processor.function_name}"
  retention_in_days = var.environment == "dev" ? 7 : 90
  tags              = local.common_tags
}
