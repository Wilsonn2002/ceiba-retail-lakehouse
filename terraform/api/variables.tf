variable "aws_profile" {
  description = "Perfil de AWS CLI con acceso a la cuenta del lakehouse"
  type        = string
  default     = "ceiba"
}

variable "region" {
  description = "Region donde se despliega la API (us-east-2: Glue/Lambda permitidos)"
  type        = string
  default     = "us-east-2"
}

variable "prefijo" {
  description = "Prefijo de nombres de los recursos"
  type        = string
  default     = "ceiba-retail"
}

variable "cuenta_aws_esperada" {
  description = "ID de la cuenta AWS autorizada"
  type        = string
  validation {
    condition     = can(regex("^[0-9]{12}$", var.cuenta_aws_esperada))
    error_message = "Se requiere un ID de cuenta AWS de 12 digitos."
  }
}

variable "api_python_runtime" {
  description = "Runtime de Python de la Lambda (debe coincidir con la capa empaquetada)"
  type        = string
  default     = "python3.12"
}

variable "dw_url" {
  description = "Cadena de conexion de Neon DW. Si se omite, el secreto se crea vacio y se carga con aws secretsmanager put-secret-value."
  type        = string
  sensitive   = true
  default     = null
}
