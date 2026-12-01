output "api_url" {
  description = "URL base del endpoint HTTP de la API"
  value       = aws_apigatewayv2_stage.predeterminada.invoke_url
}

output "api_lambda" {
  description = "Nombre de la funcion Lambda de la API"
  value       = aws_lambda_function.api.function_name
}

output "api_secreto_arn" {
  description = "ARN del secreto con la cadena de conexion del DW"
  value       = aws_secretsmanager_secret.dw.arn
}
