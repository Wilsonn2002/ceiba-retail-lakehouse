# Evidencia de implementación de la capa Landing

Fecha: 30 de noviembre de 2026.

## Configuración

- Proyecto: Ceiba Retail Lakehouse.
- Servicio: Amazon S3.
- Región: us-east-2 (Ohio).
- Fuente transaccional: Neon PostgreSQL 16.
- Herramientas: Python 3.14.5 y AWS CLI.

## Procedimiento

1. Creación del entorno virtual de Python.
2. Instalación y validación de las dependencias.
3. Exportación de las 14 tablas OLTP desde Neon.
4. Conversión de los tres catálogos Excel a CSV.
5. Incorporación de los lotes 01 y 02.
6. Verificación de seguridad del bucket S3.
7. Simulación de transferencia mediante dryrun.
8. Sincronización de los archivos con Amazon S3.
9. Verificación del número de objetos y tamaño total.

## Resultados

| Fuente | Archivos | Resultado |
|---|---:|---|
| OLTP | 14 | OK |
| Catalogos | 3 | OK |
| Lote 01 | 4 | OK |
| Lote 02 | 2 | OK |
| Total | 23 | OK |

- Tamaño local: 366,58 MiB.
- Tamaño en Amazon S3: 366,6 MiB.
- Lote 03: reservado para la sustentación final.

## Seguridad

- Bloqueo de acceso público habilitado.
- Cifrado del lado del servidor AES256.
- Sin política pública de bucket.
- Datos locales excluidos del repositorio mediante .gitignore.
- Credenciales administradas mediante variables de entorno.

## Conclusión

La capa Landing se encuentra implementada en Amazon S3.
Las fuentes fueron incorporadas sin aplicar transformaciones
de negocio y están disponibles para el procesamiento Bronze.

La cantidad de archivos y el tamaño total coinciden con
la exportación local.

## Pendientes

- Creación y ejecución del Job Bronze de AWS Glue.
- Registro de tablas mediante Glue Data Catalog.
- Validación de resultados mediante Amazon Athena.