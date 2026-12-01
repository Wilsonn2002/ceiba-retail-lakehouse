variable "aws_profile" {
  description = "Perfil de AWS CLI de cada integrante"
  type        = string
  default     = "ceiba-v2"
}

variable "region" {
  description = "Region operativa del despliegue"
  type        = string
  default     = "us-east-1"
}

variable "prefijo" {
  description = "Prefijo de nombres de recursos"
  type        = string
  default     = "ceiba-retail"
}

variable "presupuesto_usd" {
  description = "Tope de gasto autorizado por el docente para el grupo"
  type        = number
  default     = 10
}

variable "correos_alerta" {
  description = "Correos que reciben las alertas de presupuesto (definirlos en terraform.tfvars, que no se sube a Git)"
  type        = list(string)
}

variable "habilitar_glue_etl" {
  description = "Crear los jobs y crawlers de AWS Glue en la cuenta autorizada."
  type        = bool
  default     = true
}

variable "fargate_cpu" {
  description = "vCPU de la tarea Spark en Fargate (en unidades de 1024). Valores validos con 16 GB: 2048 o 4096"
  type        = number
  default     = 4096
}

variable "fargate_memoria" {
  description = "Memoria de la tarea Spark en MiB"
  type        = number
  default     = 16384
}

variable "fargate_driver_memory" {
  description = "Memoria del driver de Spark (debe ser menor que la de la tarea)"
  type        = string
  default     = "12g"
}

variable "glue_workers" {
  description = "Numero de workers G.1X por job (cada uno es 1 DPU; el minimo permitido es 2)"
  type        = number
  default     = 2
}

variable "habilitar_fargate" {
  description = "Desplegar la alternativa ECS Fargate solo cuando sea necesaria"
  type        = bool
  default     = false
}

variable "cuenta_aws_esperada" {
  description = "ID de cuenta autorizada para este despliegue (definir en tfvars)"
  type        = string
  validation {
    condition     = can(regex("^[0-9]{12}$", var.cuenta_aws_esperada))
    error_message = "Se requiere un ID de cuenta AWS de 12 digitos."
  }
}

variable "nombre_presupuesto" {
  description = "Nombre de un presupuesto existente a importar, si corresponde"
  type        = string
  default     = null
}
