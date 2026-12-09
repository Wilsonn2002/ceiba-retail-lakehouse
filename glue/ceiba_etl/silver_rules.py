
"""Reglas de calidad y normalizacion de la capa Silver."""

from pyspark.sql import Window, functions as funciones


# Prioridad de las fuentes cuando existen registros repetidos

RANK_FUENTE = {
    "oltp": 0,
    "lote_01": 1,
    "lote_02": 2,
    "lote_03": 3,
}

FMT_TS = "yyyy-MM-dd HH:mm:ss[.SSSSSS]X"


def ultima_version(
    dataframe,
    llaves,
    orden=("updated_at", "src_rank")
):
    """Conserva el registro mas reciente por llave de negocio."""

    ventana = Window.partitionBy(*llaves).orderBy(
        *[
            funciones.col(columna).desc_nulls_last()
            for columna in orden
        ]
    )

    return (
        dataframe
        .withColumn(
            "_rn",
            funciones.row_number().over(ventana)
        )
        .filter(funciones.col("_rn") == 1)
        .drop("_rn")
    )


def ts_csv(columna):
    """Convierte fechas de texto a timestamp."""

    texto_fecha = funciones.trim(
        funciones.col(columna)
    )

    return funciones.coalesce(
        funciones.to_timestamp(texto_fecha, FMT_TS),
        funciones.to_timestamp(texto_fecha)
    )


def vacio_a_nulo(columna):
    """Convierte las cadenas vacias en valores nulos."""

    texto = funciones.trim(
        funciones.col(columna)
    )

    return (
        funciones.when(texto == "", None)
        .otherwise(texto)
    )


def normalizar_documento(dataframe, tipo, numero):
    """Normaliza el tipo y numero de documento."""

    return (
        dataframe
        .withColumn(
            tipo,
            funciones.upper(vacio_a_nulo(tipo))
        )
        .withColumn(
            numero,
            vacio_a_nulo(numero)
        )
    )


def marcar_factura(dataframe):
    """Identifica facturas anuladas y de contingencia."""

    return (
        dataframe
        .withColumn(
            "es_contingencia",
            funciones.col("cufe").isNull()
        )
        .withColumn(
            "es_anulada",
            funciones.col("estado") == "A"
        )
        .withColumn(
            "cliente_key",
            funciones.when(
                funciones.col("cliente_num_doc").isNull(),
                funciones.lit(0).cast("long")
            ).otherwise(
                funciones.xxhash64(
                    funciones.col("cliente_tipo_doc"),
                    funciones.col("cliente_num_doc")
                )
            )
        )
    )


def tomar_de_fuente_ganadora(
    hijos,
    ganadoras,
    llaves
):
    """Conserva los detalles y pagos de la factura ganadora."""

    facturas_ganadoras = ganadoras.select(
        *llaves,
        funciones.col("src_rank").alias("_rank_ganador")
    )

    return (
        hijos
        .join(
            facturas_ganadoras,
            llaves,
            "inner"
        )
        .filter(
            funciones.col("src_rank")
            == funciones.col("_rank_ganador")
        )
        .drop("_rank_ganador")
    )
