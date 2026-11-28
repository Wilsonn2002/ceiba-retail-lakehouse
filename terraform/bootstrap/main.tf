# Bootstrap: crea UNA sola vez el bucket del estado remoto de Terraform.
# Lo aplica un solo integrante; el otro solo usa el backend (ver docs/TERRAFORM_ESTADO_COMPARTIDO.md).
# Este modulo guarda su propio estado en local (el archivo *.tfstate esta en .gitignore).

terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

variable "aws_profile" {
  type    = string
  default = "ceiba"
}

variable "region" {
  type    = string
  default = "us-east-2"
}

provider "aws" {
  region  = var.region
  profile = var.aws_profile
  default_tags {
    tags = { Proyecto = "ceiba-retail-lakehouse", Componente = "estado-terraform", Gestionado = "terraform" }
  }
}

data "aws_caller_identity" "actual" {}

resource "aws_s3_bucket" "estado" {
  bucket = "ceiba-retail-tfstate-${data.aws_caller_identity.actual.account_id}"
}

resource "aws_s3_bucket_versioning" "estado" {
  bucket = aws_s3_bucket.estado.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "estado" {
  bucket = aws_s3_bucket.estado.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "estado" {
  bucket                  = aws_s3_bucket.estado.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

output "bucket_estado" {
  value = aws_s3_bucket.estado.id
}
