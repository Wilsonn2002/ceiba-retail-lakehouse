<#
.SYNOPSIS
  Ejecuta Bronze -> Silver -> Gold en local, con Spark 3.5 en Docker (sin costo en AWS).
  Requisito: Docker Desktop abierto y datalake/landing ya generado con scripts/cargar_landing.py.

.EXAMPLE
  .\scripts\ejecutar_pipeline_local.ps1
  .\scripts\ejecutar_pipeline_local.ps1 -Pruebas
#>
param([switch]$Pruebas)
$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$imagen = "apache/spark:3.5.4-python3"

if ($Pruebas) {
  docker run --rm --user root -v "${raiz}:/work" -w /work `
    -e PYTHONPATH=/opt/spark/python:/opt/spark/python/lib/py4j-0.10.9.7-src.zip -e PYTHONDONTWRITEBYTECODE=1 `
    $imagen bash -c "pip install -q pytest && python3 -m pytest tests -q -p no:cacheprovider"
  exit $LASTEXITCODE
}

foreach ($job in "bronze", "silver", "gold") {
  Write-Host "== $job ==" -ForegroundColor Cyan
  docker run --rm --user root -v "${raiz}:/work" $imagen /opt/spark/bin/spark-submit `
    --driver-memory 5g --conf spark.ui.enabled=false --conf spark.sql.shuffle.partitions=16 `
    "/work/glue/jobs/$job.py" --lake-dir /work/datalake 2>&1 | Where-Object { "$_" -match "^(BRONZE|SILVER|GOLD)|Traceback|Error" }
  if ($LASTEXITCODE -ne 0) { throw "El job $job fallo (codigo $LASTEXITCODE)." }
}
