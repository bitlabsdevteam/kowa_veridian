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
  description = "VPC ID where Aurora will be deployed"
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for Aurora subnet group"
  type        = list(string)
}

variable "vpc_cidr" {
  description = "VPC CIDR block for security group ingress"
  type        = string
}

variable "min_acu" {
  description = "Minimum Aurora Capacity Units (0.5 for dev)"
  type        = number
  default     = 0.5
}

variable "max_acu" {
  description = "Maximum Aurora Capacity Units"
  type        = number
  default     = 8
}

variable "database_name" {
  description = "Name of the default database"
  type        = string
  default     = "veridian"
}

variable "master_username" {
  description = "Master username for Aurora"
  type        = string
  default     = "veridian_admin"
}

variable "deletion_protection" {
  description = "Enable deletion protection"
  type        = bool
  default     = false
}

variable "backup_retention_period" {
  description = "Days to retain automated backups"
  type        = number
  default     = 7
}

variable "tags" {
  description = "Additional tags for all resources"
  type        = map(string)
  default     = {}
}
