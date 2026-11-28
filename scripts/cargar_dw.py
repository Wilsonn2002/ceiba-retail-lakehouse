"""Carga las tablas de Gold (Parquet) en el Data Warehouse PostgreSQL (esquema dw).

  python scripts/cargar_dw.py --gold datalake/gold --url "$env:NEON_DW_URL"

Crea el modelo con sql/dw_modelo_estrella.sql y carga con COPY. Es idempotente:
vacia las tablas antes de cargar. La cadena se lee de --url o de NEON_DW_URL.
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


def cargar(con, gold: Path, tabla: str) -> int:
    dataset = ds.dataset(str(gold / tabla), format="parquet")
    cols = dataset.schema.names
    n = 0
    with con.cursor() as cur:
        with cur.copy(f"COPY dw.{tabla} ({', '.join(cols)}) FROM STDIN WITH (FORMAT csv, HEADER true)") as copia:
            primero = True
            for lote in dataset.to_batches(batch_size=200_000):
                buf = io.BytesIO()
                opciones = pacsv.WriteOptions(include_header=primero)
                pacsv.write_csv(lote, buf, opciones)
                copia.write(buf.getvalue())
                primero = False
                n += lote.num_rows
    return n


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gold", default="datalake/gold")
    p.add_argument("--url", default=os.environ.get("NEON_DW_URL"))
    a = p.parse_args()
    if not a.url:
        sys.exit("Falta --url o NEON_DW_URL (proyecto ceiba-dw, NO ceiba-oltp).")

    ddl = Path(__file__).resolve().parents[1] / "sql" / "dw_modelo_estrella.sql"
    with psycopg.connect(a.url) as con:
        con.execute(ddl.read_text(encoding="utf-8"))
        con.execute("TRUNCATE " + ", ".join(f"dw.{t}" for t in TABLAS))
        for t in TABLAS:
            print(f"dw.{t}: {cargar(con, Path(a.gold), t)} filas")
        con.execute("ANALYZE")
        con.commit()


if __name__ == "__main__":
    main()
