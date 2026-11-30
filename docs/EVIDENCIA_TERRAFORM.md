# Evidencia de sincronización y auditoría de Terraform

Fecha: 30 de noviembre de 2026.

## Configuración

- Proyecto: Ceiba Retail Lakehouse.
- Región: us-east-2 (Ohio).
- Perfil AWS CLI: ceiba.
- Backend remoto: Amazon S3.
- Bloqueo del estado compartido: habilitado.
- Cifrado del estado: habilitado.
- Terraform: versión 1.17.2.
- Proveedor AWS: versión 6.74.0.
- Proveedor Archive: versión 2.8.1.

## Procedimiento

1. Configuración del backend remoto compartido.
2. Configuración de las variables locales.
3. Verificación de exclusión de archivos mediante .gitignore.
4. Inicialización de Terraform.
5. Validación del código de infraestructura.
6. Consulta de los recursos registrados en el estado remoto.
7. Ejecución del plan de infraestructura.
8. Corrección de los correos de alertas presupuestarias.
9. Validación definitiva del plan.
10. Verificación de los scripts ETL almacenados en S3.

## Estado remoto

El estado compartido contiene 37 entradas:

- 31 recursos administrados.
- 6 fuentes de datos de Terraform.

| Componente | Cantidad |
|---|---:|
| Buckets S3 operativos | 6 |
| Configuraciones de acceso público | 6 |
| Configuraciones de cifrado | 6 |
| Configuración de ciclo de vida | 1 |
| Bases de datos Glue | 3 |
| Recursos IAM | 3 |
| Workgroup Athena | 1 |
| Presupuesto AWS | 1 |
| Scripts ETL | 3 |
| Librería ETL | 1 |
| Fuentes de datos Terraform | 6 |
| Total | 37 |

## Validación definitiva

Terraform validate:

Success! The configuration is valid.

Terraform plan:

Plan: 6 to add, 0 to change, 0 to destroy.

Los seis recursos pendientes corresponden a tres Jobs
y tres Crawlers de AWS Glue.

No se requieren modificaciones ni eliminaciones de
los recursos existentes según el plan generado.

## Scripts ETL almacenados en Amazon S3

| Archivo | Tamaño en bytes |
|---|---:|
| jobs/bronze.py | 2143 |
| jobs/silver.py | 12588 |
| jobs/gold.py | 7663 |
| libs/ceiba_etl.zip | 2387 |
| Total | 24781 |

## Restricción de AWS Glue

Mediante CloudTrail se verificaron ocho intentos
fallidos de creación de Jobs y Crawlers.

Error identificado:

AccessDenied: Account is denied access.

La causa específica de la restricción todavía está
pendiente de confirmación por parte de AWS Support.

Se creó una solicitud de soporte para determinar
si la restricción está relacionada con el plan gratuito.

## Control financiero

Valores reportados al 30 de noviembre de 2026:

- Plan AWS: gratuito.
- Créditos promocionales disponibles: 119.99 USD.
- Costos reportados: 0.00 USD.
- Presupuesto configurado: 20 USD.

Los datos de facturación pueden presentar retrasos
en su actualización.

## Seguridad

- Estado de Terraform excluido de GitHub.
- Variables locales excluidas de GitHub.
- Configuración del backend excluida de GitHub.
- Bloqueo del estado compartido habilitado.
- Coordinación entre integrantes antes de aplicar cambios.

## Conclusión

La infraestructura compartida fue inicializada,
sincronizada y auditada correctamente desde el
entorno local del segundo integrante.

El código de Terraform es válido y el plan definitivo
no propone modificar ni destruir recursos existentes.

Se mantiene pendiente la creación de los Jobs y
Crawlers de AWS Glue.

No se ejecutó terraform apply durante esta auditoría.