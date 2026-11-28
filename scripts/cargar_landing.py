"""Construye la zona Landing a partir de la base OLTP, los catalogos y los lotes 01 y 02.

Landing es una copia fiel de las fuentes, sin transformaciones:
  <destino>/oltp/<tabla>.csv          (COPY de PostgreSQL, 14 tablas del esquema retail)
  <destino>/catalogos/<nombre>.csv    (xlsx del profesor convertidos a CSV)
  <destino>/lotes/lote_01|lote_02/    (archivos tal como llegaron)

El lote 03 se reserva para la sustentacion y NO se incluye.

Uso:
  python scripts/cargar_landing.py --destino datalake/landing --url "$env:NEON_OLTP_URL"
Despues se sube a S3 con:  aws s3 sync datalake/landing s3://<bucket-landing> --profile ceiba
"""
import argparse
import os
import re
import shutil
import sys
import unicodedata
from pathlib import Path

TABLAS_OLTP = [
    "zona_comercial", "categoria", "marca", "canal_venta", "medio_pago",
    "tienda", "horario_tienda", "caja", "producto", "precio_producto",
    "cliente", "factura", "detalle_factura", "pago_factura",
]
LOTES_PERMITIDOS = ("lote_01", "lote_02")


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")


def exportar_oltp(url: str, destino: Path) -> None:
    import psycopg  # pip install "psycopg[binary]"

    (destino / "oltp").mkdir(parents=True, exist_ok=True)
    with psycopg.connect(url) as con:
        con.execute("SET TIME ZONE 'UTC'")
        for tabla in TABLAS_OLTP:
            salida = destino / "oltp" / f"{tabla}.csv"
            filas = 0
            with open(salida, "wb") as f, con.cursor().copy(
                f"COPY retail.{tabla} TO STDOUT WITH (FORMAT csv, HEADER true)"
            ) as copia:
                for bloque in copia:
                    f.write(bloque)
            with open(salida, "rb") as f:
                filas = sum(1 for _ in f) - 1
            print(f"oltp/{tabla}: {filas} filas")


def convertir_catalogos(origen: Path, destino: Path) -> None:
    import pandas as pd

    (destino / "catalogos").mkdir(parents=True, exist_ok=True)
    for xlsx in sorted((origen / "catalogos").glob("*.xlsx")):
        hoja = pd.read_excel(xlsx, header=None, dtype=str)
        # la cabecera es la primera fila con al menos 3 celdas llenas (hay filas de titulo antes)
        inicio = next(i for i, fila in hoja.iterrows() if fila.notna().sum() >= 3)
        df = hoja.iloc[inicio + 1:].copy()
        df.columns = [normalizar(c) for c in hoja.iloc[inicio]]
        df = df.dropna(how="all")
        salida = destino / "catalogos" / f"{xlsx.stem}.csv"
        df.to_csv(salida, index=False, encoding="utf-8")
        print(f"catalogos/{xlsx.stem}: {len(df)} filas, columnas={len(df.columns)}")


def copiar_lotes(origen: Path, destino: Path, lotes) -> None:
    for lote in lotes:
        if lote not in LOTES_PERMITIDOS:
            sys.exit(f"{lote} no se carga: el lote 03 se reserva para la sustentacion.")
        d = destino / "lotes" / lote
        d.mkdir(parents=True, exist_ok=True)
        for archivo in sorted((origen / "lotes" / lote).iterdir()):
            shutil.copy2(archivo, d / archivo.name)
            print(f"lotes/{lote}/{archivo.name}: {archivo.stat().st_size} bytes")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--destino", default="datalake/landing")
    p.add_argument("--drive", default="drive", help="carpeta con los datos originales del profesor")
    p.add_argument("--url", default=os.environ.get("NEON_OLTP_URL"), help="cadena PostgreSQL (o NEON_OLTP_URL)")
    p.add_argument("--lotes", nargs="*", default=list(LOTES_PERMITIDOS))
    p.add_argument("--omitir-oltp", action="store_true")
    a = p.parse_args()

    destino, drive = Path(a.destino), Path(a.drive)
    if not a.omitir_oltp:
        if not a.url:
            sys.exit("Falta la cadena de conexion (--url o NEON_OLTP_URL).")
        exportar_oltp(a.url, destino)
    convertir_catalogos(drive, destino)
    copiar_lotes(drive, destino, a.lotes)


if __name__ == "__main__":
    main()
