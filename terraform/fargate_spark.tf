# PySpark en AWS Fargate: alternativa a los jobs de AWS Glue mientras la cuenta (plan gratuito)
# tenga denegado Glue ETL (glue:CreateJob/CreateCrawler/CreateSession -> "Account ... is denied access").
# El codigo de glue/jobs es el mismo; solo cambia el motor que lo ejecuta.
# Costo aproximado: 4 vCPU + 16 GB ~ 0,23 USD por hora de ejecucion; Bronze tarda unos minutos.

data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

resource "aws_security_group" "spark" {
  name        = "${var.prefijo}-spark"
  description = "Tareas Spark en Fargate: solo salida (sin entrada)"
  vpc_id      = data.aws_vpc.default.id

  egress {
    description = "Salida a S3, ECR y Maven"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_ecr_repository" "spark" {
  name                 = "${var.prefijo}-spark-etl"
  force_delete         = true # permite terraform destroy aunque haya imagenes
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "spark" {
  repository = aws_ecr_repository.spark.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Conservar solo las 3 imagenes mas recientes"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 3 }
      action       = { type = "expire" }
    }]
  })
}

resource "aws_cloudwatch_log_group" "spark" {
  name              = "/ecs/${var.prefijo}-spark"
  retention_in_days = 7
}

resource "aws_ecs_cluster" "spark" {
  name = "${var.prefijo}-spark"
}

# Rol de ejecucion: descargar la imagen y escribir logs
data "aws_iam_policy_document" "ecs_confianza" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.cuenta]
    }
  }
}

resource "aws_iam_role" "spark_ejecucion" {
  name               = "${var.prefijo}-spark-ejecucion"
  assume_role_policy = data.aws_iam_policy_document.ecs_confianza.json
}

resource "aws_iam_role_policy_attachment" "spark_ejecucion" {
  role       = aws_iam_role.spark_ejecucion.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# Rol de la tarea: lo que el codigo puede hacer (solo los buckets del data lake)
resource "aws_iam_role" "spark_tarea" {
  name               = "${var.prefijo}-spark-tarea"
  assume_role_policy = data.aws_iam_policy_document.ecs_confianza.json
}

data "aws_iam_policy_document" "spark_tarea" {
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

resource "aws_iam_role_policy" "spark_tarea" {
  name   = "acceso-data-lake"
  role   = aws_iam_role.spark_tarea.id
  policy = data.aws_iam_policy_document.spark_tarea.json
}

resource "aws_ecs_task_definition" "spark" {
  family                   = "${var.prefijo}-spark"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.fargate_cpu
  memory                   = var.fargate_memoria
  execution_role_arn       = aws_iam_role.spark_ejecucion.arn
  task_role_arn            = aws_iam_role.spark_tarea.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  container_definitions = jsonencode([{
    name      = "spark"
    image     = "${aws_ecr_repository.spark.repository_url}:latest"
    essential = true
    environment = [
      { name = "DRIVER_MEMORY", value = var.fargate_driver_memory }
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.spark.name
        "awslogs-region"        = var.region
        "awslogs-stream-prefix" = "spark"
      }
    }
  }])
}

output "fargate" {
  description = "Datos que usa scripts/ejecutar_job_fargate.ps1"
  value = {
    cluster         = aws_ecs_cluster.spark.name
    task_definition = aws_ecs_task_definition.spark.family
    subnets         = data.aws_subnets.default.ids
    security_group  = aws_security_group.spark.id
    log_group       = aws_cloudwatch_log_group.spark.name
    repositorio     = aws_ecr_repository.spark.repository_url
  }
}
