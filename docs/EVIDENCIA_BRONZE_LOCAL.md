# Evidencia de procesamiento Bronze local

Fecha: 30 de noviembre de 2026.

## Objetivo

Validar el procesamiento de los datos de Landing hacia Bronze
mediante Apache Spark, utilizando Docker como entorno local
de ejecución mientras se resuelve la restricción de AWS Glue.

## Entorno de ejecución

- Sistema operativo: Windows.
- Memoria RAM física: 7.83 GiB.
- Procesadores lógicos: 8.
- Memoria disponible en Docker: 3.74 GiB.
- Apache Spark: 3.5.4.
- Imagen Docker: apache/spark:3.5.4-python3.
- Memoria máxima del contenedor: 3 GiB.
- Memoria del controlador Spark: 2 GiB.
- Procesamiento paralelo: local[2].
- Particiones de intercambio: 8.
- Formato de salida: Apache Parquet.
- Compresión: Snappy.
- Zona horaria: UTC.

## Pruebas automatizadas

Se ejecutó el script ejecutar_pipeline_local.ps1
con el parámetro -Pruebas.

Resultado:

15 passed, 1 skipped in 18.88s

- Pruebas aprobadas: 15.
- Pruebas fallidas: 0.
- Pruebas omitidas: 1.

La prueba omitida corresponde a la conexión con
el Data Warehouse real.

## Procesamiento Bronze

Se ejecutó individualmente el job bronze.py,
sin modificar el código original y utilizando
una configuración adaptada a la memoria del equipo.

Código de salida: 0.

## Resultados por conjunto de datos

| Conjunto | Registros |
|---|---:|
| oltp/zona_comercial | 8 |
| oltp/categoria | 58 |
| oltp/marca | 400 |
| oltp/canal_venta | 4 |
| oltp/medio_pago | 7 |
| oltp/tienda | 150 |
| oltp/horario_tienda | 1246 |
| oltp/caja | 1309 |
| oltp/producto | 3465 |
| oltp/precio_producto | 64008 |
| oltp/cliente | 120011 |
| oltp/factura | 648246 |
| oltp/detalle_factura | 2360406 |
| oltp/pago_factura | 673044 |
| catalogos/divipola_geografia | 62 |
| catalogos/festivos_colombia | 72 |
| catalogos/metas_venta | 151 |
| lote_01/clientes | 2628 |
| lote_01/facturas | 40419 |
| lote_01/detalle_factura | 151280 |
| lote_01/pagos_factura | 41952 |
| lote_02/clientes | 2622 |
| lote_02/ventas | 40210 |
| Total | 4151758 |

## Validación independiente

Mediante la librería PyArrow se consultaron directamente
los metadatos de los archivos Parquet generados.

Resultados:

- Conjuntos de datos validados: 23 de 23.
- Archivos Parquet generados: 30.
- Registros almacenados: 4151758.
- Coincidencia con los conteos de Spark: 23 de 23.
- Columnas de trazabilidad presentes: 23 de 23 conjuntos.

Columnas verificadas:

- _fuente
- _lote
- _archivo
- _ingestado_en

La validación confirma los conteos y la presencia
de las columnas, pero no constituye una comparación
individual de todos los valores de origen y destino.

## Optimización del almacenamiento

| Indicador | Resultado |
|---|---:|
| Tamaño Landing (MiB) | 366.58 |
| Tamaño Bronze Parquet (MiB) | 137.87 |
| Espacio ahorrado (MiB) | 228.71 |
| Reducción porcentual | 62.39% |

La utilización de Apache Parquet y compresión Snappy
permitió reducir considerablemente el almacenamiento.

## Seguridad y control de costos

- Procesamiento realizado localmente.
- Sin ejecución de Jobs facturables en AWS Glue.
- Archivos de datos excluidos del repositorio Git.
- Lote 03 reservado para la sustentación.
- No se realizaron modificaciones de infraestructura.

## Restricción pendiente

La ejecución en AWS Glue continúa pendiente debido
a la restricción de creación de Jobs y Crawlers.

La ejecución local demuestra el funcionamiento
del código, pero no sustituye la validación
del procesamiento administrado en AWS.

## Conclusión

La etapa Bronze fue ejecutada y validada exitosamente
en el entorno local mediante Apache Spark.

Se procesaron 23 conjuntos de datos y se almacenaron
4151758 registros en 30 archivos Parquet, consiguiendo
una reducción del almacenamiento del 62.39%.

Los resultados están preparados para las siguientes
etapas de procesamiento y validación del Lakehouse.