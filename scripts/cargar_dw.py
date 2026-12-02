"""Carga el modelo estrella de Gold (Parquet) en el Data Warehouse PostgreSQL (esquema dw).

  python scripts/cargar_dw.py --gold datalake/gold --url "$env:NEON_DW_URL"
  python scripts/cargar_dw.py --desde-secreto        # lee ceiba-retail/dw-url de Secrets Manager

Reconstruye el esquema con sql/dw_modelo_estrella.sql (llaves sustitutas y grano declarado),
carga dimensiones y hechos con COPY y calcula las tablas de agregados. Todo ocurre en una
sola transaccion: si algo falla, el DW queda como estaba. Es idempotente.

En Neon el proyecto limita a 1024 MB y el esquema ocupa 665 MB: si ya existe un `dw`
anterior, ejecutar antes `DROP SCHEMA IF EXISTS dw CASCADE;` (fuera de esta transaccion)
para que quepa una sola copia; de lo contrario COPY falla con DiskFull.
"""
import argparse
import io
import os
import sys
from pathlib import Path

import pyarrow.csv as pacsv
import pyarrow.dataset as ds
import psycopg

# orden de carga: dimensiones antes que hechos (llaves foraneas)
TABLAS = ["dim_fecha", "dim_tienda", "dim_producto", "dim_cliente", "dim_canal",
          "dim_medio_pago", "fact_ventas", "fact_pagos", "fact_meta_ventas"]

# agregados: se calculan en el DW despues de cargar los hechos
AGREGADOS = {
    "agg_ventas_mes_tienda": """
        INSERT INTO dw.agg_ventas_mes_tienda
               (anio_mes, tienda_key, venta_total, facturas, lineas, unidades, meta_venta, cumplimiento_pct)
        SELECT d.anio_mes, v.tienda_key,
               round(sum(v.total_linea), 2),
               count(DISTINCT (v.prefijo, v.numero)),
               count(*),
               sum(v.cantidad),
               max(m.meta_venta),
               CASE WHEN max(m.meta_venta) > 0
                    THEN round(sum(v.total_linea) / max(m.meta_venta) * 100, 1) END
        FROM dw.fact_ventas v
        JOIN dw.dim_fecha d ON d.fecha_key = v.fecha_key
        LEFT JOIN dw.fact_meta_ventas m
               ON m.tienda_key = v.tienda_key AND m.anio = d.anio AND m.mes = d.mes
        GROUP BY d.anio_mes, v.tienda_key
    """,
    "agg_ventas_mes_canal": """
        INSERT INTO dw.agg_ventas_mes_canal (anio_mes, canal_key, venta_total, facturas, lineas)
        SELECT d.anio_mes, v.canal_key,
               round(sum(v.total_linea), 2),
               count(DISTINCT (v.prefijo, v.numero)),
               count(*)
        FROM dw.fact_ventas v
        JOIN dw.dim_fecha d ON d.fecha_key = v.fecha_key
        WHERE v.canal_key IS NOT NULL
        GROUP BY d.anio_mes, v.canal_key
    """,
    "agg_ventas_mes": """
        INSERT INTO dw.agg_ventas_mes
               (anio_mes, venta_total, facturas, lineas, unidades, tiendas_activas)
        SELECT anio_mes, round(sum(venta_total), 2), sum(facturas), sum(lineas),
               sum(unidades), count(DISTINCT tienda_key)
        FROM dw.agg_ventas_mes_tienda
        GROUP BY anio_mes
    """,
}


def columnas_dw(con, tabla: str) -> list[str]:
    cur = con.execute(
        """SELECT column_name FROM information_schema.columns
           WHERE table_schema = 'dw' AND table_name = %s ORDER BY ordinal_position""",
        (tabla,))
    return [fila[0] for fila in cur.fetchall()]


def cargar(con, gold: Path, tabla: str) -> int:
    dataset = ds.dataset(str(gold / tabla), format="parquet")
    origen = dataset.schema.names
    destino = columnas_dw(con, tabla)
    faltan = [c for c in destino if c not in origen]
    if faltan:
        raise SystemExit(
            f"{tabla}: faltan columnas en Gold: {faltan}. "
            "Regenera Gold con glue/jobs/gold.py (incluye las llaves sustitutas).")
    n = 0
    with con.cursor() as cur:
        with cur.copy(f"COPY dw.{tabla} ({', '.join(destino)}) FROM STDIN WITH (FORMAT csv, HEADER true)") as copia:
            primero = True
            for lote in dataset.to_batches(batch_size=200_000, columns=destino):
                buf = io.BytesIO()
                pacsv.write_csv(lote, buf, pacsv.WriteOptions(include_header=primero))
                copia.write(buf.getvalue())
                primero = False
                n += lote.num_rows
    return n


def verificar(con) -> None:
    print("\nVerificacion del modelo estrella")
    for t in TABLAS + list(AGREGADOS):
        n = con.execute(f"SELECT count(*) FROM dw.{t}").fetchone()[0]
        print(f"  dw.{t}: {n} filas")

    total = con.execute("SELECT round(sum(total_linea), 2) FROM dw.fact_ventas").fetchone()[0]
    agregado = con.execute("SELECT round(sum(venta_total), 2) FROM dw.agg_ventas_mes").fetchone()[0]
    print(f"  ventas en fact_ventas:  {total}")
    print(f"  ventas en agregados:    {agregado}")
    if total != agregado:
        raise SystemExit("Los agregados no concilian con fact_ventas.")

    huerfanas = con.execute("""
        SELECT count(*) FROM dw.fact_ventas v
        LEFT JOIN dw.dim_tienda   t ON t.tienda_key   = v.tienda_key
        LEFT JOIN dw.dim_producto p ON p.producto_key = v.producto_key
        LEFT JOIN dw.dim_cliente  c ON c.cliente_key  = v.cliente_key
        LEFT JOIN dw.dim_fecha    d ON d.fecha_key    = v.fecha_key
        WHERE t.tienda_key IS NULL OR p.producto_key IS NULL
           OR c.cliente_key IS NULL OR d.fecha_key IS NULL""").fetchone()[0]
    if huerfanas:
        raise SystemExit(f"Hay {huerfanas} filas de fact_ventas sin dimension.")

    duplicadas = con.execute("""
        SELECT count(*) FROM (
          SELECT tienda_key, prefijo, numero, linea FROM dw.fact_ventas
          GROUP BY 1, 2, 3, 4 HAVING count(*) > 1) d""").fetchone()[0]
    if duplicadas:
        raise SystemExit(f"Hay {duplicadas} llaves duplicadas en fact_ventas.")
    print("  integridad referencial: 0 huerfanas; llaves del grano: 0 duplicadas")


def url_desde_secreto(secret_id: str, region: str) -> str:
    import boto3  # solo se necesita al usar --desde-secreto
    cliente = boto3.client("secretsmanager", region_name=region)
    return cliente.get_secret_value(SecretId=secret_id)["SecretString"]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gold", default="datalake/gold")
    p.add_argument("--url", default=os.environ.get("NEON_DW_URL"))
    p.add_argument("--desde-secreto", action="store_true",
                   help="lee la cadena del DW desde AWS Secrets Manager")
    p.add_argument("--secreto", default="ceiba-retail/dw-url")
    p.add_argument("--region", default="us-east-2")
    a = p.parse_args()

    url = url_desde_secreto(a.secreto, a.region) if a.desde_secreto else a.url
    if not url:
        sys.exit("Falta --url, NEON_DW_URL o --desde-secreto (proyecto ceiba-dw, NO ceiba-oltp).")

    gold = Path(a.gold)
    ddl = Path(__file__).resolve().parents[1] / "sql" / "dw_modelo_estrella.sql"
    with psycopg.connect(url) as con:
        con.execute(ddl.read_text(encoding="utf-8"))
        for t in TABLAS:
            print(f"dw.{t}: {cargar(con, gold, t)} filas")
        for nombre, sql in AGREGADOS.items():
            con.execute(sql)
            print(f"dw.{nombre}: {con.execute(f'SELECT count(*) FROM dw.{nombre}').fetchone()[0]} filas")
        con.execute("ANALYZE")
        verificar(con)
        con.commit()


if __name__ == "__main__":
    main()
