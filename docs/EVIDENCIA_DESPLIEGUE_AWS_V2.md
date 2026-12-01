# Evidencia del despliegue AWS V2

## Fecha
1 de diciembre de 2026.

## Infraestructura
- Region: us-east-1.
- Perfil AWS CLI: ceiba-v2.
- Infraestructura administrada mediante Terraform.
- 4 recursos de bootstrap creados.
- 21 recursos principales creados.
- 0 recursos modificados.
- 0 recursos eliminados.
- Presupuesto mensual de 10 USD importado.
- Backend remoto S3 con versionado, cifrado y bloqueo.
- Un bucket principal para todas las capas del Lakehouse.
- Tres Jobs y tres Crawlers de Glue creados.
- Athena configurado.
- Fargate deshabilitado en V2.

## Capa Landing
- 14 archivos del OLTP.
- 3 archivos de catalogos.
- 4 archivos del lote de julio.
- 2 archivos del lote de agosto.
- Total: 23 archivos.
- Almacenamiento: 366.6 MiB.
- Lote de septiembre reservado para la sustentacion.

## Capa Bronze
- Motor: AWS Glue 5.0 y PySpark.
- Job: ceiba-retail-bronze.
- Workers: 2 G.1X.
- Estado: SUCCEEDED.
- Tiempo de ejecucion: 144 segundos.
- Errores reportados: ninguno.
- Conjuntos de datos: 23.
- Archivos Parquet: 41.
- Compresion: Snappy.
- Almacenamiento: 138.5 MiB.
- Reduccion aproximada: 62.22%.

## Estado del primer entregable
- [x] Base restaurada en Neon.
- [x] Terraform base aplicado.
- [x] Carga en Landing.
- [x] Procesamiento Bronze.
- [x] Prototipo del tablero.

## Observaciones
La cuenta AWS V2 permitio crear y ejecutar los trabajos
de Glue que estaban bloqueados en la cuenta anterior.

Las capas Silver y Gold se encuentran preparadas para
su ejecucion posterior en V2.

Los conteos de filas de Bronze en V2 y la ejecucion
de los Crawlers quedan pendientes de validacion.

Terraform validate fue exitoso. Las pruebas locales
de PySpark fueron interrumpidas por un error de Docker
y no se certifican como finalizadas en esta jornada.
