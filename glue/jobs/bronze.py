"""Job Glue: Landing -> Bronze.

Bronze conserva los datos tal como llegaron (todo como texto en CSV, estructura original en JSON)
y agrega columnas de trazabilidad (_fuente, _lote, _archivo, _ingestado_en). Sin limpieza.
El lote 03 NO se procesa aqui: se reserva para la sustentacion.
"""
import sys

sys.path.insert(0, __file__.rsplit("jobs", 1)[0])  # permite importar ceiba_etl en local

from ceiba_etl.common import con_metadatos, escribir, get_spark, leer_rutas

TABLAS_OLTP = [
    "zona_comercial", "categoria", "marca", "canal_venta", "medio_pago",
    "tienda", "horario_tienda", "caja", "producto", "precio_producto",
    "cliente", "factura", "detalle_factura", "pago_factura",
]
CATALOGOS = ["divipola_geografia", "festivos_colombia", "metas_venta"]
LOTE_01 = ["clientes", "facturas", "detalle_factura", "pagos_factura"]
LOTE_02 = ["clientes", "ventas"]


def leer_csv(spark, ruta):
    # inferSchema desactivado: Bronze no decide tipos
    return spark.read.option("header", True).option("multiLine", False).option("encoding", "UTF-8").csv(ruta)


def main(argv=None):
    r = leer_rutas(argv)
    spark = get_spark("ceiba-bronze")
    conteos = {}

    for t in TABLAS_OLTP:
        df = con_metadatos(leer_csv(spark, f"{r.landing}/oltp/{t}.csv"), "oltp")
        escribir(df, f"{r.bronze}/oltp/{t}")
        conteos[f"oltp/{t}"] = df.count()

    for c in CATALOGOS:
        df = con_metadatos(leer_csv(spark, f"{r.landing}/catalogos/{c}.csv"), "catalogo")
        escribir(df, f"{r.bronze}/catalogos/{c}")
        conteos[f"catalogos/{c}"] = df.count()

    for t in LOTE_01:
        df = con_metadatos(leer_csv(spark, f"{r.landing}/lotes/lote_01/{t}.csv"), "lote_csv", "lote_01")
        escribir(df, f"{r.bronze}/lote_01/{t}")
        conteos[f"lote_01/{t}"] = df.count()

    for t in LOTE_02:
        df = con_metadatos(spark.read.json(f"{r.landing}/lotes/lote_02/{t}.jsonl"), "lote_jsonl", "lote_02")
        escribir(df, f"{r.bronze}/lote_02/{t}")
        conteos[f"lote_02/{t}"] = df.count()

    for k, v in conteos.items():
        print(f"BRONZE {k}: {v}")
    return conteos


if __name__ == "__main__":
    main()
