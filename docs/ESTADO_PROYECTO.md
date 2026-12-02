# Seguimiento del proyecto

Última actualización: 1 de diciembre de 2026.

## Progreso estimado

- Primer entregable: 97%.
- Proyecto completo: 56%.

Los porcentajes corresponden a una estimación interna del equipo.

El código de Landing, Bronze, Silver, Gold, API y prototipo
está construido y probado en local.

Actualmente, la base transaccional OLTP se encuentra restaurada
y validada en Neon, y la capa Landing está implementada
correctamente en Amazon S3.

En la cuenta AWS `888513851640` (región `us-east-2`) el lakehouse ya
tiene Bronze, Silver y Gold procesados y catalogados en AWS Glue. Las
consultas de validación en Athena se documentan en
`docs/EVIDENCIA_AVANCE_2.md`.

Verificado previamente en local: restauración del dump,
Landing, Bronze, Silver, Gold, carga del DW, endpoint
`/ventas/mensuales`, prototipo del tablero y `terraform validate`.

El modelo estrella también está cargado en el proyecto Neon `ceiba-dw`
(665 MB, agregados conciliados) y los cuatro endpoints de la API responden
`200` contra esa base.

## Primer entregable - 30 de noviembre

- [x] Análisis de requisitos.
- [x] Identificación de fuentes de datos.
- [x] Organización de archivos originales.
- [x] Instalación de herramientas.
- [x] Creación del repositorio GitHub.
- [x] Primer commit y push.
- [x] Configuración inicial de AWS.
- [x] Autenticación mediante AWS CLI.
- [x] Verificación de consultas a servicios AWS.
- [x] Creación del proyecto Neon ceiba-oltp.
- [x] Restauración de la base transaccional en Neon mediante Docker y PostgreSQL 16.
- [x] Validación de los conteos en Neon: coincidencia exacta con el LEEME del profesor.
- [x] Verificación de las 14 tablas del esquema retail.
- [x] Documentación y publicación de la evidencia de restauración en GitHub.
- [x] Configuración de alertas de presupuesto (creada con Terraform el 29-nov; cada destinatario debe confirmar la suscripción por correo).
- [ ] Infraestructura base con Terraform (aplicada parcialmente el 29-nov: estado remoto, 6 buckets operativos, rol IAM, Athena, presupuesto y 3 bases de Glue. Faltan los 3 Jobs y 3 Crawlers de Glue, bloqueados por AWS).
- [x] Verificación de los 7 buckets de Amazon S3, incluyendo el bucket del estado remoto de Terraform.
- [x] Verificación de las 3 bases de datos del catálogo Glue.
- [x] Verificación de la existencia del rol IAM ceiba-retail-glue.
- [x] Instalación y validación de dependencias Python.
- [x] Exportación de las 14 tablas OLTP desde Neon.
- [x] Conversión de los 3 catálogos Excel a CSV.
- [x] Preparación de los lotes 01 y 02.
- [x] Generación de Landing local.
- [x] Verificación de seguridad del bucket Landing: bloqueo de acceso público y cifrado AES256.
- [x] Implementación de Landing en Amazon S3.
- [x] Validación de los 23 objetos almacenados en Landing.
- [x] Documentación de la evidencia de carga de Landing.
- [x] Implementación de Bronze en AWS: ejecutado en Fargate el 30-nov (23 conjuntos, `docs/EVIDENCIA_BRONZE_AWS.md`); alternativa a Glue pendiente de aprobación del docente.
- [x] Prototipo del dashboard (`frontend/prototipo`, datos agregados reales, probado en local).
- [ ] Consolidación de las evidencias del primer entregable.
- [x] Configuración del backend remoto compartido de Terraform.
- [x] Inicialización y sincronización de Terraform.
- [x] Validación de los 31 recursos administrados y 6 fuentes de datos.
- [x] Validación del plan Terraform: 6 to add, 0 to change, 0 to destroy.
- [x] Verificación de los scripts ETL almacenados en S3.
- [x] Diagnóstico del bloqueo de AWS Glue mediante CloudTrail.
- [x] Verificación del presupuesto y créditos disponibles.
- [x] Creación de solicitud de soporte AWS.
- [ ] Resolución de la restricción de AWS Glue.
- [x] Instalación de Apache Spark 3.5.4 mediante Docker.
- [x] Ejecución de pruebas automatizadas: 15 aprobadas y 1 omitida.
- [x] Procesamiento Bronze local de 23 conjuntos de datos.
- [x] Generación de 30 archivos Parquet.
- [x] Validación de 4151758 registros mediante PyArrow.
- [x] Verificación estructural de las columnas de trazabilidad.
- [x] Reducción del almacenamiento del 62.39%.
- [ ] Despliegue del procesamiento Bronze mediante AWS Glue.

## Segundo entregable - 2 de diciembre

- [x] Procesamiento de los lotes 01 y 02 (validado en Athena: 40 257 y 40 050 facturas).
- [x] Estandarización de los datos (reglas R1 a R6 con 8 pruebas unitarias).
- [x] Deduplicación en Silver (1 154 duplicados eliminados; 727 721 facturas y 0 llaves duplicadas).
- [x] Validaciones mediante Athena (`ceiba_silver.reporte_calidad`, 18 reglas).
- [x] Modelo estrella en Gold (2 630 521 líneas por $109 992 260 304,71).
- [x] Llaves sustitutas en las seis dimensiones y en las tres tablas de hechos (tienda, producto, canal, medio de pago, cliente y fecha).
- [x] Agregados mensuales por tienda, canal y total, calculados en el DW.
- [x] Modelo estrella cargado en el segundo proyecto Neon `ceiba-dw` (665 MB; 0 huérfanos y agregados 2921/80/20 conciliados con `fact_ventas`).
- [x] Endpoints de la API desplegados y verificados en vivo: `GET /salud`, `GET /periodos`, `GET /ventas/mensuales` y `GET /panel` responden `200`.

## Sustentación final - 9 de diciembre

- [x] Segundo proyecto Neon ceiba-dw (cadena en el secreto `ceiba-retail/dw-url`; 673 MB).
- [x] Carga del modelo dimensional en Neon (`scripts/cargar_dw.py --desde-secreto`: 12 tablas, 0 huérfanos y agregados conciliados).
- [ ] API completa y documentada.
- [ ] Orquestación mediante Step Functions.
- [ ] Dashboard público.
- [ ] Procesamiento en vivo del lote 03.
- [ ] Validaciones finales.
- [ ] Evidencia de terraform destroy.

## Resultados de la restauración en Neon

Fecha de restauración: 30 de noviembre de 2026.

Archivo original:

drive/base_inicial/retail_oltp.pgdump

Configuración:

- Plataforma: Neon.
- Proyecto: ceiba-oltp.
- Base de datos: neondb.
- Motor: PostgreSQL 16.
- Esquema: retail.
- Región: AWS us-east-2 (Ohio).
- Herramientas: Docker y pg_restore.
- Conexión directa mediante SSL.
- Tamaño de la base restaurada: 623 MB.
- Número de tablas restauradas: 14.

### Validación de conteos

| Tabla | Esperado | Obtenido | Resultado |
|---|---:|---:|---|
| retail.factura | 648246 | 648246 | OK |
| retail.detalle_factura | 2360406 | 2360406 | OK |
| retail.pago_factura | 673044 | 673044 | OK |
| retail.cliente | 120011 | 120011 | OK |

Total de registros de las cuatro tablas verificadas: 3801707.

Los conteos coinciden exactamente con los valores
proporcionados en el LEEME del profesor.

Estado: COMPLETADO.

Evidencia: `docs/EVIDENCIA_RESTAURACION_NEON.md`.

## Resultados de la implementación de Landing

Fecha de implementación: 30 de noviembre de 2026.

Servicio: Amazon S3.

Región: us-east-2 (Ohio).

### Distribución de archivos

| Fuente | Formato | Archivos | Estado |
|---|---|---:|---|
| Base transaccional OLTP | CSV | 14 | OK |
| Catálogos | CSV | 3 | OK |
| Lote 01 | CSV | 4 | OK |
| Lote 02 | JSONL | 2 | OK |
| Total | CSV y JSONL | 23 | OK |

- Tamaño local: 366,58 MiB.
- Tamaño almacenado en S3: 366,6 MiB.
- Número de objetos en S3: 23.
- Bloqueo de acceso público: habilitado.
- Cifrado del lado del servidor: AES256.
- Lote 03: reservado para la sustentación final.

La cantidad de archivos y el tamaño total almacenado
en Amazon S3 coinciden con la exportación local.

Estado: COMPLETADO.

Evidencia: `docs/EVIDENCIA_CARGA_LANDING.md`.

## Estado de la infraestructura AWS

| Recurso | Cantidad verificada | Estado |
|---|---:|---|
| Buckets S3 operativos | 6 de 6 | Creado |
| Bucket de estado Terraform | 1 de 1 | Creado |
| Bases de datos Glue | 3 de 3 | Creado |
| Rol IAM de Glue | 1 de 1 | Creado |
| Glue ETL Jobs | 0 de 3 | Pendiente |
| Glue Crawlers | 0 de 3 | Pendiente |
| Objetos en Landing | 23 de 23 | Validado |

El archivo de estado remoto de Terraform fue localizado
en Amazon S3:

ceiba-retail/terraform.tfstate

Tamaño del archivo de estado: 76860 bytes.

Está pendiente inicializar y sincronizar Terraform en
el entorno local del segundo integrante.

## Punto de continuación

1. Obtener respuesta del representante de AWS.
2. Resolver la restricción de creación de Jobs y Crawlers.
3. Verificar el pipeline mediante pruebas locales.
4. Completar el procesamiento de Bronze.
5. Validar los archivos Parquet.
6. Registrar las tablas en Glue Data Catalog.
7. Realizar consultas de validación mediante Athena.
8. Verificar el prototipo del dashboard.
9. Integrar las ramas de trabajo.
10. Consolidar las evidencias del primer entregable.

## Pendientes importantes

- Confirmar la región us-east-2 con el docente.
- Determinar la causa exacta de la restricción de AWS Glue.
- Completar el despliegue de infraestructura con Terraform.
- Coordinar el acceso individual de ambos integrantes.
- Mantener sincronizado el estado compartido de Terraform.
- Confirmar las suscripciones de alertas de presupuesto.
- Verificar el consumo y los créditos disponibles en AWS.
- Revisar e integrar los Pull Requests pendientes.
- Mantener el lote 03 reservado para la sustentación.
- Respetar el presupuesto máximo de 20 USD.
- Evitar almacenar credenciales y datos originales en GitHub.
