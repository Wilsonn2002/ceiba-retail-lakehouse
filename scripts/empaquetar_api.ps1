<#
.SYNOPSIS
  Empaqueta las dependencias Python (psycopg) de la API para AWS Lambda.

.DESCRIPTION
  Genera terraform/.build/psycopg-layer.zip con el driver PostgreSQL compilado
  para Linux x86_64, que Terraform publica como capa de la Lambda.
  Prefiere Docker (reproducible); si no esta disponible, usa pip con ruedas
  manylinux2014_x86_64.

.EXAMPLE
  .\scripts\empaquetar_api.ps1
#>
$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$build = Join-Path $raiz "terraform\.build"
$capa = Join-Path $build "layer"
$zip = Join-Path $build "psycopg-layer.zip"
$req = Join-Path $raiz "lambda\api\requirements.txt"

if (-not (Test-Path $req)) { throw "No existe $req." }
New-Item -ItemType Directory -Force -Path $build | Out-Null
if (Test-Path $capa) { Remove-Item $capa -Recurse -Force }
if (Test-Path $zip) { Remove-Item $zip -Force }
New-Item -ItemType Directory -Force -Path (Join-Path $capa "python") | Out-Null

$docker = Get-Command docker -ErrorAction SilentlyContinue
$dockerOk = $false
if ($docker) {
  $anterior = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  try {
    docker info *> $null
    $dockerOk = ($LASTEXITCODE -eq 0)
  } catch {
    $dockerOk = $false
  } finally {
    $ErrorActionPreference = $anterior
  }
}
if (-not $dockerOk) {
  if ($docker) { Write-Host "Docker esta instalado pero no responde; se usara pip." -ForegroundColor Yellow }
  $docker = $null
}
if ($docker) {
  Write-Host "Construyendo la capa con Docker (linux/amd64)..." -ForegroundColor Cyan
  $anterior = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  docker run --rm --platform linux/amd64 -v "${raiz}:/work" -w /work python:3.12-slim `
    bash -lc "pip install --no-cache-dir --disable-pip-version-check --target /work/terraform/.build/layer/python -r /work/lambda/api/requirements.txt && find /work/terraform/.build/layer/python -type d -name __pycache__ -prune -exec rm -rf {} + && cd /work/terraform/.build/layer && python -m zipfile -c /work/terraform/.build/psycopg-layer.zip python"
  $codigo = $LASTEXITCODE
  $ErrorActionPreference = $anterior
  if ($codigo -ne 0) { throw "Docker fallo al construir la capa." }
} else {
  Write-Host "Docker no disponible; usando pip con ruedas manylinux..." -ForegroundColor Yellow
  $anterior = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  python -m pip install --no-cache-dir --disable-pip-version-check --target (Join-Path $capa "python") `
    --platform manylinux2014_x86_64 --implementation cp --python-version 3.12 --only-binary=:all: `
    -r $req
  $codigo = $LASTEXITCODE
  if ($codigo -eq 0) {
    Get-ChildItem (Join-Path $capa "python") -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
      Remove-Item -Recurse -Force
    Push-Location $capa
    try { python -m zipfile -c $zip python } finally { Pop-Location }
    $codigo = $LASTEXITCODE
  }
  $ErrorActionPreference = $anterior
  if ($codigo -ne 0) { throw "pip fallo al construir la capa." }
}

if (-not (Test-Path $zip)) { throw "No se genero $zip." }
Write-Host "Capa lista: $zip" -ForegroundColor Green
