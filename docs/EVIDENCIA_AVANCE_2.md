# Evidencia del segundo entregable (avance 2)

## Fecha
1 de diciembre de 2026.

## Entorno validado
- Cuenta AWS: `888513851640`.
- Región: `us-east-2`.
- Perfil AWS CLI: `ceiba`.
- Grupo de trabajo Athena: `ceiba-retail`.
- Bucket del lakehouse: `ceiba-retail-888513851640-<capa>`.
- Catálogo Glue: `ceiba_bronze`, `ceiba_silver`, `ceiba_gold`.

Las consultas se ejecutaron en modo lectura sobre Athena; no se modificó
infraestructura ni datos.

## Objetos por capa en S3

| Capa | Objetos | Tamaño |
|---|---|---|
| Landing | 23 | 384 388 348 bytes |
| Bronze | 64 | 145 212 017 bytes |
| Silver | 73 | 157 030 353 bytes |
| Gold | 53 | 56 783 605 bytes |

## Tablas registradas en Glue

- `ceiba_bronze`: 22 tablas (OLTP, catálogos y lotes 01/02).
- `ceiba_silver`: 18 tablas (incluye `reporte_calidad`).
- `ceiba_gold`: 9 tablas (6 dimensiones y 3 tablas de hechos).

## Conteos por capa verificados en Athena

| Métrica | Bronze | Silver | Gold |
|---|---:|---:|---:|
| Facturas | 728 875 | 727 721 | — |
| Líneas de detalle | 2 662 441 | 2 658 236 | 2 630 521 (`fact_ventas`) |
| Pagos | 756 721 | 755 506 | 747 710 (`fact_pagos`) |

Desglose de Bronze (cada valor es un `count(*)` en Athena):

- Facturas: 648 246 (`oltp_factura`) + 40 419 (`lote_01_facturas`) + 40 210 (`lote_02_ventas`).
- Líneas: 2 360 406 (`oltp_detalle_factura`) + 151 280 (`lote_01_detalle_factura`)
  + 150 755 (`sum(cardinality(detalle))` del JSONL del lote 02).
- Pagos: 673 044 (`oltp_pago_factura`) + 41 952 (`lote_01_pagos_factura`)
  + 41 725 (`sum(cardinality(pagos))` del lote 02).

La diferencia Bronze → Silver es la deduplicación: **1 154 facturas** y las
**4 205 líneas / 1 215 pagos** asociados a las versiones descartadas. Gold excluye
además las facturas anuladas: **27 715 líneas** y **7 796 pagos** menos que Silver.

## Consultas de validación

### 1. Conteo de facturas en Silver

```sql
SELECT COUNT(*) AS total_facturas FROM ceiba_silver.factura;
```

Resultado: **727 721**.

### 2. Llaves duplicadas en Silver

```sql
SELECT COUNT(*) AS llaves_duplicadas
FROM (
  SELECT cod_tienda, prefijo, numero
  FROM ceiba_silver.factura
  GROUP BY 1, 2, 3
  HAVING COUNT(*) > 1
);
```

Resultado: **0**.

### 3. Reporte de calidad

```sql
SELECT * FROM ceiba_silver.reporte_calidad ORDER BY regla;
```

| Regla | Filas |
|---|---:|
| cliente_entrada | 125 261 |
| cliente_municipio_invalido | 0 |
| cliente_municipio_nulo | 14 404 |
| cliente_silver | 122 367 |
| detalle_silver | 2 658 236 |
| detalle_sin_factura | 0 |
| factura_anuladas | 7 513 |
| factura_consumidor_final | 347 842 |
| factura_contingencia | 9 557 |
| factura_duplicadas_eliminadas | 1 154 |
| factura_entrada | 728 875 |
| factura_ganada_lote_01 | 40 257 |
| factura_ganada_lote_02 | 40 050 |
| factura_ganada_oltp | 647 414 |
| factura_silver | 727 721 |
| factura_sin_detalle | 0 |
| fecha_hora_nula | 0 |
| pago_silver | 755 506 |

### 4. Modelo estrella en Gold

```sql
SELECT COUNT(*) AS lineas FROM ceiba_gold.fact_ventas;
SELECT ROUND(SUM(total_linea), 2) AS total_ventas FROM ceiba_gold.fact_ventas;
SELECT COUNT(*) AS tiendas FROM ceiba_gold.dim_tienda;
```

| Consulta | Resultado |
|---|---:|
| Líneas de `fact_ventas` | 2 630 521 |
| Total vendido | 109 992 260 304,71 |
| Tiendas en `dim_tienda` | 150 |

### 5. Llaves sustitutas y grano declarado (Gold)

| Dimensión | Llave de negocio | Llave sustituta | Filas |
|---|---|---|---:|
| `dim_fecha` | `fecha` | `fecha_key` (`yyyymmdd`) | 730 |
| `dim_tienda` | `cod_tienda` | `tienda_key` | 150 |
| `dim_producto` | `sku` | `producto_key` | 3 465 |
| `dim_cliente` | tipo y número de documento | `cliente_key` | 122 368 |
| `dim_canal` | `cod_canal` | `canal_key` | 4 |
| `dim_medio_pago` | `cod_medio_pago` | `medio_pago_key` | 7 |

| Hecho | Grano | Filas |
|---|---|---:|
| `fact_ventas` | línea de factura no anulada | 2 630 521 |
| `fact_pagos` | pago de factura no anulada | 747 710 |
| `fact_meta_ventas` | tienda y mes | 3 508 |

```sql
SELECT cod_tienda, tienda_key
FROM ceiba_gold.dim_tienda
ORDER BY cod_tienda
LIMIT 3;
-- ACA001 1099607413367407798
-- ADZ001 1357758408689574670
-- AGU001 3053963760414637950

SELECT COUNT(*) AS nulos
FROM ceiba_gold.fact_ventas
WHERE tienda_key IS NULL OR producto_key IS NULL OR canal_key IS NULL;
-- 0

SELECT COUNT(*) AS huerfanas
FROM ceiba_gold.fact_ventas v
LEFT JOIN ceiba_gold.dim_tienda t ON t.tienda_key = v.tienda_key
WHERE t.tienda_key IS NULL;
-- 0
```

La conciliación del job Gold reportó: 0 ventas y 0 pagos sin dimensión, 0 llaves
sustitutas nulas, suma de líneas igual a la suma de cabeceras no anuladas
(109 992 260 304,71) y 1 meta descartada (`BOG025`, 2026-09, tienda inexistente en
la dimensión).

### 6. Modelo estrella cargado en PostgreSQL 16 y en Neon `ceiba-dw`

La carga se ensayó primero con el mismo `scripts/cargar_dw.py` y el mismo DDL contra
un PostgreSQL 16 local y después se ejecutó contra el proyecto Neon `ceiba-dw`
(base `neondb`, rama `production`, plan con límite de 1024 MB) leyendo la cadena de
Secrets Manager:

```powershell
python scripts\cargar_dw.py --desde-secreto
```

En Neon, el esquema `dw` ocupa **665 MB** y la base completa **673 MB**. El primer
intento falló con `DiskFull` porque el esquema anterior (624 MB, sin llaves
sustitutas) seguía en la base mientras la transacción construía el nuevo modelo;
se eliminó ese esquema obsoleto (`DROP SCHEMA dw CASCADE`, la base quedó en 8 MB) y
la recarga terminó con `EXIT=0`.

```text
dw.dim_fecha: 730 filas
dw.dim_tienda: 150 filas
dw.dim_producto: 3465 filas
dw.dim_cliente: 122368 filas
dw.dim_canal: 4 filas
dw.dim_medio_pago: 7 filas
dw.fact_ventas: 2630521 filas
dw.fact_pagos: 747710 filas
dw.fact_meta_ventas: 3508 filas
dw.agg_ventas_mes_tienda: 2921 filas
dw.agg_ventas_mes_canal: 80 filas
dw.agg_ventas_mes: 20 filas
ventas en fact_ventas:  109992260304.71
ventas en agregados:    109992260304.71
integridad referencial: 0 huerfanas; llaves del grano: 0 duplicadas
```

Comprobaciones adicionales sobre Neon, después de la carga:

```text
base: neondb
tamaño base: 673 MB
tamaño esquema dw: 665 MB
dim_canal: canal_key, cod_canal, nombre, es_digital
fact_ventas: tienda_key, prefijo, numero, linea, fecha_key, hora, canal_key,
             cliente_key, producto_key, cantidad, precio_unitario, descuento_linea,
             iva_linea, total_linea, es_contingencia, fuente
ventas 2026-08: 5 966 555 915,37 | 39 063 facturas | 146 558 líneas | 148 tiendas
0 ventas sin tienda/producto/cliente/fecha; 0 ventas con canal inexistente
0 pagos sin fecha/tienda/medio de pago
agregados: 2921 / 80 / 20 filas
```

Agregados mensuales (últimos tres meses):

| `anio_mes` | `venta_total` | `facturas` | `lineas` | `unidades` | `tiendas_activas` |
|---|---:|---:|---:|---:|---:|
| 2026-08 | 5 966 555 915,37 | 39 063 | 146 558 | 195 740,953 | 148 |
| 2026-07 | 6 031 208 204,64 | 39 435 | 147 649 | 196 865,955 | 147 |
| 2026-06 | 5 957 162 748,19 | 38 557 | 144 276 | 192 976,899 | 147 |

Vista de consumo `dw.v_ventas_mensuales` para 2026-08:

| `cod_tienda` | `nombre_tienda` | `venta_total` | `facturas` | `meta_venta` | `cumplimiento_pct` |
|---|---|---:|---:|---:|---:|
| BOG021 | Ceiba Hiper Las Américas | 191 753 371,47 | 1 049 | 199 500 000,00 | 96,1 |
| SOA003 | Ceiba Hiper El Prado | 190 000 971,19 | 950 | 194 800 000,00 | 97,5 |
| BOG019 | Ceiba Hiper Cedritos | 160 076 104,99 | 926 | 177 000 000,00 | 90,4 |

Contra este DW pasan las 11 pruebas de `pytest tests/test_api.py
tests/test_api_main.py -q` (incluida una consulta real a Neon) y las 8 de
`tests/test_reglas_silver.py` en Spark dentro de Docker: 19 aprobadas, 0 omitidas.
Además, `/panel` devuelve 150 tiendas, 4 canales y 10 productos para 2026-08.

### 7. Endpoint contra el DW en Neon

Con la cadena publicada en `ceiba-retail/dw-url` y el modelo cargado, el endpoint
desplegado en `https://7dx5u2m3rj.execute-api.us-east-2.amazonaws.com/` responde:

| Ruta | Resultado | Tiempo |
|---|---|---|
| `GET /salud` | `200` `{"estado": "ok"}` | 0,6 s |
| `GET /periodos` | `200` con 20 periodos (2026-08 … 2025-01) | 2,9 s |
| `GET /ventas/mensuales?anio_mes=2026-08&limite=3` | `200` (BOG021, SOA003, BOG019) | 1,3 s |
| `GET /panel?anio_mes=2026-08` | `200` con 150 tiendas, 4 canales y 10 productos | 1,1 s |
| `GET /panel?anio_mes=2026-09` | `404` periodo sin datos | — |

El primer despliegue de `/panel` devolvió `500` con `Dashboard API: UndefinedColumn`
en CloudWatch: el paquete de la Lambda todavía unía `dim_canal` por `cod_canal`,
columna que el hecho ya no tiene. Se volvió a aplicar Terraform
(`terraform apply`: `0 added, 1 changed, 0 destroyed`) para publicar el código actual
y todas las rutas quedaron en `200`.

El endpoint sirve el mismo contenido que el DW local: BOG021 encabeza 2026-08 con
191 753 371,47 y 96,1 % de cumplimiento; los canales suman 4 404 722 842,17 (tienda
física), 705 883 311,70 (web), 645 351 697,00 (app) y 210 598 064,50 (teléfono).

## Despliegue del endpoint

La infraestructura de la API se aplicó con Terraform sobre la cuenta
`888513851640` (us-east-2), en su propio estado remoto (`api/terraform.tfstate`):

```text
Apply complete! Resources: 15 added, 0 changed, 0 destroyed.

api_url         = "https://7dx5u2m3rj.execute-api.us-east-2.amazonaws.com/"
api_lambda      = "ceiba-retail-api"
api_secreto_arn = "arn:aws:secretsmanager:us-east-2:888513851640:secret:ceiba-retail/dw-url-NMAxbA"
```

Componentes creados: rol IAM, política de lectura del secreto, secreto
`ceiba-retail/dw-url`, capa `ceiba-retail-psycopg` (psycopg 3.3.9 +
typing-extensions 4.16.0), función Lambda `ceiba-retail-api` (Python 3.12,
512 MB, 30 s), API Gateway HTTP API con cuatro rutas, stage `$default` y grupo
de logs en CloudWatch.

### Verificación en vivo

| Ruta | Resultado |
|---|---|
| `GET /salud` | `200` con `{"estado": "ok"}` |
| `GET /ventas/mensuales` | `200` con las tiendas del periodo |
| `GET /periodos` | `200` con 20 periodos |
| `GET /panel` | `200` con 150 tiendas, 4 canales y 10 productos |

Los resultados y tiempos están en la sección 7. Antes de publicar la cadena, las
rutas de datos respondían `500` con `ResourceNotFoundException ... staging label:
AWSCURRENT`; después de cargar el DW, `/panel` volvió a fallar una vez con
`UndefinedColumn` porque la Lambda tenía empaquetado el código anterior, y se
corrigió con un nuevo `terraform apply`.

## Cierre de los criterios del avance 2

| Criterio | Estado |
|---|---|
| Procesamiento de los lotes 01 y 02 | Cumplido y validado en Athena |
| Estandarización Silver | Cumplido |
| Deduplicación (1 154 eliminados, 0 llaves duplicadas) | Cumplido y validado |
| Validaciones mediante Athena | Cumplido: conteos por capa (728 875 → 727 721 facturas) y 18 reglas de calidad |
| Modelo estrella con grano declarado | Cumplido y validado en Athena y en el DW |
| Llaves sustitutas en dimensiones y hechos | Cumplido: 6 dimensiones y 3 hechos; 0 nulos y 0 huérfanos |
| Carga de dimensiones y agregados en el DW | Cumplido en Neon `ceiba-dw`: 665 MB, agregados 2921/80/20 conciliados |
| Al menos un endpoint de la API | Cumplido: `/salud`, `/periodos`, `/ventas/mensuales` y `/panel` responden `200` |

## Reproducción de la carga

1. Publicar la cadena del proyecto Neon `ceiba-dw` en el secreto (una sola vez):

   ```powershell
   aws secretsmanager put-secret-value `
     --secret-id ceiba-retail/dw-url `
     --secret-string "postgresql://USUARIO:CLAVE@HOST/neondb?sslmode=require" `
     --profile ceiba --region us-east-2
   ```

2. Cargar el modelo leyendo el secreto, sin exponer la cadena:

   ```powershell
   python scripts\cargar_dw.py --desde-secreto
   ```

3. Si el proyecto ya tenía un esquema `dw` de una versión anterior, liberarlo antes de
   recargar (el plan de 1024 MB no admite dos copias del modelo):

   ```sql
   DROP SCHEMA IF EXISTS dw CASCADE;
   ```

4. Probar los endpoints en vivo (`docs/DESPLIEGUE_API.md`). La infraestructura ya
   está aplicada; si cambia el código de `lambda/api`, hay que repetir
   `terraform apply` para volver a empaquetarlo.
