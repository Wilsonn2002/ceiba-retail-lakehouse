locals {
  cuenta   = data.aws_caller_identity.actual.account_id
  zonas    = ["landing", "bronze", "silver", "gold"]
  prefijos = concat(local.zonas, ["scripts", "athena", "temporary"])
  rutas_s3 = { for zona in local.prefijos : zona => "s3://${aws_s3_bucket.lakehouse.id}/${zona}" }
}

# Un bucket de datos; el estado de Terraform permanece en el bucket de bootstrap.
resource "aws_s3_bucket" "lakehouse" {
  bucket        = "${var.prefijo}-${local.cuenta}-lakehouse"
  force_destroy = true # solo para el desmontaje final autorizado
}

resource "aws_s3_bucket_public_access_block" "lakehouse" {
  bucket                  = aws_s3_bucket.lakehouse.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "lakehouse" {
  bucket = aws_s3_bucket.lakehouse.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Solo expiran los resultados de Athena y los archivos temporales, nunca los datos.
resource "aws_s3_bucket_lifecycle_configuration" "athena" {
  bucket = aws_s3_bucket.lakehouse.id
  rule {
    id     = "expirar-resultados"
    status = "Enabled"
    filter {
      prefix = "athena/resultados/"
    }
    expiration {
      days = 7
    }
  }
  rule {
    id     = "expirar-temporales"
    status = "Enabled"
    filter {
      prefix = "temporary/"
    }
    expiration {
      days = 7
    }
  }
}

# El ZIP debe conservar el directorio ceiba_etl para los imports de Python.
data "archive_file" "ceiba_etl" {
  type        = "zip"
  output_path = "${path.module}/.build/ceiba_etl.zip"
  dynamic "source" {
    for_each = fileset("${path.module}/../glue", "ceiba_etl/*.py")
    content {
      content  = file("${path.module}/../glue/${source.value}")
      filename = source.value
    }
  }
}

resource "aws_s3_object" "libreria" {
  bucket = aws_s3_bucket.lakehouse.id
  key    = "scripts/libs/ceiba_etl.zip"
  source = data.archive_file.ceiba_etl.output_path
  etag   = data.archive_file.ceiba_etl.output_md5
}

resource "aws_s3_object" "job" {
  for_each = toset(["bronze", "silver", "gold"])
  bucket   = aws_s3_bucket.lakehouse.id
  key      = "scripts/jobs/${each.key}.py"
  source   = "${path.module}/../glue/jobs/${each.key}.py"
  etag     = filemd5("${path.module}/../glue/jobs/${each.key}.py")
}
