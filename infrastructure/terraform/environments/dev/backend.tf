terraform {
  backend "s3" {
    bucket         = "veridian-terraform-state"
    key            = "environments/dev/terraform.tfstate"
    region         = "ap-northeast-1"
    encrypt        = true
    dynamodb_table = "veridian-terraform-locks"
  }
}
