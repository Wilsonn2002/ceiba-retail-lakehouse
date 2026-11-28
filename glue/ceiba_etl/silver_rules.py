"""Reglas de calidad de Silver (funciones puras sobre DataFrames, probadas en tests/).

R1  Un registro es unico por su llave de negocio; gana la version con mayor updated_at.
    Si hay empate gana la fuente mas reciente (lote_02 > lote_01 > oltp).
R2  Las lineas de detalle y los pagos se toman SOLO de la fuente de la version ganadora de la factura.
R3  Documentos (tipo y numero) se normalizan: recorte de espacios y tipo en mayusculas.
R4  cufe vacio -> es_contingencia = true. Cliente vacio -> consumidor final (cliente_key = 0).
R5  Facturas con estado 'A' (anulada) se conservan en Silver con es_anulada = true.
R6  cod_municipio_dane se valida contra DIVIPOLA (municipio_valido).
"""
from pyspark.sql import Window, functions as F

RANK_FUENTE = {"oltp": 0, "lote_01": 1, "lote_02": 2}
FMT_TS = "yyyy-MM-dd HH:mm:ss[.SSSSSS]X"


def ultima_version(df, llaves, orden=("updated_at", "src_rank")):
    """R1: deja una fila por llave, la mas reciente."""
    w = Window.partitionBy(*llaves).orderBy(*[F.col(c).desc_nulls_last() for c in orden])
    return df.withColumn("_rn", F.row_number().over(w)).filter(F.col("_rn") == 1).drop("_rn")


def ts_csv(col):
    """Texto '2026-07-12 17:04:06-05' (CSV/OLTP) o '2026-08-19T16:34:26Z' (JSON) -> timestamp UTC."""
    t = F.trim(F.col(col))
    return F.coalesce(F.to_timestamp(t, FMT_TS), F.to_timestamp(t))


def vacio_a_nulo(col):
    return F.when(F.trim(F.col(col)) == "", None).otherwise(F.trim(F.col(col)))


def normalizar_documento(df, tipo, numero):
    """R3."""
    return (
        df.withColumn(tipo, F.upper(vacio_a_nulo(tipo)))
        .withColumn(numero, vacio_a_nulo(numero))
    )


def marcar_factura(df):
    """R4 y R5."""
    return (
        df.withColumn("es_contingencia", F.col("cufe").isNull())
        .withColumn("es_anulada", F.col("estado") == "A")
        .withColumn(
            "cliente_key",
            F.when(F.col("cliente_num_doc").isNull(), F.lit(0).cast("long")).otherwise(
                F.xxhash64(F.col("cliente_tipo_doc"), F.col("cliente_num_doc"))
            ),
        )
    )


def tomar_de_fuente_ganadora(hijos, ganadoras, llaves):
    """R2: conserva solo las filas hijas que vienen de la misma fuente que la factura ganadora."""
    g = ganadoras.select(*llaves, F.col("src_rank").alias("_rank_ganador"))
    return (
        hijos.join(g, llaves, "inner")
        .filter(F.col("src_rank") == F.col("_rank_ganador"))
        .drop("_rank_ganador")
    )
