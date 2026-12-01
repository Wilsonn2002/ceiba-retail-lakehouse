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
| Gold | 28 | 46 275 704 bytes |

## Tablas registradas en Glue

- `ceiba_bronze`: 22 tablas (OLTP, catálogos y lotes 01/02).
- `ceiba_silver`: 18 tablas (incluye `reporte_calidad`).
- `ceiba_gold`: 9 tablas (6 dimensiones y 3 tablas de hechos).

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
| `GET /ventas/mensuales` | `500` (esperado: el secreto aún no tiene valor `AWSCURRENT`) |
| `GET /periodos` | `500` (esperado: ídem) |
| `GET /panel` | `500` (esperado: ídem) |

Los logs de CloudWatch confirman que la Lambda carga `psycopg` correctamente y
que el único fallo es `ResourceNotFoundException ... staging label: AWSCURRENT`,
es decir, falta publicar la cadena del DW y cargar el modelo Gold.

## Cierre de los criterios del avance 2

| Criterio | Estado |
|---|---|
| Procesamiento de los lotes 01 y 02 | Cumplido y validado en Athena |
| Estandarización Silver | Cumplido |
| Deduplicación (1 154 eliminados, 0 llaves duplicadas) | Cumplido y validado |
| Validaciones mediante Athena | Cumplido |
| Modelo estrella en Gold | Cumplido y validado |
| Al menos un endpoint de la API | Desplegado: `GET /salud` responde 200; rutas de datos pendientes del DW |

## Pendiente para cerrar el endpoint

1. Crear o confirmar el proyecto Neon `ceiba-dw`.
2. Cargar el modelo Gold con `scripts/cargar_dw.py` usando `NEON_DW_URL`.
3. Publicar la cadena de conexión en Secrets Manager (`ceiba-retail/dw-url`).
4. Aplicar `terraform/api/` y verificar los endpoints (`docs/DESPLIEGUE_API.md`).
