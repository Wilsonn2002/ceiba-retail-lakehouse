<#
.SYNOPSIS
  Construye la imagen Spark (docker/spark-etl) y la publica en Amazon ECR.
  Requisitos: sesion activa (aws login --profile ceiba), Docker abierto y terraform apply de fargate_spark.tf.
#>
param([string]$Perfil = "ceiba", [string]$Region = "us-east-2")
$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

$repo = (terraform -chdir="$raiz\terraform" output -json fargate | ConvertFrom-Json).repositorio
if (-not $repo) { throw "No hay repositorio ECR en las salidas de Terraform. Aplica fargate_spark.tf primero." }
$registro = $repo.Split("/")[0]

# la contrasena viaja por la tuberia, no queda en la linea de comandos
aws ecr get-login-password --profile $Perfil --region $Region | docker login --username AWS --password-stdin $registro
if ($LASTEXITCODE -ne 0) { throw "No se pudo iniciar sesion en ECR." }

docker build -f "$raiz\docker\spark-etl\Dockerfile" -t "${repo}:latest" $raiz
if ($LASTEXITCODE -ne 0) { throw "Fallo la construccion de la imagen." }
docker push "${repo}:latest"
if ($LASTEXITCODE -ne 0) { throw "Fallo la publicacion en ECR." }

aws ecr describe-images --repository-name ($repo.Split("/")[1]) --profile $Perfil --region $Region `
  --query "imageDetails[].[imageTags[0],imageSizeInBytes,imagePushedAt]" --output text
