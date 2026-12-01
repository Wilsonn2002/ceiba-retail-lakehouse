# ---------------- API REST: Lambda + API Gateway HTTP API ----------------
#
# Root independiente del lakehouse para no mezclar su estado con la
# infraestructura V1 desplegada. Antes de terraform apply ejecutar
# scripts/empaquetar_api.ps1 (genera terraform/.build/psycopg-layer.zip).

locals {
  api_rutas      = toset(["salud", "ventas/mensuales", "periodos", "panel"])
  api_zips       = "${path.module}/../.build"
  api_capa       = "${local.api_zips}/psycopg-layer.zip"
  api_tiene_capa = fileexists(local.api_capa)
}

# Rol de ejecucion de la Lambda
data "aws_iam_policy_document" "api_confianza" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "api" {
  name               = "${var.prefijo}-api"
  assume_role_policy = data.aws_iam_policy_document.api_confianza.json
}

resource "aws_iam_role_policy_attachment" "api_logs" {
  role       = aws_iam_role.api.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# La cadena de conexion vive en Secrets Manager, nunca en el codigo ni en Git.
resource "aws_secretsmanager_secret" "dw" {
  name                    = "${var.prefijo}/dw-url"
  description             = "Cadena de conexion del Data Warehouse Neon (ceiba-dw)"
  recovery_window_in_days = 0
}

# Opcional: si se define dw_url en terraform.tfvars se crea la version.
# Si se omite, cargar el valor con:
#   aws secretsmanager put-secret-value --secret-id ceiba-retail/dw-url --secret-string "..."
resource "aws_secretsmanager_secret_version" "dw" {
  count         = var.dw_url == null ? 0 : 1
  secret_id     = aws_secretsmanager_secret.dw.id
  secret_string = var.dw_url
}

data "aws_iam_policy_document" "api_secreto" {
  statement {
    sid       = "LeerCadenaDw"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_secretsmanager_secret.dw.arn]
  }
}

resource "aws_iam_role_policy" "api_secreto" {
  name   = "leer-secreto-dw"
  role   = aws_iam_role.api.id
  policy = data.aws_iam_policy_document.api_secreto.json
}

# Capa con psycopg (driver PostgreSQL). La genera scripts/empaquetar_api.ps1.
resource "aws_lambda_layer_version" "psycopg" {
  count               = local.api_tiene_capa ? 1 : 0
  layer_name          = "${var.prefijo}-psycopg"
  description         = "psycopg 3 para conectar la API al Data Warehouse"
  filename            = local.api_capa
  source_code_hash    = local.api_tiene_capa ? filebase64sha256(local.api_capa) : null
  compatible_runtimes = [var.api_python_runtime]
}

# El ZIP de la funcion se arma con el codigo de lambda/api (handler, dashboard_api y main).
data "archive_file" "api" {
  type        = "zip"
  output_path = "${local.api_zips}/api-function.zip"
  source_dir  = "${path.module}/../../lambda/api"
  excludes    = ["__pycache__", "*.pyc", "requirements.txt"]
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${var.prefijo}-api"
  retention_in_days = 7
}

resource "aws_lambda_function" "api" {
  function_name    = "${var.prefijo}-api"
  role             = aws_iam_role.api.arn
  runtime          = var.api_python_runtime
  handler          = "main.lambda_handler"
  filename         = data.archive_file.api.output_path
  source_code_hash = data.archive_file.api.output_base64sha256
  timeout          = 30
  memory_size      = 512
  layers           = compact([one(aws_lambda_layer_version.psycopg[*].arn)])

  environment {
    variables = {
      DW_SECRET_ID = aws_secretsmanager_secret.dw.name
    }
  }

  lifecycle {
    precondition {
      condition     = local.api_tiene_capa
      error_message = "Falta terraform/.build/psycopg-layer.zip. Ejecuta scripts/empaquetar_api.ps1 antes de terraform apply."
    }
  }

  depends_on = [aws_iam_role_policy.api_secreto, aws_cloudwatch_log_group.api]
}

# API Gateway HTTP API (mas economica que la REST API para este caso)
resource "aws_apigatewayv2_api" "api" {
  name          = "${var.prefijo}-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = ["*"]
    allow_methods = ["GET", "OPTIONS"]
    allow_headers = ["content-type"]
    max_age       = 300
  }
}

resource "aws_apigatewayv2_integration" "api" {
  api_id                 = aws_apigatewayv2_api.api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.api.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "rutas" {
  for_each  = local.api_rutas
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "GET /${each.key}"
  target    = "integrations/${aws_apigatewayv2_integration.api.id}"
}

resource "aws_apigatewayv2_stage" "predeterminada" {
  api_id      = aws_apigatewayv2_api.api.id
  name        = "$default"
  auto_deploy = true
}

resource "aws_lambda_permission" "api" {
  statement_id  = "PermitirApiGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.api.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.api.execution_arn}/*/*"
}
