# Decisiones técnicas y evidencias

Actualizado: 28 de noviembre de 2026.

> Los dos PDF oficiales del profesor no estaban disponibles al construir esta primera versión. Las decisiones
> siguientes salen del LEEME de los datos y del README del repositorio; deben contrastarse con los PDF
> (nombres de recursos, capas exigidas, formato de entregables) antes de la entrega.

## 1. Región operativa: us-east-2 (Ohio)
La arquitectura propone us-east-1, pero un SCP deniega explícitamente AWS Glue allí. Las mismas consultas
funcionan en us-east-2. Neon también se creó en us-east-2 para mantener baja la latencia.
**Pendiente:** confirmar la aceptación del cambio con el docente (por escrito) y adjuntar la respuesta.

## 2. Verificación local sin costo
Todo el flujo se probó en el equipo, con la base restaurada en un PostgreSQL 16 desechable (Docker) y Spark 3.5.4
en Docker. Esto valida el código; **no** reemplaza el despliegue en AWS/Neon.

| Paso | Comando | Resultado verificado |
|---|---|---|
| Restauración (`pg_restore`, mismo comando del LEEME) | `scripts/restaurar_neon.ps1` | 14 tablas; factura 648 246, detalle 2 360 406, pago 673 044, cliente 120 011 (coinciden); 624 MB |
| Landing | `scripts/cargar_landing.py` | 14 tablas OLTP + 3 catálogos + lotes 01 y 02 |
| Bronze / Silver / Gold | `scripts/ejecutar_pipeline_local.ps1` | ver sección 4 |
| Pruebas unitarias de reglas | `ejecutar_pipeline_local.ps1 -Pruebas` | 8 pasan (Spark) |
| API | `pytest tests/test_api.py tests/test_api_main.py` | 11 pasan, incluida una consulta real al DW de Neon |

## 3. Reglas de calidad (Silver)
Implementadas en `glue/ceiba_etl/silver_rules.py`:
- **R1** Una fila por llave de negocio; gana el mayor `updated_at`; en empate, la fuente más reciente (lote_02 > lote_01 > oltp).
- **R2** Detalle y pagos se toman de la fuente de la versión ganadora de la factura.
- **R3** Documentos: tipo en mayúsculas y sin espacios sobrantes; vacío = nulo.
- **R4** `cufe` vacío = contingencia; cliente vacío = consumidor final (`cliente_key = 0`).
- **R5** Facturas anuladas (`estado = A`) se conservan en Silver y se **excluyen** de los hechos de Gold.
- **R6** `cod_municipio_dane` se valida contra DIVIPOLA.
- Formatos distintos entre fuentes: CSV con offset (`-05`), OLTP en UTC (`+00`), JSON ISO (`Z`) → todo a UTC;
  la fecha de negocio se calcula en `America/Bogota`.

Hallazgos de los lotes (perfilado): ~600 filas de cada lote son facturas de meses anteriores (llegadas tardías o
cambios de estado de facturas ya presentes en la base), hay 161 facturas duplicadas exactas en el lote 01 y
160 en el lote 02 (4 con total distinto), 599 líneas de detalle repetidas, y solo 1 llave coincide entre lotes 01 y 02.

## 4. Resultados del pipeline local
| Métrica | Valor |
|---|---:|
| Facturas de entrada (OLTP + lote 01 + lote 02) | 728 875 |
| Facturas en Silver | 727 721 |
| Duplicados / versiones antiguas eliminadas | 1 154 |
| Facturas anuladas | 7 513 |
| Facturas en contingencia | 9 557 |
| Detalle sin factura / factura sin detalle | 0 / 0 |
| `fact_ventas` (líneas) | 2 630 521 |
| Suma de líneas = suma de cabeceras (no anuladas) | 109 992 260 304,71 (idéntica) |
| Ventas sin dimensión asociada (tienda, producto, cliente, fecha) | 0 |

## 4b. Despliegue en AWS (29 de noviembre de 2026)
- Perfil `ceiba` con `aws login` (rol `AccountFullAccessRole`, cuenta 888513851640, us-east-2). Cuenta vacía y gasto de 0 USD antes de empezar.
- Bootstrap aplicado: bucket de estado `ceiba-retail-tfstate-888513851640` (versionado, cifrado, bloqueo nativo).
- `terraform apply` principal: 35 recursos creados (6 buckets, rol IAM de Glue, Athena, presupuesto de 20 USD, 3 bases del catálogo).
- **Bloqueo:** `glue:CreateJob` y `glue:CreateCrawler` fallan con `AccessDeniedException: Account 888513851640 is denied access`
  (HTTP 400). La cuenta está en el plan **FREE** (100 USD de crédito, vence el 28-may-2027). La creación de bases del catálogo
  sí funciona, así que el bloqueo es específico de Glue ETL. Causa probable: restricción del plan gratuito; pendiente confirmarla
  con el docente o con el soporte de AWS. Opciones: (1) que el docente habilite Glue para la cuenta, o (2) pasar la cuenta al plan de pago
  (conserva los créditos, pero el gasto fuera de ellos se cobra; mantener el presupuesto de 20 USD).

## 4c. Cuenta propia de AWS (1 de diciembre de 2026)
Se creó un segundo proyecto de AWS, propiedad de un integrante, para probar Glue fuera de la cuenta compartida.
- Infraestructura desplegada con Terraform y **estado propio** (bucket de estado y `backend` distintos; el estado de la
  otra cuenta no se toca): 41 recursos (6 buckets, roles de Glue y de Fargate, Athena, presupuesto, 3 bases de catálogo, ECR/ECS).
- Landing cargado en S3: 23 objetos, 366,58 MiB (idéntico al original), sin el lote 03.
- **Glue sigue denegado**: `glue:CreateJob` y `glue:CreateCrawler` responden `Account ... is denied access`, con el rol creado
  por Terraform y el script ya en S3. La cuenta está en plan FREE. En la cuenta compartida, que ya pasó a plan PAID, ocurre lo
  mismo, por lo que cambiar de plan no basta. Hace falta que AWS habilite el servicio (caso de soporte).
- Los jobs y crawlers de Glue quedaron definidos en Terraform, **apagados** con `habilitar_glue_etl = false`.
  Para activarlos cuando AWS lo permita: `terraform apply -var habilitar_glue_etl=true`.

## 4d. Llaves sustitutas y agregados (1 de diciembre de 2026)
- Cada dimensión expone una llave sustituta `bigint` generada con `xxhash64` de la llave de negocio:
  `tienda_key`, `producto_key`, `canal_key`, `medio_pago_key` y `cliente_key`. `fecha_key` es una llave
  inteligente `yyyymmdd`. Las dimensiones conservan la llave de negocio para trazabilidad.
- Los hechos (`fact_ventas`, `fact_pagos`, `fact_meta_ventas`) referencian las llaves sustitutas y declaran
  su grano en el DDL. El DW agrega restricciones `PRIMARY KEY`/`FOREIGN KEY` y `UNIQUE` sobre las llaves de negocio.
- El Data Warehouse calcula tres agregados: `agg_ventas_mes_tienda`, `agg_ventas_mes_canal` y `agg_ventas_mes`.
- Una meta de `BOG025` para 2026-09 se descarta porque la tienda no existe en `dim_tienda`; se informa como
  `metas_descartadas` en la conciliación del job Gold.
- Verificación local del job: 0 ventas/pagos sin dimensión, 0 llaves sustitutas nulas y suma de líneas igual
  a la suma de cabeceras no anuladas.

## 4e. Carga en Neon `ceiba-dw` (1 de diciembre de 2026)
- El proyecto `ceiba-dw` (base `neondb`, rama `production`) tiene un límite de 1024 MB. El
  esquema `dw` con llaves sustitutas ocupa 665 MB y la base completa 673 MB, así que cabe,
  pero no junto a la versión anterior del modelo (624 MB).
- La recarga es destructiva: `sql/dw_modelo_estrella.sql` hace `DROP SCHEMA dw CASCADE` al
  inicio. El primer intento falló con `DiskFull` porque esa eliminación y la carga ocurrían
  en la misma transacción; se ejecutó el `DROP SCHEMA` por separado (la base quedó en 8 MB)
  y la recarga terminó bien.
- La cadena vive solo en el secreto `ceiba-retail/dw-url`; `scripts/cargar_dw.py
  --desde-secreto` la lee con `boto3` (por eso `requirements-dev.txt` incluye `boto3` y
  `botocore[crt]`, necesario con `aws login`).
- La Lambda empaqueta `lambda/api` en cada `terraform apply`. Si se cambia el SQL de
  `dashboard_api.py` o `handler.py` hay que volver a aplicar Terraform; un `500` con
  `UndefinedColumn` en CloudWatch suele indicar que quedó desplegado el paquete anterior.

## 5. Riesgos abiertos
1. **Tamaño del DW**: el esquema `dw` ocupa 665 MB en un proyecto de 1024 MB, sin margen
   para una segunda copia. Antes de recargar hay que eliminar el esquema anterior y, si el
   modelo crece, agregar `fact_ventas` (por día/tienda/producto) o quitar índices.
2. **Permisos de creación en AWS** sin comprobar. `terraform plan` solo prueba lectura; el primer `apply` puede
   fallar por SCP o IAM (en especial `aws_budgets_budget` e IAM).
3. **Costo**: Glue cobra por DPU-hora; cada job está limitado a 30 min y 2 workers. Ejecutar de uno en uno y revisar el presupuesto.
4. **Lote 03**: está en el zip pero NO se carga (`cargar_landing.py` aborta si se solicita). Sus formatos
   (separador `;`, decimales con coma, fechas dd/mm/aaaa, nombres de columna distintos y novedades de tiendas/cajas/horarios)
   se resolverán en la sustentación.
5. **Datos personales**: `dim_cliente` no incluye email ni celular.

