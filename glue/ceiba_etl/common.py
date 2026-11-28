"""Utilidades compartidas por los jobs de Glue (funcionan igual en local y en AWS)."""
import argparse
from dataclasses import dataclass

from pyspark.sql import SparkSession, functions as F


@dataclass
class Rutas:
    landing: str
    bronze: str
    silver: str
    gold: str


def leer_rutas(argv=None) -> Rutas:
    """Glue envia `--landing-uri s3://...`; en local basta `--lake-dir datalake`."""
    p = argparse.ArgumentParser()
    for zona in ("landing", "bronze", "silver", "gold"):
        p.add_argument(f"--{zona}-uri")
    p.add_argument("--lake-dir")
    a, _ = p.parse_known_args(argv)  # Glue agrega argumentos propios (--JOB_NAME, ...)
    base = a.lake_dir.rstrip("/") if a.lake_dir else None

    def ruta(zona):
        uri = getattr(a, f"{zona}_uri")
        if uri:
            return uri.rstrip("/")
        if base:
            return f"{base}/{zona}"
        raise SystemExit(f"Falta --{zona}-uri o --lake-dir")

    return Rutas(*(ruta(z) for z in ("landing", "bronze", "silver", "gold")))


def get_spark(nombre: str) -> SparkSession:
    return (
        SparkSession.builder.appName(nombre)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.parquet.compression.codec", "snappy")
        .getOrCreate()
    )


def con_metadatos(df, fuente: str, lote: str = None):
    """Agrega trazabilidad a Bronze sin alterar los datos originales."""
    return (
        df.withColumn("_fuente", F.lit(fuente))
        .withColumn("_lote", F.lit(lote).cast("string"))
        .withColumn("_archivo", F.input_file_name())
        .withColumn("_ingestado_en", F.current_timestamp())
    )


def escribir(df, ruta: str, particiones=None):
    w = df.write.mode("overwrite")
    if particiones:
        w = w.partitionBy(*particiones)
    w.parquet(ruta)
    return df
