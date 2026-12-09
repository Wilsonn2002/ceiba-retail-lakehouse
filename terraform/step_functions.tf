# ============================================================
# AWS STEP FUNCTIONS - CEIBA RETAIL
# Orquestacion de Bronze, Silver y Gold
# ============================================================

resource "aws_iam_role" "step_functions" {
  count = var.habilitar_glue_etl ? 1 : 0

  name = "${var.prefijo}-step-functions"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Effect = "Allow"

      Principal = {
        Service = "states.amazonaws.com"
      }

      Action = "sts:AssumeRole"
    }]
  })
}

# Permisos necesarios para ejecutar y supervisar Glue

resource "aws_iam_role_policy" "step_functions_glue" {
  count = var.habilitar_glue_etl ? 1 : 0

  name = "ejecutar-pipeline-glue"
  role = aws_iam_role.step_functions[0].id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Effect = "Allow"

      Action = [
        "glue:StartJobRun",
        "glue:GetJobRun",
        "glue:GetJobRuns",
        "glue:BatchStopJobRun"
      ]

      Resource = "*"
    }]
  })
}

# Maquina de estados

resource "aws_sfn_state_machine" "pipeline_etl" {
  count = var.habilitar_glue_etl ? 1 : 0

  name     = "${var.prefijo}-pipeline-etl"
  role_arn = aws_iam_role.step_functions[0].arn

  type = "STANDARD"

  definition = jsonencode({
    Comment = "Pipeline Lakehouse Ceiba Retail"

    StartAt = "ValidarParametros"

    States = {

      ValidarParametros = {
        Type = "Choice"

        Choices = [
          {
            Variable     = "$.incluir_lote_03"
            StringEquals = "true"
            Next         = "Bronze"
          },
          {
            Variable     = "$.incluir_lote_03"
            StringEquals = "false"
            Next         = "Bronze"
          }
        ]

        Default = "ParametrosInvalidos"
      }

      ParametrosInvalidos = {
        Type  = "Fail"
        Error = "ParametroInvalido"
        Cause = "incluir_lote_03 debe ser true o false como texto"
      }

      Bronze = {
        Type     = "Task"
        Resource = "arn:aws:states:::glue:startJobRun.sync"

        Parameters = {
          JobName = aws_glue_job.etl["bronze"].name

          Arguments = {
            "--incluir-lote-03.$" = "$.incluir_lote_03"
          }
        }

        ResultPath = null
        Next       = "Silver"
      }

      Silver = {
        Type     = "Task"
        Resource = "arn:aws:states:::glue:startJobRun.sync"

        Parameters = {
          JobName = aws_glue_job.etl["silver"].name

          Arguments = {
            "--incluir-lote-03.$" = "$.incluir_lote_03"
          }
        }

        ResultPath = null
        Next       = "Gold"
      }

      Gold = {
        Type     = "Task"
        Resource = "arn:aws:states:::glue:startJobRun.sync"

        Parameters = {
          JobName = aws_glue_job.etl["gold"].name

          Arguments = {
            "--incluir-lote-03.$" = "$.incluir_lote_03"
          }
        }

        ResultPath = null
        Next       = "PipelineCompletado"
      }

      PipelineCompletado = {
        Type = "Succeed"
      }
    }
  })

  depends_on = [
    aws_iam_role_policy.step_functions_glue
  ]
}

# Salida del ARN de la maquina de estados

output "step_functions_arn" {
  description = "ARN del pipeline automatizado"

  value = try(
    aws_sfn_state_machine.pipeline_etl[0].arn,
    null
  )
}