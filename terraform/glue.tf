# ---------------- Catalogo de datos ----------------
resource "aws_glue_catalog_database" "zona" {
  for_each = toset(["bronze", "silver", "gold"])
  name     = "ceiba_${each.key}"
}

# ---------------- Rol de ejecucion (minimo privilegio) ----------------
data "aws_iam_policy_document" "glue_confianza" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["glue.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "glue" {
  name               = "${var.prefijo}-glue"
  assume_role_policy = data.aws_iam_policy_document.glue_confianza.json
}

resource "aws_iam_role_policy_attachment" "glue_servicio" {
  role       = aws_iam_role.glue.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole"
}

data "aws_iam_policy_document" "glue_s3" {
  statement {
    sid       = "ListarBuckets"
    actions   = ["s3:ListBucket", "s3:GetBucketLocation"]
    resources = [for b in aws_s3_bucket.zona : b.arn]
  }
  statement {
    sid       = "LeerYEscribir"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = [for b in aws_s3_bucket.zona : "${b.arn}/*"]
  }
}

resource "aws_iam_role_policy" "glue_s3" {
  name   = "acceso-data-lake"
  role   = aws_iam_role.glue.id
  policy = data.aws_iam_policy_document.glue_s3.json
}

# ---------------- Jobs ----------------
resource "aws_glue_job" "etl" {
  for_each          = var.habilitar_glue_etl ? toset(["bronze", "silver", "gold"]) : toset([])
  name              = "${var.prefijo}-${each.key}"
  role_arn          = aws_iam_role.glue.arn
  glue_version      = "5.0" # Spark 3.5, el mismo que se usa para probar en local
  worker_type       = "G.1X"
  number_of_workers = var.glue_workers
  timeout           = 30 # minutos: evita que un job colgado consuma credito
  max_retries       = 0

  command {
    name            = "glueetl"
    python_version  = "3"
    script_location = "s3://${aws_s3_bucket.zona["scripts"].id}/jobs/${each.key}.py"
  }

  default_arguments = {
    "--extra-py-files"                   = "s3://${aws_s3_bucket.zona["scripts"].id}/libs/ceiba_etl.zip"
    "--landing-uri"                      = "s3://${aws_s3_bucket.zona["landing"].id}"
    "--bronze-uri"                       = "s3://${aws_s3_bucket.zona["bronze"].id}"
    "--silver-uri"                       = "s3://${aws_s3_bucket.zona["silver"].id}"
    "--gold-uri"                         = "s3://${aws_s3_bucket.zona["gold"].id}"
    "--enable-metrics"                   = "true"
    "--enable-continuous-cloudwatch-log" = "true"
  }

  depends_on = [aws_s3_object.job, aws_s3_object.libreria]
}

# ---------------- Crawlers (se ejecutan a demanda para registrar tablas en Athena) ----------------
resource "aws_glue_crawler" "zona" {
  for_each      = var.habilitar_glue_etl ? toset(["bronze", "silver", "gold"]) : toset([])
  name          = "${var.prefijo}-${each.key}"
  role          = aws_iam_role.glue.arn
  database_name = aws_glue_catalog_database.zona[each.key].name

  s3_target {
    path = "s3://${aws_s3_bucket.zona[each.key].id}/"
  }
}

# ---------------- Athena ----------------
resource "aws_athena_workgroup" "ceiba" {
  name          = var.prefijo
  force_destroy = true

  configuration {
    enforce_workgroup_configuration = true
    bytes_scanned_cutoff_per_query  = 1073741824 # 1 GB por consulta

    result_configuration {
      output_location = "s3://${aws_s3_bucket.zona["athena"].id}/resultados/"
    }
  }
}
