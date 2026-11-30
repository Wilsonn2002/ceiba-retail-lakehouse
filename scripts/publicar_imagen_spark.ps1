<#
.SYNOPSIS
  Construye la imagen Spark (docker/spark-etl) y la publica en Amazon ECR.
  Requisitos: sesion activa (aws login --profile ceiba), Docker abierto y terraform apply de fargate_spark.tf.
#>
param([string]$Perfil = "ceiba", [string]$Region = "us-east-2")
# "Continue": docker escribe avisos informativos en stderr y PowerShell 5.1 los trataria como errores;
# los fallos reales se detectan con $LASTEXITCODE.
$ErrorActionPreference = "Continue"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

$repo = (terraform -chdir="$raiz\terraform" output -json fargate | ConvertFrom-Json).repositorio
if (-not $repo) { throw "No hay repositorio ECR en las salidas de Terraform. Aplica fargate_spark.tf primero." }
$registro = $repo.Split("/")[0]

# El token de ECR es mas largo que lo que admite el almacen de credenciales de Windows
# ("The stub received bad data"), asi que se usa una configuracion temporal de Docker sin ese almacen.
# El token (12 h) queda solo en ese archivo temporal, que se borra al terminar.
$config = Join-Path ([IO.Path]::GetTempPath()) ("docker-ecr-" + [guid]::NewGuid())
New-Item -ItemType Directory $config | Out-Null
# Una entrada "auths" (aunque sea vacia) evita que Docker active el almacen de credenciales de Windows.
Set-Content (Join-Path $config "config.json") '{"auths":{"ejemplo.invalido":{}}}' -Encoding ascii
$anterior = $env:DOCKER_CONFIG
$env:DOCKER_CONFIG = $config
try {
  # La contrasena viaja por una tuberia de cmd: con la de PowerShell 5.1 se agrega un retorno de carro
  # y ECR responde 400 Bad Request.
  cmd /c "aws ecr get-login-password --profile $Perfil --region $Region | docker login --username AWS --password-stdin $registro"
  if ($LASTEXITCODE -ne 0) { throw "No se pudo iniciar sesion en ECR." }

  docker build -f "$raiz\docker\spark-etl\Dockerfile" -t "${repo}:latest" $raiz
  if ($LASTEXITCODE -ne 0) { throw "Fallo la construccion de la imagen." }
  docker push "${repo}:latest"
  if ($LASTEXITCODE -ne 0) { throw "Fallo la publicacion en ECR." }
}
finally {
  $env:DOCKER_CONFIG = $anterior
  Remove-Item $config -Recurse -Force -ErrorAction SilentlyContinue
}

aws ecr describe-images --repository-name ($repo.Split("/")[1]) --profile $Perfil --region $Region `
  --query "imageDetails[].[imageTags[0],imageSizeInBytes,imagePushedAt]" --output text
