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

variable "glue_workers" {
  description = "Numero de workers G.1X por job (cada uno es 1 DPU; el minimo permitido es 2)"
  type        = number
  default     = 2
}
