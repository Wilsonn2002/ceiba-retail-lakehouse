
"""Job Glue: Landing -> Bronze.

Conserva los datos originales y agrega metadatos de trazabilidad.
El lote 03 se procesa cuando el parametro incluir-lote-03 es true.
"""

import sys

sys.path.insert(0, __file__.rsplit("jobs", 1)[0])

from ceiba_etl.common import (
    con_metadatos,
    escribir,
    get_spark,
    leer_rutas,
)


TABLAS_OLTP = [
    "zona_comercial",
    "categoria",
    "marca",
    "canal_venta",
    "medio_pago",
    "tienda",
    "horario_tienda",
    "caja",
    "producto",
    "precio_producto",
    "cliente",
    "factura",
    "detalle_factura",
    "pago_factura",
]

CATALOGOS = [
    "divipola_geografia",
    "festivos_colombia",
    "metas_venta",
]

LOTE_01 = [
    "clientes",
    "facturas",
    "detalle_factura",
    "pagos_factura",
]

LOTE_02 = [
    "clientes",
    "ventas",
]

LOTE_03 = {
    "CLIENTES_SEP2026.csv": "clientes",
    "DETALLE_SEP2026.csv": "detalle_factura",
    "NOVEDADES_CAJAS_SEP2026.csv": "novedades_cajas",
    "NOVEDADES_HORARIOS_SEP2026.csv": "novedades_horarios",
    "NOVEDADES_TIENDAS_SEP2026.csv": "novedades_tiendas",
    "PAGOS_SEP2026.csv": "pagos_factura",
    "VENTAS_SEP2026.csv": "ventas",
}


def leer_csv(spark, ruta, separador=","):
    return (
        spark.read
        .option("header", True)
        .option("multiLine", False)
        .option("encoding", "UTF-8")
        .option("inferSchema", False)
        .option("sep", separador)
        .csv(ruta)
    )


def main(argv=None):

    rutas = leer_rutas(argv)
    spark = get_spark("ceiba-bronze")
    conteos = {}

    # Procesamiento de las tablas OLTP

    for tabla in TABLAS_OLTP:

        dataframe = con_metadatos(
            leer_csv(
                spark,
                f"{rutas.landing}/oltp/{tabla}.csv"
            ),
            "oltp"
        )

        escribir(
            dataframe,
            f"{rutas.bronze}/oltp/{tabla}"
        )

        conteos[f"oltp/{tabla}"] = dataframe.count()

    # Procesamiento de los catalogos

    for catalogo in CATALOGOS:

        dataframe = con_metadatos(
            leer_csv(
                spark,
                f"{rutas.landing}/catalogos/{catalogo}.csv"
            ),
            "catalogo"
        )

        escribir(
            dataframe,
            f"{rutas.bronze}/catalogos/{catalogo}"
        )

        conteos[f"catalogos/{catalogo}"] = dataframe.count()

    # Procesamiento del lote 01: CSV

    for tabla in LOTE_01:

        dataframe = con_metadatos(
            leer_csv(
                spark,
                f"{rutas.landing}/lotes/lote_01/{tabla}.csv"
            ),
            "lote_csv",
            "lote_01"
        )

        escribir(
            dataframe,
            f"{rutas.bronze}/lote_01/{tabla}"
        )

        conteos[f"lote_01/{tabla}"] = dataframe.count()

    # Procesamiento del lote 02: JSON Lines

    for tabla in LOTE_02:

        dataframe = con_metadatos(
            spark.read.json(
                f"{rutas.landing}/lotes/lote_02/{tabla}.jsonl"
            ),
            "lote_jsonl",
            "lote_02"
        )

        escribir(
            dataframe,
            f"{rutas.bronze}/lote_02/{tabla}"
        )

        conteos[f"lote_02/{tabla}"] = dataframe.count()

    # Procesamiento opcional del lote 03: CSV regional

    if rutas.incluir_lote_03:

        for archivo, tabla in LOTE_03.items():

            dataframe = con_metadatos(
                leer_csv(
                    spark,
                    f"{rutas.landing}/lotes/lote_03/{archivo}",
                    separador=";"
                ),
                "lote_csv",
                "lote_03"
            )

            escribir(
                dataframe,
                f"{rutas.bronze}/lote_03/{tabla}"
            )

            conteos[f"lote_03/{tabla}"] = dataframe.count()

    # Reporte de resultados

    print(f"BRONZE incluir_lote_03: {rutas.incluir_lote_03}")

    for conjunto, cantidad_filas in conteos.items():

        print(f"BRONZE {conjunto}: {cantidad_filas}")

    return conteos


if __name__ == "__main__":
    main()
