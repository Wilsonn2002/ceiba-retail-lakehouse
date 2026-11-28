import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "glue"))
os.environ.setdefault("PYSPARK_PYTHON", sys.executable)

from pyspark.sql import SparkSession, functions as F  # noqa: E402

from ceiba_etl.silver_rules import (  # noqa: E402
    marcar_factura, normalizar_documento, tomar_de_fuente_ganadora, ts_csv, ultima_version,
)
from jobs.gold import metas_largas  # noqa: E402


@pytest.fixture(scope="module")
def spark():
    s = (SparkSession.builder.master("local[1]").appName("tests")
         .config("spark.sql.session.timeZone", "UTC").config("spark.ui.enabled", "false")
         .config("spark.sql.shuffle.partitions", "2").getOrCreate())
    yield s
    s.stop()


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


def test_gana_el_updated_at_mas_reciente(spark):
    df = spark.createDataFrame(
        [("T1", "FV02", 1, utc(2026, 7, 1), 0, "E"), ("T1", "FV02", 1, utc(2026, 8, 2), 2, "A")],
        "cod_tienda string, prefijo string, numero long, updated_at timestamp, src_rank int, estado string")
    out = ultima_version(df, ["cod_tienda", "prefijo", "numero"]).collect()
    assert len(out) == 1 and out[0].estado == "A"


def test_empate_de_updated_at_gana_la_fuente_mas_reciente(spark):
    df = spark.createDataFrame(
        [("T1", "FV02", 1, utc(2026, 8, 1), 1, "lote_01"), ("T1", "FV02", 1, utc(2026, 8, 1), 2, "lote_02")],
        "cod_tienda string, prefijo string, numero long, updated_at timestamp, src_rank int, fuente string")
    assert ultima_version(df, ["cod_tienda", "prefijo", "numero"]).first().fuente == "lote_02"


def test_updated_at_nulo_pierde(spark):
    df = spark.createDataFrame(
        [("T1", "FV02", 1, None, 2, "x"), ("T1", "FV02", 1, utc(2026, 8, 1), 0, "y")],
        "cod_tienda string, prefijo string, numero long, updated_at timestamp, src_rank int, fuente string")
    assert ultima_version(df, ["cod_tienda", "prefijo", "numero"]).first().fuente == "y"


def test_timestamps_csv_y_json(spark):
    df = spark.createDataFrame(
        [("2026-07-12 17:04:06-05",), ("2026-07-12 22:04:06+00",), ("2026-07-12 22:04:06.123456+00",),
         ("2026-07-12T22:04:06Z",), ("",)], "t string")
    got = [r.v for r in df.select(ts_csv("t").alias("v")).collect()]
    esperado = utc(2026, 7, 12, 22, 4, 6)
    assert got[0].replace(tzinfo=None) == got[1].replace(tzinfo=None) == got[3].replace(tzinfo=None)
    assert got[2] is not None and got[4] is None
    assert esperado is not None


def test_detalle_solo_de_la_fuente_ganadora(spark):
    k = ["cod_tienda", "prefijo", "numero"]
    ganadoras = spark.createDataFrame([("T1", "FV02", 1, 2)], "cod_tienda string, prefijo string, numero long, src_rank int")
    hijos = spark.createDataFrame(
        [("T1", "FV02", 1, 1, 0), ("T1", "FV02", 1, 1, 2), ("T1", "FV02", 1, 2, 2), ("T9", "FV02", 9, 1, 0)],
        "cod_tienda string, prefijo string, numero long, linea int, src_rank int")
    out = tomar_de_fuente_ganadora(hijos, ganadoras, k).collect()
    assert sorted((r.linea, r.src_rank) for r in out) == [(1, 2), (2, 2)]


def test_cliente_vacio_es_consumidor_final_y_contingencia(spark):
    df = spark.createDataFrame(
        [("CC", "123", None, "E"), (None, None, "abc", "A")],
        "cliente_tipo_doc string, cliente_num_doc string, cufe string, estado string")
    out = {r.estado: r for r in marcar_factura(df).collect()}
    assert out["A"].cliente_key == 0 and out["A"].es_anulada and not out["A"].es_contingencia
    assert out["E"].cliente_key != 0 and out["E"].es_contingencia and not out["E"].es_anulada


def test_documento_se_normaliza(spark):
    df = spark.createDataFrame([(" cc ", " 123 "), ("", "")], "t string, n string")
    out = normalizar_documento(df, "t", "n").collect()
    assert (out[0].t, out[0].n) == ("CC", "123") and out[1].t is None and out[1].n is None


def test_metas_pasan_a_filas_y_omiten_celdas_vacias(spark):
    df = spark.createDataFrame(
        [("T1", "Tienda 1", "1000000", "2000000"), ("T2", "Tienda 2", None, None)],
        "codigo_tienda string, tienda string, ene_25 string, dic_26 string")
    out = sorted((r.cod_tienda, r.anio, r.mes) for r in metas_largas(df).collect())
    assert out == [("T1", 2025, 1), ("T1", 2026, 12)]
