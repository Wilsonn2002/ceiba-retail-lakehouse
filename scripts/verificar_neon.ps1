<#
.SYNOPSIS
  Ejecuta sql\verificacion_restauracion.sql contra Neon usando Docker (psql).
  Lee la cadena de la variable de entorno NEON_OLTP_URL.
#>
$ErrorActionPreference = "Stop"
if (-not $env:NEON_OLTP_URL) { throw "Define primero `$env:NEON_OLTP_URL." }

$Sql = (Resolve-Path (Join-Path $PSScriptRoot "..\sql\verificacion_restauracion.sql")).Path
$Dir = Split-Path $Sql -Parent
$File = Split-Path $Sql -Leaf

docker run --rm -e NEON_OLTP_URL -v "${Dir}:/sql:ro" postgres:16 `
  sh -c "psql `"`$NEON_OLTP_URL`" -v ON_ERROR_STOP=1 -f /sql/$File"
if ($LASTEXITCODE -ne 0) { throw "psql termino con codigo $LASTEXITCODE." }
