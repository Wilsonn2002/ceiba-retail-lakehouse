# Evidencia: Bronze ejecutado en AWS (Fargate)

Fecha: 30 de noviembre de 2026.

## Por qué Fargate y no AWS Glue
`glue:CreateJob`, `CreateCrawler`, `CreateWorkflow` y `CreateSession` responden
`AccessDeniedException: Account 888513851640 is denied access` en us-east-2 (la cuenta está en el plan FREE).
Las otras regiones están bloqueadas por SCP, EMR Serverless también, y Athena Spark rechaza `StartSession`.
Se abrió una solicitud de soporte a AWS. Mientras tanto, el **mismo código PySpark** (`glue/jobs/bronze.py`)
se ejecuta como tarea de AWS Fargate. **Esta alternativa requiere la aprobación del docente**, igual que
el cambio de región; el entregable literal "mediante AWS Glue" sigue pendiente de que se habilite Glue.

## Arquitectura
Landing (S3) -> tarea ECS Fargate (imagen Spark 3.5.4 + conector S3A, 4 vCPU / 16 GB) -> Bronze (S3, Parquet).
Credenciales: rol de la tarea con acceso solo a los buckets del lake; sin claves en la imagen ni en el repositorio.
Infraestructura: `terraform/fargate_spark.tf`. Imagen: `docker/spark-etl`. Ejecución: `scripts/ejecutar_job_fargate.ps1 -Job bronze`.

## Procedimiento
1. `terraform apply` dirigido a los recursos de Fargate (10 recursos: ECR, ECS, 2 roles, política, logs, grupo de seguridad).
2. `scripts/publicar_imagen_spark.ps1`: imagen publicada en ECR (1,04 GB comprimida).
3. `scripts/ejecutar_job_fargate.ps1 -Job bronze`.

Antes de subir a AWS, la misma imagen se probó en local con los 23 conjuntos de Landing (conteos idénticos).

## Resultado verificado
| Medida | Valor |
|---|---|
| Estado de la tarea | STOPPED, código de salida 0 |
| Duración | 102 s (13:46:29 a 13:48:11, hora de Colombia) |
| Costo estimado | ~0,01 USD (4 vCPU y 16 GB durante 1,7 min) |
| Conjuntos con marca `_SUCCESS` en Bronze | 23 de 23 |
| Archivos Parquet | 41 |
| Objetos / tamaño en el bucket Bronze | 64 / 138,5 MiB |
| Acceso público del bucket | bloqueado (4 de 4) |

Conteos reportados por el job (idénticos a los de Neon y a los del procesamiento local):

| Conjunto | Filas |
|---|---:|
| oltp/factura | 648 246 |
| oltp/detalle_factura | 2 360 406 |
| oltp/pago_factura | 673 044 |
| oltp/cliente | 120 011 |
| oltp/precio_producto | 64 008 |
| oltp/producto | 3 465 |
| oltp/horario_tienda | 1 246 |
| oltp/caja | 1 309 |
| oltp/marca | 400 |
| oltp/tienda | 150 |
| oltp/categoria | 58 |
| oltp/zona_comercial · canal_venta · medio_pago | 8 · 4 · 7 |
| catalogos/divipola · festivos · metas | 62 · 72 · 151 |
| lote_01/facturas · detalle · pagos · clientes | 40 419 · 151 280 · 41 952 · 2 628 |
| lote_02/ventas · clientes | 40 210 · 2 622 |

El lote 03 no se procesa (reservado para la sustentación).

## Problemas resueltos durante el despliegue
- `docker login` a ECR fallaba (`400 Bad Request`): la tubería de PowerShell 5.1 agrega un retorno de carro a la contraseña.
- Luego fallaba el almacén de credenciales de Windows (`The stub received bad data`): el token de ECR es demasiado largo.
  Se usa una configuración temporal de Docker sin ese almacén, que se borra al terminar.

## Pendientes
- Registrar las tablas en el catálogo y validarlas con Athena (los crawlers de Glue también están bloqueados;
  alternativa: definir las tablas con Terraform o `CREATE EXTERNAL TABLE`).
- Aprobación del docente para usar Fargate en lugar de Glue.
