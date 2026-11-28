<#
.SYNOPSIS
  Restaura retail_oltp.pgdump en Neon usando Docker (postgres:16 + pg_restore).

.DESCRIPTION
  La cadena de conexion NO se escribe en el script ni en el historial:
  se lee de la variable de entorno NEON_OLTP_URL.

  Uso (PowerShell):
    $env:NEON_OLTP_URL = Read-Host "Cadena Neon (conexion directa)"
    .\scripts\restaurar_neon.ps1

  Recomendado: usar la conexion DIRECTA de Neon (host sin "-pooler"),
  con ?sslmode=require al final.
#>
param(
  [string]$Dump = (Join-Path $PSScriptRoot "..\drive\base_inicial\retail_oltp.pgdump"),
  [int]$Jobs = 2
)

$ErrorActionPreference = "Stop"

if (-not $env:NEON_OLTP_URL) { throw "Define primero `$env:NEON_OLTP_URL." }
if ($env:NEON_OLTP_URL -notmatch "sslmode=require") { throw "La cadena debe terminar en ?sslmode=require." }
if ($env:NEON_OLTP_URL -match "-pooler") { Write-Warning "Estas usando el host 'pooler'. Para restaurar es mejor la conexion directa." }

$Dump = (Resolve-Path $Dump).Path
$Dir  = Split-Path $Dump -Parent
$File = Split-Path $Dump -Leaf

docker info *> $null
if ($LASTEXITCODE -ne 0) { throw "Docker no esta en ejecucion. Abre Docker Desktop." }

Write-Host "Restaurando $File ..." -ForegroundColor Cyan
# -e NEON_OLTP_URL (sin valor) pasa la variable al contenedor sin mostrarla en la linea de comandos
docker run --rm -e NEON_OLTP_URL -v "${Dir}:/data:ro" postgres:16 `
  sh -c "pg_restore --no-owner --no-privileges --jobs=$Jobs -d `"`$NEON_OLTP_URL`" /data/$File"

if ($LASTEXITCODE -ne 0) { throw "pg_restore termino con codigo $LASTEXITCODE. Revisa los mensajes anteriores." }
Write-Host "Restauracion terminada. Ejecuta scripts\verificar_neon.ps1 para validar los conteos." -ForegroundColor Green
