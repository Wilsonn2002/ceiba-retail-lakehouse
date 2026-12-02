# Evidencia de consolidacion del segundo entregable - AWS V2

Fecha: 2 de diciembre de 2026.

## Infraestructura definitiva

- Cuenta AWS: 444704507024.
- Region: us-east-1.
- Perfil AWS CLI: ceiba-v2.
- Bucket: ceiba-retail-444704507024-lakehouse.
- Workgroup Athena: ceiba-retail.
- Infraestructura administrada mediante Terraform.

## Procesamiento y calidad

- Bronze, Silver y Gold ejecutados mediante AWS Glue.
- Facturas originales: 728875.
- Facturas Silver: 727721.
- Duplicados eliminados: 1154.
- Llaves duplicadas restantes: 0.
- Gold: 6 dimensiones y 3 tablas de hechos.
- Lineas de ventas: 2630521.
- Pagos: 747710.
- Metas de ventas: 3508.
- Llaves sustitutas nulas en ventas: 0.
- Ventas sin tienda asociada: 0.
- Ventas historicas: 109992260304.71 COP.
- Gold actualizado: 19 archivos Parquet, 52.7 MiB.
- Ultima ejecucion Gold: SUCCEEDED, 127 segundos.

## Glue Data Catalog y Athena

- Bronze: 23 tablas.
- Silver: 18 tablas.
- Gold: 9 tablas.
- Total: 50 tablas registradas.
- Tres crawlers ejecutados correctamente.
- Conteos, deduplicacion e integridad verificados mediante Athena.

## Data Warehouse

Neon ceiba-dw conserva el modelo estrella actualizado,
las llaves sustitutas y los agregados mensuales.
No fue necesario realizar una nueva carga.

## API REST V2

URL: https://jdq1t8jlhg.execute-api.us-east-1.amazonaws.com

Infraestructura: Lambda, API Gateway, Secrets Manager y CloudWatch.
Terraform: 15 recursos creados correctamente.

Endpoints verificados:

- GET /salud
- GET /periodos
- GET /ventas/mensuales
- GET /panel

El panel de agosto de 2026 devuelve 150 tiendas,
4 canales y 10 productos destacados.

## Dashboard

Dashboard V3 funcional en local, conectado a Neon DW,
con mapa interactivo, indicadores, rankings y filtros.

## Colaboracion

Acceso individual del colaborador a AWS V2 mediante IAM.

## Resultado

Requisitos tecnicos del segundo entregable completados.
La infraestructura anterior permanece temporalmente activa.

## Pendientes

- Retiro controlado de infraestructura AWS V1.
- Revisar limites de solicitudes de la API publica.
- Automatizacion mediante Step Functions.
- Publicacion del dashboard.
- Procesamiento en vivo del lote 3.
- Evidencia final de terraform destroy.
