###############################################################################
# VERIDIAN Dev Environment — Instantiates all core infrastructure modules
###############################################################################

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = var.project
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# -----------------------------------------------------------------------------
# VPC
# -----------------------------------------------------------------------------
module "vpc" {
  source = "../../modules/vpc"

  project            = var.project
  environment        = var.environment
  vpc_cidr           = "10.0.0.0/16"
  availability_zones = ["ap-northeast-1a", "ap-northeast-1c", "ap-northeast-1d"]
  single_nat_gateway = true # Cost optimization for dev
}

# -----------------------------------------------------------------------------
# Aurora Serverless v2
# -----------------------------------------------------------------------------
module "aurora" {
  source = "../../modules/aurora"

  project            = var.project
  environment        = var.environment
  vpc_id             = module.vpc.vpc_id
  private_subnet_ids = module.vpc.private_subnet_ids
  vpc_cidr           = module.vpc.vpc_cidr
  min_acu            = var.aurora_min_acu
  max_acu            = var.aurora_max_acu
  deletion_protection = false
}

# -----------------------------------------------------------------------------
# S3 Buckets
# -----------------------------------------------------------------------------
module "s3" {
  source = "../../modules/s3"

  project     = var.project
  environment = var.environment
}

# -----------------------------------------------------------------------------
# SQS Queues
# -----------------------------------------------------------------------------
module "sqs" {
  source = "../../modules/sqs"

  project     = var.project
  environment = var.environment
}

# -----------------------------------------------------------------------------
# ECR Repository
# -----------------------------------------------------------------------------
module "ecr" {
  source = "../../modules/ecr"

  project              = var.project
  environment          = var.environment
  image_retention_count = 10
}

# -----------------------------------------------------------------------------
# Lambda Functions
# -----------------------------------------------------------------------------
module "lambda" {
  source = "../../modules/lambda"

  project            = var.project
  environment        = var.environment
  vpc_id             = module.vpc.vpc_id
  private_subnet_ids = module.vpc.private_subnet_ids
  vpc_cidr           = module.vpc.vpc_cidr
  ecr_repository_url = module.ecr.repository_url
  image_tag          = var.image_tag

  raw_bucket_arn       = module.s3.raw_bucket_arn
  processed_bucket_arn = module.s3.processed_bucket_arn
  ingestion_queue_arn  = module.sqs.ingestion_queue_arn
  ingestion_queue_url  = module.sqs.ingestion_queue_url
  processing_queue_arn = module.sqs.processing_queue_arn
  processing_queue_url = module.sqs.processing_queue_url
  ingestion_dlq_arn    = module.sqs.ingestion_dlq_arn
  processing_dlq_arn   = module.sqs.processing_dlq_arn
  aurora_cluster_arn   = module.aurora.cluster_arn
  aurora_secret_arn    = module.aurora.secret_arn
  database_url         = "postgresql+asyncpg://${module.aurora.cluster_endpoint}:5432/veridian"
}

# -----------------------------------------------------------------------------
# API Gateway
# -----------------------------------------------------------------------------
module "api_gateway" {
  source = "../../modules/api-gateway"

  project                  = var.project
  environment              = var.environment
  api_lambda_invoke_arn    = module.lambda.api_invoke_arn
  api_lambda_function_name = module.lambda.api_function_name
}

# -----------------------------------------------------------------------------
# ECS Fargate (Orchestrator — scale-to-zero)
# -----------------------------------------------------------------------------
module "ecs" {
  source = "../../modules/ecs"

  project             = var.project
  environment         = var.environment
  vpc_id              = module.vpc.vpc_id
  private_subnet_ids  = module.vpc.private_subnet_ids
  vpc_cidr            = module.vpc.vpc_cidr
  ecr_repository_url  = module.ecr.repository_url
  ecr_repository_arn  = module.ecr.repository_arn
  image_tag           = var.image_tag

  raw_bucket_arn       = module.s3.raw_bucket_arn
  processed_bucket_arn = module.s3.processed_bucket_arn
  processing_queue_arn  = module.sqs.processing_queue_arn
  processing_queue_url  = module.sqs.processing_queue_url
  processing_queue_name = module.sqs.processing_queue_name
  aurora_secret_arn     = module.aurora.secret_arn
  database_url          = "postgresql+asyncpg://${module.aurora.cluster_endpoint}:5432/veridian"

  task_cpu     = 1024
  task_memory  = 2048
  min_capacity = 0
  max_capacity = 4
}
