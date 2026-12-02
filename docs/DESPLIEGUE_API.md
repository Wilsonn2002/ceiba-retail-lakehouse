# Despliegue de la API REST

Endpoint implementado con **AWS Lambda + API Gateway HTTP API** y conexion al
Data Warehouse de Neon (`ceiba-dw`) mediante **Secrets Manager**.

La API tiene su propia raiz de Terraform en `terraform/api/`, separada del
estado del lakehouse (bucket, Glue y Athena). Asi se puede aplicar o destruir
sin tocar la infraestructura de datos ya desplegada.

## Rutas expuestas

| Ruta | Funcion | Descripcion |
|---|---|---|
| `GET /salud` | `lambda/api/handler.py` | Verificacion de disponibilidad |
| `GET /ventas/mensuales?anio_mes=2026-08&limite=20` | `lambda/api/handler.py` | Ventas por tienda frente a la meta |
| `GET /periodos` | `lambda/api/dashboard_api.py` | Periodos con datos cargados |
| `GET /panel?anio_mes=2026-08` | `lambda/api/dashboard_api.py` | Panel del dashboard (tiendas, canales, productos) |

El handler unico de la Lambda es `main.lambda_handler`, que enruta a los dos modulos.

## Requisitos

- Terraform 1.10 o superior.
- Perfil de AWS CLI `ceiba` (cuenta `888513851640`, region `us-east-2`).
- Docker (recomendado) para construir la capa `psycopg`.
- El modelo Gold cargado en el DW de Neon (`scripts/cargar_dw.py`).

## 1. Cargar el modelo Gold en Neon DW

Sin este paso la API responde `500` porque el esquema `dw` no existe.

```powershell
# 1. Traer el modelo Gold desde S3 (si no existe datalake\gold en local)
aws s3 sync "s3://ceiba-retail-888513851640-gold/" "datalake\gold\" `
  --exclude "_SUCCESS" --profile ceiba --region us-east-2

# 2. Cargar el DW (dimensiones, hechos y agregados; valida integridad referencial)
$env:NEON_DW_URL = "postgresql://USUARIO:CLAVE@HOST/neondb?sslmode=require"
python scripts\cargar_dw.py

# Alternativa si la cadena ya esta publicada en Secrets Manager (no se ve en el chat):
python scripts\cargar_dw.py --desde-secreto
```

El script reconstruye `dw` en una sola transacción, carga las seis dimensiones
(llaves sustitutas `bigint`), las tres tablas de hechos y calcula los agregados
`agg_ventas_mes_tienda`, `agg_ventas_mes_canal` y `agg_ventas_mes`.

El proyecto `ceiba-dw` tiene un límite de 1024 MB y el esquema `dw` ocupa 665 MB,
así que no caben dos versiones a la vez. Si la base ya tiene un `dw` anterior,
ejecutar antes `DROP SCHEMA IF EXISTS dw CASCADE;` (o hacerlo con `psql`); de lo
contrario la carga falla con `DiskFull`.

## 2. Construir la capa de dependencias

```powershell
.\scripts\empaquetar_api.ps1
```

Genera `terraform/.build/psycopg-layer.zip` con `psycopg` compilado para Linux
x86_64. Terraform lo publica como capa de la Lambda.

Si no hay Docker, el script intenta `pip` con ruedas `manylinux2014_x86_64`.
La capa resultante es para Python 3.12 (`var.api_python_runtime`).

## 3. Configurar la cadena del DW

Opcion A (recomendada, el secreto no queda en el estado de Terraform):

```powershell
aws secretsmanager put-secret-value `
  --secret-id ceiba-retail/dw-url `
  --secret-string "postgresql://USUARIO:CLAVE@HOST/neondb?sslmode=require" `
  --profile ceiba --region us-east-2
```

Opcion B: definir `dw_url` en `terraform/api/terraform.tfvars` (ignorado por Git).
En ese caso Terraform crea y administra la version del secreto.

## 4. Preparar la configuracion local de Terraform

```powershell
cd terraform\api
Copy-Item backend.example.hcl backend.hcl
Copy-Item terraform.example.tfvars terraform.tfvars
```

`backend.hcl` apunta a `ceiba-retail-tfstate-888513851640` con la llave
`api/terraform.tfstate`. `terraform.tfvars` define `cuenta_aws_esperada = "888513851640"`.

## 5. Aplicar la infraestructura

```powershell
terraform init -backend-config=backend.hcl
terraform plan
terraform apply
```

Salidas relevantes:

```text
api_url         = "https://xxxxxxxxxx.execute-api.us-east-2.amazonaws.com/"
api_lambda      = "ceiba-retail-api"
api_secreto_arn = "arn:aws:secretsmanager:us-east-2:888513851640:secret:ceiba-retail/dw-url-..."
```

## 6. Verificar el endpoint

```powershell
$api = terraform output -raw api_url

Invoke-RestMethod "${api}salud"
Invoke-RestMethod "${api}ventas/mensuales?anio_mes=2026-08&limite=5"
Invoke-RestMethod "${api}periodos"
Invoke-RestMethod "${api}panel?anio_mes=2026-08"
```

Respuesta esperada de `/salud`:

```json
{"estado": "ok"}
```

Si `/salud` responde y `/ventas/mensuales` devuelve `500`, revisar en este orden:

1. Que el secreto `ceiba-retail/dw-url` tenga una version `AWSCURRENT`.
2. Que el DW tenga cargadas las tablas `dw.*` y la vista `dw.v_ventas_mensuales`.
3. Los logs de la Lambda en CloudWatch (`/aws/lambda/ceiba-retail-api`).

Si el log muestra `Dashboard API: UndefinedColumn`, el paquete de la Lambda quedo
desactualizado: `terraform apply` vuelve a comprimir `lambda/api` y publica el codigo
actual.

Estado verificado el 1 de diciembre de 2026 sobre `ceiba-dw`:

| Ruta | Resultado | Tiempo |
|---|---|---|
| `GET /salud` | `200` | 0,6 s |
| `GET /periodos` | `200`, 20 periodos | 2,9 s |
| `GET /ventas/mensuales?anio_mes=2026-08&limite=3` | `200`, BOG021 / SOA003 / BOG019 | 1,3 s |
| `GET /panel?anio_mes=2026-08` | `200`, 150 tiendas, 4 canales, 10 productos | 1,1 s |

## 7. Destruir

```powershell
cd terraform\api
terraform destroy
```

El secreto se crea con `recovery_window_in_days = 0` para que `destroy` no deje
el nombre reservado durante la ventana de recuperacion.
