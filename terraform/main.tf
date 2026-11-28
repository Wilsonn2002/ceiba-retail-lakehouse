locals {
  cuenta = data.aws_caller_identity.actual.account_id
  zonas  = ["landing", "bronze", "silver", "gold"]
}

# ---------------- Data lake: un bucket por zona ----------------
resource "aws_s3_bucket" "zona" {
  for_each      = toset(concat(local.zonas, ["scripts", "athena"]))
  bucket        = "${var.prefijo}-${local.cuenta}-${each.key}"
  force_destroy = true # permite `terraform destroy` aunque haya datos (requisito de la entrega final)
}

resource "aws_s3_bucket_public_access_block" "zona" {
  for_each                = aws_s3_bucket.zona
  bucket                  = each.value.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "zona" {
  for_each = aws_s3_bucket.zona
  bucket   = each.value.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Los resultados de Athena no se necesitan mas de una semana
resource "aws_s3_bucket_lifecycle_configuration" "athena" {
  bucket = aws_s3_bucket.zona["athena"].id
  rule {
    id     = "expirar-resultados"
    status = "Enabled"
    filter {}
    expiration {
      days = 7
    }
  }
}

# ---------------- Scripts de Glue ----------------
data "archive_file" "ceiba_etl" {
  type        = "zip"
  source_dir  = "${path.module}/../glue/ceiba_etl"
  output_path = "${path.module}/.build/ceiba_etl.zip"
  excludes    = ["__pycache__", "__pycache__/*"]
}

resource "aws_s3_object" "libreria" {
  bucket = aws_s3_bucket.zona["scripts"].id
  key    = "libs/ceiba_etl.zip"
  source = data.archive_file.ceiba_etl.output_path
  etag   = data.archive_file.ceiba_etl.output_md5
}

resource "aws_s3_object" "job" {
  for_each = toset(["bronze", "silver", "gold"])
  bucket   = aws_s3_bucket.zona["scripts"].id
  key      = "jobs/${each.key}.py"
  source   = "${path.module}/../glue/jobs/${each.key}.py"
  etag     = filemd5("${path.module}/../glue/jobs/${each.key}.py")
}
