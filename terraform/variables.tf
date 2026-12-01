variable "aws_profile" {
  description = "Perfil de AWS CLI de cada integrante"
  type        = string
  default     = "ceiba"
}

variable "region" {
  description = "Region operativa (us-east-1 tiene un SCP que niega AWS Glue)"
  type        = string
  default     = "us-east-2"
}

variable "prefijo" {
  description = "Prefijo de nombres de recursos"
  type        = string
  default     = "ceiba-retail"
}

variable "presupuesto_usd" {
  description = "Tope de gasto autorizado por el docente para el grupo"
  type        = number
  default     = 20
}

variable "correos_alerta" {
  description = "Correos que reciben las alertas de presupuesto (definirlos en terraform.tfvars, que no se sube a Git)"
  type        = list(string)
}

variable "habilitar_glue_etl" {
  description = "Crear los jobs y crawlers de AWS Glue. Dejar en false mientras la cuenta tenga denegado Glue ETL (CreateJob/CreateCrawler dan 'Account ... is denied access'); poner true cuando AWS lo habilite."
  type        = bool
  default     = false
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
