
# Ceiba Retail Lakehouse

![Estado](https://img.shields.io/badge/Estado-En_desarrollo-yellow)
![AWS](https://img.shields.io/badge/AWS-us--east--2-orange)
![Python](https://img.shields.io/badge/Python-PySpark-blue)
![Terraform](https://img.shields.io/badge/IaC-Terraform-purple)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-blue)
![Athena](https://img.shields.io/badge/Athena-Validado-green)

## 1. Descripción del proyecto

Proyecto final de Fundamentos de Computación Paralela y Distribuida de la Universidad de Pamplona.

Ceiba Retail Lakehouse consiste en el desarrollo de una arquitectura de datos sobre Amazon Web Services (AWS), orientada al procesamiento, transformación y análisis de información transaccional de Ceiba, una cadena ficticia de 150 tiendas distribuidas en 62 municipios de Colombia.

El sistema integra datos históricos de ventas desde enero de 2025 hasta junio de 2026, junto con lotes incrementales de julio y agosto de 2026 y catálogos externos de información geográfica, festivos y metas comerciales.

La finalidad es transformar grandes volúmenes de datos en indicadores empresariales que faciliten la toma de decisiones mediante un tablero web.

## 2. Objetivo general

Construir una arquitectura Lakehouse utilizando servicios de computación en la nube, procesamiento paralelo y distribuido e infraestructura como código, que permita integrar, limpiar, transformar y analizar información comercial mediante indicadores de negocio.

## 3. Objetivos específicos

- Restaurar la base de datos transaccional en Neon PostgreSQL.
- Implementar las capas Landing, Bronze, Silver y Gold sobre Amazon S3.
- Procesar grandes volúmenes de información mediante Apache Spark y PySpark.
- Aplicar reglas de calidad, estandarización y deduplicación.
- Construir un modelo dimensional en estrella.
- Validar la información mediante consultas SQL en Amazon Athena.
- Exponer los indicadores mediante una API REST y un tablero web.
- Automatizar el procesamiento mediante AWS Step Functions.
- Administrar la infraestructura mediante Terraform.
- Mantener el consumo de AWS dentro del presupuesto establecido de 20 USD.

## 4. Arquitectura del proyecto

```mermaid
flowchart TD
    A["Neon PostgreSQL - OLTP"] --> D["S3 - Landing"]
    B["Lotes incrementales CSV / JSONL"] --> D
    C["Catalogos externos XLSX / CSV"] --> D

    D --> E["Bronze - Parquet"]
    E --> F["Silver - Limpieza y deduplicacion"]
    F --> G["Gold - Modelo estrella"]

    E -.-> H["AWS Glue Data Catalog"]
    F -.-> H
    G -.-> H

    H --> I["Amazon Athena"]
    E -.-> I
    F -.-> I
    G -.-> I

    G --> J["Neon Data Warehouse"]
    J --> K["API Gateway + Lambda"]
    K --> L["Dashboard web"]

    M["PySpark / AWS Glue Jobs"] -.-> E
    M -.-> F
    M -.-> G

    N["AWS Step Functions"] -.-> M
    O["Terraform / IAM / AWS Budgets"] -.-> D
```

El diagrama representa la arquitectura objetivo. La implementación actual cuenta con las cuatro capas de datos en S3, consultas validadas en Athena, el modelo estrella cargado en Neon, la API desplegada y un prototipo web local. El despliegue de Glue Jobs, Crawlers y Step Functions continúa pendiente.

## 5. Tecnologías utilizadas

| Tecnología | Función |
|---|---|
| AWS | Plataforma de servicios en la nube |
| Amazon S3 | Almacenamiento del Lakehouse |
| PostgreSQL - Neon | Base transaccional y Data Warehouse |
| Apache Spark | Procesamiento paralelo y distribuido |
| PySpark | Transformaciones ETL |
| AWS Glue | Ejecución administrada de trabajos ETL |
| Glue Data Catalog | Registro de esquemas y metadatos |
| Amazon Athena | Consultas SQL sobre archivos en S3 |
| AWS Lambda | Funciones de procesamiento y API |
| API Gateway | Exposición de endpoints REST |
| AWS Step Functions | Orquestación del pipeline |
| Terraform | Infraestructura como código |
| Docker | Entornos reproducibles de ejecución |
| HTML, CSS y JavaScript | Prototipo web actual |
| Git y GitHub | Control de versiones y colaboración |

DynamoDB, Secrets Manager y Next.js forman parte de las tecnologías previstas para etapas posteriores, sujetas a la implementación definitiva.

## 6. Estructura del repositorio

```text
ceiba-retail-lakehouse/
|
|-- datalake/       Datos procesados localmente (excluidos de Git)
|-- docs/           Documentacion tecnica y evidencias
|-- drive/          Datos originales (excluidos de Git)
|-- frontend/       Prototipo del tablero web
|-- glue/           Trabajos ETL en PySpark
|-- lambda/         Funciones Lambda y API
|-- scripts/        Scripts de ejecucion y validacion
|-- sql/            Consultas y modelo dimensional
|-- step-functions/ Orquestacion del pipeline
|-- terraform/      Infraestructura como codigo
|-- tests/          Pruebas automatizadas
|-- .env.example    Variables de entorno de referencia
|-- .gitignore      Archivos excluidos del repositorio
|-- requirements-dev.txt
|-- README.md
```

## 7. Restauración de la base transaccional

La base original fue restaurada en Neon PostgreSQL mediante Docker y PostgreSQL 16, utilizando el archivo `retail_oltp.pgdump` suministrado por el docente.

Se verificaron los siguientes resultados:

| Tabla | Registros |
|---|---:|
| Factura | 648.246 |
| Detalle de factura | 2.360.406 |
| Pago de factura | 673.044 |
| Cliente | 120.011 |
| Tienda | 150 |
| Producto | 3.465 |

- Tablas restauradas: 14.
- Esquema transaccional: `retail`.
- Tamaño observado de la base: aproximadamente 623 MB.

Los conteos de las principales tablas coinciden con los valores de referencia suministrados para el proyecto.

## 8. Infraestructura AWS

La infraestructura se administra mediante Terraform y utiliza un estado remoto compartido en Amazon S3.

Región de trabajo: `us-east-2` (Ohio).

### Buckets implementados

| Bucket | Propósito |
|---|---|
| landing | Archivos originales |
| bronze | Archivos Parquet con trazabilidad |
| silver | Datos consolidados y depurados |
| gold | Modelo analítico |
| scripts | Código y librerías ETL |
| athena | Resultados de consultas |
| tfstate | Estado remoto de Terraform |

También se implementaron:

- Bloqueo de acceso público en los buckets del Lakehouse.
- Cifrado del almacenamiento.
- Roles y políticas IAM.
- Bases de datos de Glue Data Catalog.
- Grupo de trabajo de Athena.
- Presupuesto de AWS de 20 USD.
- Estado remoto compartido de Terraform.

## 9. Capas del Lakehouse

### 9.1. Landing

Conserva los archivos provenientes de las fuentes originales.

Integra:

- 14 archivos de la base transaccional.
- 3 catálogos externos convertidos de Excel a CSV.
- 4 archivos correspondientes al lote de julio de 2026.
- 2 archivos correspondientes al lote de agosto de 2026.

El lote de septiembre se reserva para la sustentación final.

### 9.2. Bronze

Convierte los datos originales al formato columnar Parquet con compresión Snappy.

Se incorporan columnas de trazabilidad:

- `_fuente`
- `_lote`
- `_archivo`
- `_ingestado_en`

La ejecución local mediante Apache Spark produjo:

| Indicador | Resultado |
|---|---:|
| Conjuntos de datos | 23 |
| Registros procesados | 4.151.758 |
| Archivos Parquet locales | 30 |
| Tamaño de Landing local | 366,58 MiB |
| Tamaño de Bronze local | 137,87 MiB |
| Reducción de almacenamiento | 62,39 % |

### 9.3. Silver

Integra las fuentes históricas e incrementales y aplica reglas de calidad, deduplicación, normalización y consistencia.

La llave de negocio utilizada para identificar facturas es:

`cod_tienda + prefijo + numero`

Resultados confirmados mediante Athena:

| Indicador | Registros |
|---|---:|
| Facturas de entrada | 728.875 |
| Facturas consolidadas | 727.721 |
| Facturas duplicadas eliminadas | 1.154 |
| Llaves de factura duplicadas restantes | 0 |
| Facturas anuladas | 7.513 |
| Facturas en contingencia | 9.557 |
| Facturas de consumidor final | 347.842 |
| Detalles consolidados | 2.658.236 |
| Pagos consolidados | 755.506 |
| Clientes de entrada | 125.261 |
| Clientes consolidados | 122.367 |
| Clientes con municipio nulo | 14.404 |
| Clientes con municipio inválido | 0 |
| Facturas con fecha y hora nulas | 0 |
| Detalles sin factura | 0 |
| Facturas sin detalle | 0 |

Los valores nulos de municipio se mantienen identificados como parte del control de calidad.

### 9.4. Gold

Organiza la información mediante un modelo dimensional orientado al análisis empresarial.

Dimensiones:

- `dim_fecha`
- `dim_tienda`
- `dim_producto`
- `dim_cliente`
- `dim_canal`
- `dim_medio_pago`

Tablas de hechos:

- `fact_ventas`
- `fact_pagos`
- `fact_meta_ventas`

La tabla `fact_ventas` representa líneas individuales de venta.

Grano declarado:

- `fact_ventas`: una fila por línea de factura no anulada.
- `fact_pagos`: una fila por pago de factura no anulada.
- `fact_meta_ventas`: una fila por tienda y mes.

Llaves sustitutas: cada dimensión expone una llave `bigint` (`tienda_key`,
`producto_key`, `canal_key`, `medio_pago_key`, `cliente_key`) generada con
`xxhash64` de la llave de negocio; `fecha_key` es una llave inteligente con
formato `yyyymmdd`. Los hechos referencian esas llaves y conservan las llaves de
negocio para trazabilidad. El Data Warehouse de Neon reconstruye el mismo
modelo con integridad referencial y agrega `agg_ventas_mes_tienda`,
`agg_ventas_mes_canal` y `agg_ventas_mes`.

Resultados confirmados mediante Athena:

| Indicador | Resultado |
|---|---:|
| Líneas de ventas | 2.630.521 |
| Tiendas | 150 |
| Total monetario de ventas (COP) | $109.992.260.304,71 |

El modelo se carga en el segundo proyecto de Neon (Data Warehouse) con:

```powershell
aws s3 sync "s3://ceiba-retail-888513851640-gold/" "datalake\gold\" `
  --exclude "_SUCCESS" --profile ceiba --region us-east-2
python scripts\cargar_dw.py --desde-secreto
```

`--desde-secreto` lee la cadena desde Secrets Manager (`ceiba-retail/dw-url`), de
modo que no se escribe en el repositorio ni en el chat. La carga valida
integridad referencial y concilia los agregados. Carga ejecutada el 1 de diciembre:
12 tablas, 665 MB, 0 huérfanos y $109.992.260.304,71 tanto en `fact_ventas` como en
`agg_ventas_mes`.

## 10. Almacenamiento actual en Amazon S3

Verificación realizada el 1 de diciembre de 2026 (Gold regenerado con llaves sustitutas).

| Capa | Objetos | Tamaño |
|---|---:|---:|
| Landing | 23 | 366,6 MiB |
| Bronze | 64 | 138,5 MiB |
| Silver | 73 | 149,8 MiB |
| Gold | 53 | 54,2 MiB |
| Total | 213 | 709,1 MiB |

Los objetos incluyen archivos Parquet y marcadores de escritura `_SUCCESS`, según corresponda.

Las cuatro capas contienen información en AWS. Los conteos de objetos pueden variar entre ejecuciones debido al particionamiento de Spark.

## 11. Validaciones en Amazon Athena

Se utiliza el grupo de trabajo `ceiba-retail`, configurado con Athena Engine Version 3 y un límite de 1 GiB de datos escaneados por consulta.

### Validación de las tablas originales

```sql
SELECT COUNT(*) AS total_facturas
FROM ceiba_bronze.oltp_factura;
```

Resultado: 648.246 facturas.

```sql
SELECT COUNT(*) AS total_detalles
FROM ceiba_bronze.oltp_detalle_factura;
```

Resultado: 2.360.406 detalles.

```sql
SELECT COUNT(*) AS total_clientes
FROM ceiba_bronze.oltp_cliente;
```

Resultado: 120.011 clientes.

```sql
SELECT COUNT(*) AS total_tiendas
FROM ceiba_bronze.oltp_tienda;
```

Resultado: 150 tiendas.

### Validación de duplicados

```sql
SELECT cod_tienda, prefijo, numero,
       COUNT(*) AS repeticiones
FROM ceiba_silver.factura
GROUP BY cod_tienda, prefijo, numero
HAVING COUNT(*) > 1;
```

Resultado: 0 filas.

### Reporte de calidad

```sql
SELECT *
FROM ceiba_silver.reporte_calidad;
```

### Ventas consolidadas

```sql
SELECT SUM(total_linea) AS total_ventas
FROM ceiba_gold.fact_ventas;
```

Resultado: 109.992.260.304,71 COP.

### Ranking de tiendas

```sql
SELECT cod_tienda,
       SUM(total_linea) AS total_ventas
FROM ceiba_gold.fact_ventas
GROUP BY cod_tienda
ORDER BY total_ventas DESC
LIMIT 10;
```

### Ranking de productos

```sql
SELECT sku,
       SUM(cantidad) AS unidades_vendidas,
       SUM(total_linea) AS total_ventas
FROM ceiba_gold.fact_ventas
GROUP BY sku
ORDER BY total_ventas DESC
LIMIT 10;
```

### Llaves sustitutas del modelo estrella

```sql
SELECT cod_tienda, tienda_key
FROM ceiba_gold.dim_tienda
ORDER BY cod_tienda
LIMIT 5;
```

Resultado: 150 llaves sustitutas distintas para 150 tiendas, 0 claves nulas en
`fact_ventas` y 0 huérfanos al unir por `tienda_key` y `producto_key`.

## 12. Prototipo del tablero web

El prototipo se encuentra en:

```text
frontend/prototipo/
|-- index.html
|-- datos_ejemplo.json
```

Actualmente utiliza información agregada mediante un archivo JSON local.

Funcionalidades verificadas:

- Indicadores principales de ventas.
- Gráfica histórica de ventas mensuales.
- Ventas del último mes.
- Cantidad de facturas del último mes.
- Cumplimiento de metas comerciales.
- Visualización de tiendas.
- Distribución de ventas por canal.

### Indicadores del prototipo

| Indicador | Resultado mostrado |
|---|---:|
| Ventas totales del periodo | $109.992 millones COP |
| Ventas de agosto de 2026 | $5.967 millones COP |
| Facturas de agosto de 2026 | 39.063 |
| Cumplimiento de metas de agosto | 94,5 % |

El total de ventas mostrado coincide, por redondeo, con el resultado obtenido en Amazon Athena.

### Ejecutar el prototipo

Requisitos:

- Python instalado.
- Navegador web.

Desde la raíz del repositorio:

```powershell
cd .\frontend\prototipo
python -m http.server 8080 --bind 127.0.0.1
```

Abrir en el navegador:

http://localhost:8080

Para detener el servidor, utilizar `Ctrl + C` en la terminal.

El prototipo no requiere instalar dependencias de Node.js. La integración directa con la API y la publicación del tablero definitivo están pendientes.

## 13. API REST

La API se implementa con AWS Lambda y API Gateway HTTP API. La infraestructura
está definida en `terraform/api/` y la guía de despliegue en `docs/DESPLIEGUE_API.md`.

Rutas implementadas:

```text
GET /salud
GET /ventas/mensuales?anio_mes=2026-08&limite=20
GET /periodos
GET /panel?anio_mes=2026-08
```

La cadena de conexión del Data Warehouse se lee de AWS Secrets Manager
(`ceiba-retail/dw-url`), nunca del código. La Lambda usa la capa `psycopg`
generada con `scripts/empaquetar_api.ps1`.

El modelo estrella está cargado en el proyecto Neon `ceiba-dw` (665 MB, 0 huérfanos,
agregados conciliados) y las cuatro rutas responden `200` en
`https://7dx5u2m3rj.execute-api.us-east-2.amazonaws.com/`.

## 14. Pruebas automatizadas

La ejecución de pruebas registró **19 aprobadas y 0 omitidas**: 11 de la API contra el
DW de Neon (`pytest tests/test_api.py tests/test_api_main.py`, con `DW_URL` apuntando
al secreto) y 8 de las reglas de Silver en Spark 3.5.4 dentro de Docker.

Las pruebas cubren componentes del procesamiento y validaciones implementadas.

## 15. Computación paralela y distribuida

Apache Spark permite dividir el procesamiento de grandes volúmenes de datos en tareas que pueden ejecutarse simultáneamente.

Durante las pruebas locales se utilizó Spark mediante Docker con dos hilos de ejecución (`local[2]`).

Esta ejecución permitió validar los trabajos ETL antes de desplegarlos en servicios administrados de AWS.

La ejecución local demuestra procesamiento paralelo. La ejecución distribuida administrada mediante AWS Glue continúa pendiente de habilitación.

## 16. Incidencias técnicas y contingencia

Durante el despliegue de AWS Glue se presentaron errores `AccessDeniedException` al intentar crear Jobs y Crawlers.

Se realizaron las siguientes verificaciones:

- Permisos administrativos IAM.
- Ausencia de Permissions Boundary en el rol.
- Renovación de credenciales AWS CLI.
- Actualización de la cuenta al plan de pago.
- Simulación de permisos para la región `us-east-2`.
- Pruebas de creación de recursos mediante Terraform.

Aunque la simulación regional permite las operaciones evaluadas, la creación real del Crawler continuó siendo denegada.

Se abrió un caso con AWS Support para investigar el origen de la restricción.

Como contingencia se validó el procesamiento mediante Apache Spark y se comprobó la disponibilidad de las capas en Amazon S3 mediante Amazon Athena.

Actualmente no existen Jobs ni Crawlers registrados en AWS Glue. El mecanismo exacto utilizado para completar el procesamiento y la catalogación compartida debe quedar consolidado en la documentación del equipo.

Esta alternativa no representa el cumplimiento definitivo del requisito de ejecución administrada mediante AWS Glue.

## 17. Seguridad y control de costos

- Las credenciales no se almacenan en el repositorio público.
- Los datos originales y los archivos procesados se excluyen de Git.
- Se utiliza IAM para administrar los permisos.
- Los buckets del Lakehouse cuentan con bloqueo de acceso público.
- Se utiliza cifrado de almacenamiento.
- El estado remoto de Terraform se comparte de forma controlada.
- El presupuesto establecido para AWS es de 20 USD.
- Se configuró un límite mensual de gasto de 20 USD.
- Se activaron los tres controles preventivos disponibles.

Última revisión de facturación posterior a la actualización del plan:

- Créditos disponibles reportados: 120 USD.
- Importe a pagar reportado: 0 USD.

Los valores de facturación corresponden a una consulta puntual y pueden cambiar con el consumo posterior.

## 18. Estado del proyecto

### Componentes implementados y verificados

- [x] Análisis de requisitos.
- [x] Configuración del entorno.
- [x] Restauración OLTP en Neon.
- [x] Validación de registros originales.
- [x] Infraestructura base de almacenamiento y seguridad.
- [x] Estado remoto de Terraform.
- [x] Carga de Landing en S3.
- [x] Procesamiento Bronze local.
- [x] Disponibilidad de Bronze en S3.
- [x] Disponibilidad de Silver en S3.
- [x] Validación de deduplicación en Athena.
- [x] Disponibilidad del modelo Gold en S3.
- [x] Modelo estrella con grano declarado y llaves sustitutas.
- [x] Agregados mensuales por tienda, canal y total.
- [x] Registro de tablas en Glue Data Catalog.
- [x] Consultas SQL mediante Amazon Athena.
- [x] Reporte de calidad.
- [x] Indicadores empresariales.
- [x] Prototipo web local.
- [x] Código del primer endpoint REST.
- [x] Configuración del presupuesto.
- [x] Carga del modelo estrella y los agregados en Neon Data Warehouse.
- [x] API REST desplegada y validada (`/salud`, `/periodos`, `/ventas/mensuales`, `/panel`).

### Componentes pendientes

- [ ] Creación y ejecución administrada de Glue Jobs.
- [ ] Creación y ejecución de Glue Crawlers.
- [ ] Validación definitiva de todas las tablas catalogadas.
- [ ] Integración del tablero con la API.
- [ ] Orquestación mediante AWS Step Functions.
- [ ] Implementación de filtros y mapa geográfico.
- [ ] Publicación del tablero web.
- [ ] Procesamiento en vivo del lote de septiembre.
- [ ] Validación final del presupuesto.
- [ ] Evidencia de terraform destroy.

## 19. Cronograma académico

| Entregable | Fecha | Alcance |
|---|---|---|
| Primer avance | 30/11/2026 | Neon, Terraform base, Landing, Bronze y prototipo |
| Segundo avance | 02/12/2026 | Silver, Gold y endpoint de la API |
| Sustentación final | 09/12/2026 | Pipeline completo, tablero público y lote incremental en vivo |

## 20. Documentación técnica

Las evidencias y decisiones de implementación se encuentran en la carpeta `docs/`.

Documentos principales:

- `ESTADO_PROYECTO.md`
- `DECISIONES_TECNICAS.md`
- `EVIDENCIA_RESTAURACION_NEON.md`
- `EVIDENCIA_CARGA_LANDING.md`
- `EVIDENCIA_TERRAFORM.md`
- `EVIDENCIA_BRONZE_LOCAL.md`
- `TERRAFORM_ESTADO_COMPARTIDO.md`

## 21. Información académica

**Universidad de Pamplona**

Programa: Ingeniería de Sistemas.

Asignatura: Fundamentos de Computación Paralela y Distribuida.

Docente: Juan Alejandro Carrillo Jaimes.

Proyecto: Ceiba Retail Lakehouse.

Año: 2026.

## 22. Repositorio

https://github.com/Wilsonn2002/ceiba-retail-lakehouse

Proyecto académico desarrollado colaborativamente mediante Git, ramas de trabajo, commits individuales y Pull Requests.

---

Última actualización: 30 de noviembre de 2026.

---

## Actualizacion AWS V2 - 1 de diciembre de 2026

La infraestructura vigente utiliza AWS en us-east-1,
con un unico bucket Lakehouse organizado mediante prefijos
landing, bronze, silver, gold, scripts, athena y temporary.

El estado de Terraform se conserva en un bucket independiente.

- Terraform: 21 recursos principales desplegados.
- Landing: 23 archivos, 366.6 MiB.
- Bronze: 41 archivos Parquet, 138.5 MiB.
- AWS Glue Bronze: SUCCEEDED en 144 segundos.
- Reduccion de almacenamiento: 62.22%.
- Primer entregable: componentes tecnicos completados.

Las referencias anteriores a la infraestructura V1
se conservan como historial del proyecto.

[Evidencia del despliegue V2](docs/EVIDENCIA_DESPLIEGUE_AWS_V2.md)


> **Actualizacion del 2 de diciembre de 2026:** La infraestructura
> principal se consolido en AWS V2 (us-east-1).
> API oficial: https://jdq1t8jlhg.execute-api.us-east-1.amazonaws.com
> Consultar [evidencias V2](docs/EVIDENCIA_AVANCE_2_V2.md).
> Las referencias anteriores a AWS V1 son historicas.

