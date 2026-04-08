###############################################################################
# Aurora Serverless v2 PostgreSQL 16 — Multi-AZ, encrypted, pgvector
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
# Subnet Group
# -----------------------------------------------------------------------------
resource "aws_db_subnet_group" "aurora" {
  name       = "${local.name_prefix}-aurora"
  subnet_ids = var.private_subnet_ids

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-aurora-subnet-group"
  })
}

# -----------------------------------------------------------------------------
# Security Group — Allow 5432 from VPC (Lambda / ECS)
# -----------------------------------------------------------------------------
resource "aws_security_group" "aurora" {
  name_prefix = "${local.name_prefix}-aurora-"
  description = "Security group for Aurora Serverless v2"
  vpc_id      = var.vpc_id

  ingress {
    description = "PostgreSQL from VPC"
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = [var.vpc_cidr]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-aurora-sg"
  })

  lifecycle {
    create_before_destroy = true
  }
}

# -----------------------------------------------------------------------------
# Secrets Manager — DB credentials
# -----------------------------------------------------------------------------
resource "aws_secretsmanager_secret" "aurora" {
  name                    = "${local.name_prefix}/aurora/credentials"
  description             = "Aurora Serverless v2 master credentials"
  recovery_window_in_days = var.environment == "dev" ? 0 : 30

  tags = local.common_tags
}

resource "random_password" "aurora" {
  length           = 32
  special          = true
  override_special = "!#$%&*()-_=+[]{}<>:?"
}

resource "aws_secretsmanager_secret_version" "aurora" {
  secret_id = aws_secretsmanager_secret.aurora.id
  secret_string = jsonencode({
    username = var.master_username
    password = random_password.aurora.result
    dbname   = var.database_name
    engine   = "postgres"
    port     = 5432
  })
}

# -----------------------------------------------------------------------------
# Aurora Cluster
# -----------------------------------------------------------------------------
resource "aws_rds_cluster" "aurora" {
  cluster_identifier = "${local.name_prefix}-aurora"
  engine             = "aurora-postgresql"
  engine_mode        = "provisioned"
  engine_version     = "16.4"
  database_name      = var.database_name
  master_username    = var.master_username
  master_password    = random_password.aurora.result

  db_subnet_group_name   = aws_db_subnet_group.aurora.name
  vpc_security_group_ids = [aws_security_group.aurora.id]

  storage_encrypted = true

  backup_retention_period = var.backup_retention_period
  preferred_backup_window = "03:00-04:00"

  deletion_protection = var.deletion_protection
  skip_final_snapshot = var.environment == "dev" ? true : false
  final_snapshot_identifier = var.environment == "dev" ? null : "${local.name_prefix}-aurora-final"

  serverlessv2_scaling_configuration {
    min_capacity = var.min_acu
    max_capacity = var.max_acu
  }

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-aurora"
  })
}

# -----------------------------------------------------------------------------
# Aurora Instances (Multi-AZ: writer + reader)
# -----------------------------------------------------------------------------
resource "aws_rds_cluster_instance" "writer" {
  identifier         = "${local.name_prefix}-aurora-writer"
  cluster_identifier = aws_rds_cluster.aurora.id
  instance_class     = "db.serverless"
  engine             = aws_rds_cluster.aurora.engine
  engine_version     = aws_rds_cluster.aurora.engine_version

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-aurora-writer"
  })
}

resource "aws_rds_cluster_instance" "reader" {
  count = var.environment == "dev" ? 0 : 1

  identifier         = "${local.name_prefix}-aurora-reader"
  cluster_identifier = aws_rds_cluster.aurora.id
  instance_class     = "db.serverless"
  engine             = aws_rds_cluster.aurora.engine
  engine_version     = aws_rds_cluster.aurora.engine_version

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-aurora-reader"
  })
}
