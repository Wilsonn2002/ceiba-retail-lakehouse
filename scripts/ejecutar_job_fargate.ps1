<#
.SYNOPSIS
  Ejecuta un job PySpark (bronze | silver | gold) como tarea de AWS Fargate y espera el resultado.

.EXAMPLE
  .\scripts\ejecutar_job_fargate.ps1 -Job bronze
#>
param(
  [Parameter(Mandatory)][ValidateSet("bronze", "silver", "gold")][string]$Job,
  [string]$Perfil = "ceiba-v2",
  [string]$Region = "us-east-1",
  [string]$Cuenta = "444704507024"
)
$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$tf = terraform -chdir="$raiz\terraform" output -json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw "No se pudieron leer las salidas de Terraform." }
$aws = @("--profile", $Perfil, "--region", $Region)
$actual = aws sts get-caller-identity @aws --query Account --output text
if ($LASTEXITCODE -ne 0 -or $actual -ne $Cuenta) { throw "Cuenta AWS incorrecta." }
if ($tf.bucket_lakehouse.value -notlike "*-$Cuenta-lakehouse") { throw "Backend Terraform incorrecto." }
$f = $tf.fargate.value
if (-not $f) { throw "Fargate esta deshabilitado en este despliegue." }
$b = $tf.buckets.value

$orden = @($Job, "--landing-uri", "s3a://$($b.landing)", "--bronze-uri", "s3a://$($b.bronze)",
           "--silver-uri", "s3a://$($b.silver)", "--gold-uri", "s3a://$($b.gold)")
$overrides = @{ containerOverrides = @(@{ name = "spark"; command = $orden }) } | ConvertTo-Json -Depth 6 -Compress
$red = "awsvpcConfiguration={subnets=[$($f.subnets -join ',')],securityGroups=[$($f.security_group)],assignPublicIp=ENABLED}"
$archivo = New-TemporaryFile
Set-Content $archivo $overrides -Encoding ascii

Write-Host "Lanzando $Job en Fargate..." -ForegroundColor Cyan
$arn = aws ecs run-task --cluster $f.cluster --task-definition $f.task_definition --launch-type FARGATE `
  --network-configuration $red --overrides "file://$archivo" @aws --query "tasks[0].taskArn" --output text
Remove-Item $archivo -ErrorAction SilentlyContinue
if (-not $arn -or $arn -eq "None") { throw "No se pudo lanzar la tarea." }
$id = $arn.Split("/")[-1]
Write-Host "Tarea: $id (la primera descarga de la imagen tarda 1-2 minutos)"

$t0 = Get-Date
do {
  Start-Sleep 15
  $estado = aws ecs describe-tasks --cluster $f.cluster --tasks $arn @aws --query "tasks[0].lastStatus" --output text
  Write-Host ("  {0,3}s  {1}" -f [int]((Get-Date) - $t0).TotalSeconds, $estado)
  if (((Get-Date) - $t0).TotalMinutes -gt 25) { aws ecs stop-task --cluster $f.cluster --task $arn @aws | Out-Null; throw "Tiempo agotado (25 min): tarea detenida para no gastar." }
} while ($estado -ne "STOPPED")

$d = aws ecs describe-tasks --cluster $f.cluster --tasks $arn @aws --query "tasks[0].[containers[0].exitCode,stoppedReason,stopCode]" --output text
Write-Host "Resultado: $d"
Write-Host "--- Resumen del log ---" -ForegroundColor Cyan
# --output text une los eventos con tabuladores: se separan para mostrar solo las lineas utiles
$log = aws logs get-log-events --log-group-name $f.log_group --log-stream-name "spark/spark/$id" --limit 10000 @aws --query "events[].message" --output text
($log -split "`t") | Where-Object { $_ -match "^(BRONZE|SILVER|GOLD) |Traceback|^\w+(Error|Exception):" }
if ($d.Split()[0] -ne "0") { throw "El job $Job termino con error (ver logs en CloudWatch: $($f.log_group))." }
Write-Host "Job $Job terminado correctamente." -ForegroundColor Green
