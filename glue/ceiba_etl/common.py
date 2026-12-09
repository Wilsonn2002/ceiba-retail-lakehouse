"""Utilidades compartidas por los jobs de Glue."""

import argparse
from dataclasses import dataclass

from pyspark.sql import SparkSession, functions as funciones


@dataclass
class Rutas:
    landing: str
    bronze: str
    silver: str
    gold: str
    incluir_lote_03: bool = False


def leer_rutas(argv=None) -> Rutas:
    parser = argparse.ArgumentParser()

    for zona in ("landing", "bronze", "silver", "gold"):
        parser.add_argument(f"--{zona}-uri")

    parser.add_argument("--lake-dir")

    parser.add_argument(
        "--incluir-lote-03",
        choices=("true", "false"),
        type=str.lower,
        default="false",
    )

    argumentos, _argumentos_glue = parser.parse_known_args(argv)

    base = (
        argumentos.lake_dir.rstrip("/")
        if argumentos.lake_dir
        else None
    )

    def ruta(zona):
        uri = getattr(argumentos, f"{zona}_uri")

        if uri:
            return uri.rstrip("/")

        if base:
            return f"{base}/{zona}"

        raise SystemExit(
            f"Falta --{zona}-uri o --lake-dir"
        )

    return Rutas(
        landing=ruta("landing"),
        bronze=ruta("bronze"),
        silver=ruta("silver"),
        gold=ruta("gold"),
        incluir_lote_03=argumentos.incluir_lote_03 == "true",
    )


def get_spark(nombre: str) -> SparkSession:
    return (
        SparkSession.builder.appName(nombre)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.parquet.compression.codec", "snappy")
        .getOrCreate()
    )


def con_metadatos(dataframe, fuente: str, lote: str = None):
    return (
        dataframe
        .withColumn("_fuente", funciones.lit(fuente))
        .withColumn("_lote", funciones.lit(lote).cast("string"))
        .withColumn("_archivo", funciones.input_file_name())
        .withColumn("_ingestado_en", funciones.current_timestamp())
    )


def escribir(dataframe, ruta: str, particiones=None):
    escritor = dataframe.write.mode("overwrite")

    if particiones:
        escritor = escritor.partitionBy(*particiones)

    escritor.parquet(ruta)

    return dataframe