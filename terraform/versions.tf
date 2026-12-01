terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.4"
    }
  }

  # Estado compartido. Los valores se pasan al iniciar:
  #   terraform init -backend-config=backend.hcl      (ver backend.example.hcl)
  backend "s3" {}
}

provider "aws" {
  region              = var.region
  profile             = var.aws_profile
  allowed_account_ids = [var.cuenta_aws_esperada]

  default_tags {
    tags = {
      Proyecto   = "ceiba-retail-lakehouse"
      Curso      = "computacion-paralela-y-distribuida"
      Gestionado = "terraform"
    }
  }
}

data "aws_caller_identity" "actual" {}
