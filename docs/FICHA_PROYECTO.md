# Ceiba Retail Lakehouse: del dato transaccional al tablero de KPIs en AWS

## Descripción

Ceiba es una cadena ficticia de supermercados colombiana con 150 tiendas, que vende por cuatro canales
(tienda física, comercio electrónico, aplicación móvil y domicilio). Su operación se registra en una base
transaccional PostgreSQL que contiene 648 246 facturas, 2 360 406 líneas de detalle, 673 044 pagos y
120 011 clientes entre enero de 2025 y junio de 2026. Cada mes llegan además lotes de archivos con ventas y
clientes nuevos o modificados, en formatos distintos (CSV, JSON Lines y un CSV regional con separador y decimales
diferentes).

El proyecto construye una arquitectura Lakehouse en AWS con la organización por capas Landing, Bronze, Silver y Gold.
Los datos se ingieren desde la base transaccional alojada en Neon y desde los lotes mensuales; se transforman con
PySpark (AWS Glue); se modelan en estrella; se cargan en un Data Warehouse en un segundo proyecto de Neon; se exponen
mediante una API REST (AWS Lambda y API Gateway); y se presentan en un tablero web público con indicadores de ventas
frente a las metas. El flujo se orquesta con AWS Step Functions y toda la infraestructura se define como código con
Terraform, con estado compartido entre los dos integrantes del equipo y un presupuesto máximo de 20 USD.

## Problemática

Una cadena de retail genera grandes volúmenes de datos transaccionales, pero la gerencia no puede consultarlos
directamente: están repartidos entre la base operativa y archivos mensuales que llegan sin limpiar. Los lotes
traen formatos diferentes entre sí, facturas duplicadas, registros que ya existían en la base, cambios de estado
(por ejemplo, facturas anuladas después de emitidas), datos que llegan tarde y clientes con campos incompletos.
Analizar las ventas directamente sobre la base operativa degrada el sistema transaccional, y consolidar los archivos
a mano es lento, difícil de repetir y propenso a errores, por lo que los indicadores (venta por tienda, canal y
región, cumplimiento de metas, medios de pago) no son confiables ni están disponibles de forma oportuna.

Se necesita una plataforma analítica reproducible que unifique las fuentes, aplique reglas de calidad documentadas,
conserve los datos originales para auditoría, procese los lotes nuevos de forma automática y entregue los indicadores
a los usuarios de negocio, controlando el costo de la infraestructura en la nube.

## Objetivo general

Diseñar e implementar un Lakehouse en AWS que integre la base transaccional de Ceiba y sus lotes mensuales de ventas
y clientes, aplique reglas de calidad sobre capas Landing, Bronze, Silver y Gold con procesamiento distribuido en
PySpark, y publique un modelo dimensional mediante una API y un tablero web de KPIs, desplegado como infraestructura
como código y dentro del presupuesto autorizado.

## Objetivos específicos

- Restaurar la base transaccional del curso en PostgreSQL (Neon) y verificar su integridad comparando los conteos de
  las tablas principales con los valores esperados.

- Definir y desplegar con Terraform la infraestructura base en AWS (almacenamiento S3 por capas, catálogo de datos,
  roles de mínimo privilegio, Athena y alertas de presupuesto), con estado remoto compartido y cifrado, y sin
  publicar credenciales ni datos originales en el repositorio.

- Implementar la capa Landing, con una copia fiel de las fuentes, y la capa Bronze mediante AWS Glue y PySpark,
  conservando los datos originales y agregando columnas de trazabilidad (fuente, lote, archivo y fecha de ingesta).

- Construir la capa Silver que estandarice formatos y zonas horarias entre fuentes, elimine duplicados conservando la
  versión más reciente de cada registro, trate facturas anuladas, contingencias y consumidores finales, y valide los
  municipios contra el catálogo DIVIPOLA, documentando cada regla y su efecto en los datos.

- Modelar la capa Gold como un esquema en estrella (hechos de ventas, pagos y metas; dimensiones de fecha, tienda,
  producto, cliente, canal y medio de pago) y conciliar sus totales contra la capa Silver.

- Cargar el modelo en un Data Warehouse en un segundo proyecto de Neon y exponer los indicadores mediante una API REST
  documentada con AWS Lambda y API Gateway.

- Desarrollar y publicar un tablero web con indicadores de ventas por periodo, tienda, canal y región, y su
  cumplimiento frente a las metas mensuales.

- Orquestar el pipeline completo con AWS Step Functions y demostrar el procesamiento en vivo del lote regional de
  septiembre, reservado para la sustentación, con documentación técnica, evidencias del proceso y la destrucción de
  la infraestructura con `terraform destroy`.
