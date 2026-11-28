"""Job Glue: Bronze -> Silver.

Unifica la base OLTP y los lotes 01 y 02 en cuatro tablas canonicas (factura, detalle_factura,
pago_factura, cliente), aplica las reglas de silver_rules.py y tipa los catalogos.
Salida adicional: reporte_calidad con los conteos de cada regla (evidencia para la documentacion).
"""
import sys

sys.path.insert(0, __file__.rsplit("jobs", 1)[0])

from pyspark.sql import functions as F

from ceiba_etl.common import escribir, get_spark, leer_rutas
from ceiba_etl.silver_rules import (
    RANK_FUENTE, marcar_factura, normalizar_documento, tomar_de_fuente_ganadora,
    ts_csv, ultima_version, vacio_a_nulo,
)

K_FACT = ["cod_tienda", "prefijo", "numero"]
K_DET = K_FACT + ["linea"]
K_PAGO = K_FACT + ["secuencia"]
K_CLI = ["tipo_documento", "numero_documento"]


def booleano(c):
    return F.lower(F.trim(F.col(c))).isin("t", "true", "1").cast("boolean")


# ---------- canonicalizacion (todas las fuentes quedan con las mismas columnas) ----------
def factura_texto(df, fuente):
    """df con columnas de texto: OLTP y lote_01 ya vienen asi; lote_02 se renombra antes."""
    d = df.select(
        vacio_a_nulo("cod_tienda").alias("cod_tienda"),
        vacio_a_nulo("prefijo").alias("prefijo"),
        F.col("numero").cast("long").alias("numero"),
        vacio_a_nulo("cufe").alias("cufe"),
        ts_csv("fecha_hora").alias("fecha_hora"),
        F.col("num_caja").cast("int").alias("num_caja"),
        vacio_a_nulo("cod_canal").alias("cod_canal"),
        vacio_a_nulo("cliente_tipo_doc").alias("cliente_tipo_doc"),
        vacio_a_nulo("cliente_num_doc").alias("cliente_num_doc"),
        *[F.col(c).cast("decimal(18,2)").alias(c) for c in ("subtotal", "descuento", "iva", "total")],
        vacio_a_nulo("estado").alias("estado"),
        ts_csv("updated_at").alias("updated_at"),
    ).withColumn("src_rank", F.lit(RANK_FUENTE[fuente])).withColumn("fuente", F.lit(fuente))
    return normalizar_documento(d, "cliente_tipo_doc", "cliente_num_doc")


def detalle_texto(df, fuente):
    return df.select(
        vacio_a_nulo("cod_tienda").alias("cod_tienda"),
        vacio_a_nulo("prefijo").alias("prefijo"),
        F.col("numero").cast("long").alias("numero"),
        F.col("linea").cast("int").alias("linea"),
        vacio_a_nulo("sku").alias("sku"),
        F.col("cantidad").cast("decimal(18,3)").alias("cantidad"),
        F.col("precio_unitario").cast("decimal(18,2)").alias("precio_unitario"),
        F.coalesce(F.col("descuento_linea").cast("decimal(18,2)"), F.lit(0).cast("decimal(18,2)")).alias("descuento_linea"),
        F.col("iva_linea").cast("decimal(18,2)").alias("iva_linea"),
        F.col("total_linea").cast("decimal(18,2)").alias("total_linea"),
    ).withColumn("src_rank", F.lit(RANK_FUENTE[fuente]))


def pago_texto(df, fuente):
    return df.select(
        vacio_a_nulo("cod_tienda").alias("cod_tienda"),
        vacio_a_nulo("prefijo").alias("prefijo"),
        F.col("numero").cast("long").alias("numero"),
        F.col("secuencia").cast("int").alias("secuencia"),
        vacio_a_nulo("cod_medio_pago").alias("cod_medio_pago"),
        F.col("valor").cast("decimal(18,2)").alias("valor"),
        vacio_a_nulo("franquicia").alias("franquicia"),
        F.col("cuotas").cast("int").alias("cuotas"),
        vacio_a_nulo("num_autorizacion").alias("num_autorizacion"),
    ).withColumn("src_rank", F.lit(RANK_FUENTE[fuente]))


def cliente_texto(df, fuente):
    d = df.select(
        vacio_a_nulo("tipo_documento").alias("tipo_documento"),
        vacio_a_nulo("numero_documento").alias("numero_documento"),
        vacio_a_nulo("nombres").alias("nombres"),
        vacio_a_nulo("apellidos").alias("apellidos"),
        vacio_a_nulo("razon_social").alias("razon_social"),
        F.lower(vacio_a_nulo("email")).alias("email"),
        vacio_a_nulo("celular").alias("celular"),
        F.to_date(F.col("fecha_nacimiento")).alias("fecha_nacimiento"),
        vacio_a_nulo("genero").alias("genero"),
        F.lpad(vacio_a_nulo("cod_municipio_dane"), 5, "0").alias("cod_municipio_dane"),
        booleano("autoriza_datos").alias("autoriza_datos"),
        ts_csv("fecha_registro").alias("fecha_registro"),
        ts_csv("updated_at").alias("updated_at"),
    ).withColumn("src_rank", F.lit(RANK_FUENTE[fuente]))
    return normalizar_documento(d, "tipo_documento", "numero_documento")


# ---------- lote_02 (JSON anidado) -> mismas columnas de texto ----------
def l2_factura(v):
    s = lambda c: F.col(c).cast("string")
    return v.select(
        s("codTienda").alias("cod_tienda"), s("prefijo").alias("prefijo"), s("numero").alias("numero"),
        s("cufe").alias("cufe"), s("fechaHora").alias("fecha_hora"), s("numCaja").alias("num_caja"),
        s("codCanal").alias("cod_canal"), s("clienteTipoDoc").alias("cliente_tipo_doc"),
        s("clienteNumDoc").alias("cliente_num_doc"), s("subtotal").alias("subtotal"),
        s("descuento").alias("descuento"), s("iva").alias("iva"), s("total").alias("total"),
        s("estado").alias("estado"), s("updatedAt").alias("updated_at"),
    )


def l2_detalle(v):
    d = v.select(
        F.col("codTienda").cast("string").alias("cod_tienda"), F.col("prefijo").cast("string").alias("prefijo"),
        F.col("numero").cast("string").alias("numero"), F.explode("detalle").alias("x"),
    )
    s = lambda c: F.col(f"x.{c}").cast("string")
    return d.select("cod_tienda", "prefijo", "numero", s("linea").alias("linea"), s("sku").alias("sku"),
                    s("cantidad").alias("cantidad"), s("precioUnitario").alias("precio_unitario"),
                    s("descuentoLinea").alias("descuento_linea"), s("ivaLinea").alias("iva_linea"),
                    s("totalLinea").alias("total_linea"))


def l2_pago(v):
    d = v.select(
        F.col("codTienda").cast("string").alias("cod_tienda"), F.col("prefijo").cast("string").alias("prefijo"),
        F.col("numero").cast("string").alias("numero"), F.explode_outer("pagos").alias("x"),
    ).filter(F.col("x").isNotNull())
    s = lambda c: F.col(f"x.{c}").cast("string")
    return d.select("cod_tienda", "prefijo", "numero", s("secuencia").alias("secuencia"),
                    s("codMedioPago").alias("cod_medio_pago"), s("valor").alias("valor"),
                    s("franquicia").alias("franquicia"), s("cuotas").alias("cuotas"),
                    s("numAutorizacion").alias("num_autorizacion"))


def l2_cliente(c):
    s = lambda x: F.col(x).cast("string")
    return c.select(
        s("tipoDocumento").alias("tipo_documento"), s("numeroDocumento").alias("numero_documento"),
        s("nombres").alias("nombres"), s("apellidos").alias("apellidos"), s("razonSocial").alias("razon_social"),
        s("email").alias("email"), s("celular").alias("celular"), s("fechaNacimiento").alias("fecha_nacimiento"),
        s("genero").alias("genero"), s("codMunicipioDane").alias("cod_municipio_dane"),
        s("autorizaDatos").alias("autoriza_datos"), s("fechaRegistro").alias("fecha_registro"),
        s("updatedAt").alias("updated_at"),
    )


# ---------- catalogos / dimensiones ----------
TIPOS_DIM = {
    "tienda": {"latitud": "decimal(10,6)", "longitud": "decimal(10,6)", "area_venta_m2": "decimal(12,2)",
               "fecha_apertura": "date", "fecha_cierre": "date", "updated_at": "timestamp"},
    "producto": {"contenido": "decimal(12,3)", "tarifa_iva": "decimal(5,2)", "fecha_creacion": "date"},
    "precio_producto": {"vigente_desde": "date", "vigente_hasta": "date", "precio_venta": "decimal(18,2)"},
    "horario_tienda": {"dia_semana": "int", "vigente_desde": "date", "vigente_hasta": "date"},
    "caja": {"num_caja": "int"},
    "categoria": {"nivel": "int"},
}
BOOLEANOS = {"producto": ["es_granel", "activo"], "caja": ["activa"], "canal_venta": ["es_digital"],
             "marca": ["es_marca_propia"], "zona_comercial": ["activa"]}


def dimension(df, tabla):
    d = df.drop("_fuente", "_lote", "_archivo", "_ingestado_en")
    for c in d.columns:
        d = d.withColumn(c, vacio_a_nulo(c))
    for c, t in TIPOS_DIM.get(tabla, {}).items():
        d = d.withColumn(c, F.to_timestamp(F.col(c), "yyyy-MM-dd HH:mm:ss[.SSSSSS]X") if t == "timestamp" else F.col(c).cast(t))
    for c in BOOLEANOS.get(tabla, []):
        d = d.withColumn(c, booleano(c))
    return d


def main(argv=None):
    r = leer_rutas(argv)
    spark = get_spark("ceiba-silver")
    rd = lambda ruta: spark.read.parquet(f"{r.bronze}/{ruta}")

    # --- facturas: union de las 3 fuentes y R1 ---
    f_all = (
        factura_texto(rd("oltp/factura"), "oltp")
        .unionByName(factura_texto(rd("lote_01/facturas"), "lote_01"))
        .unionByName(factura_texto(l2_factura(rd("lote_02/ventas")), "lote_02"))
    )
    f_ganadora = marcar_factura(ultima_version(f_all, K_FACT)).cache()

    # --- detalle y pagos: R2 (de la fuente ganadora) y dedupe de repetidos exactos ---
    d_all = (
        detalle_texto(rd("oltp/detalle_factura"), "oltp")
        .unionByName(detalle_texto(rd("lote_01/detalle_factura"), "lote_01"))
        .unionByName(detalle_texto(l2_detalle(rd("lote_02/ventas")), "lote_02"))
    )
    detalle = tomar_de_fuente_ganadora(d_all, f_ganadora, K_FACT).dropDuplicates(K_DET)

    p_all = (
        pago_texto(rd("oltp/pago_factura"), "oltp")
        .unionByName(pago_texto(rd("lote_01/pagos_factura"), "lote_01"))
        .unionByName(pago_texto(l2_pago(rd("lote_02/ventas")), "lote_02"))
    )
    pagos = tomar_de_fuente_ganadora(p_all, f_ganadora, K_FACT).dropDuplicates(K_PAGO)

    # --- clientes: R1 + R6 ---
    c_all = (
        cliente_texto(rd("oltp/cliente"), "oltp")
        .unionByName(cliente_texto(rd("lote_01/clientes"), "lote_01"))
        .unionByName(cliente_texto(l2_cliente(rd("lote_02/clientes")), "lote_02"))
    )
    divipola = rd("catalogos/divipola_geografia").select(
        F.lpad(F.trim(F.col("codigo_municipio")), 5, "0").alias("_mun")).distinct()
    clientes = (
        ultima_version(c_all, K_CLI)
        .join(divipola, F.col("cod_municipio_dane") == F.col("_mun"), "left")
        .withColumn("municipio_valido", F.when(F.col("cod_municipio_dane").isNull(), None).otherwise(F.col("_mun").isNotNull()))
        .drop("_mun")
        .withColumn("cliente_key", F.xxhash64("tipo_documento", "numero_documento"))
    )

    escribir(f_ganadora, f"{r.silver}/factura")
    escribir(detalle, f"{r.silver}/detalle_factura")
    escribir(pagos, f"{r.silver}/pago_factura")
    escribir(clientes, f"{r.silver}/cliente")

    for t in ("zona_comercial", "categoria", "marca", "canal_venta", "medio_pago", "tienda",
              "horario_tienda", "caja", "producto", "precio_producto"):
        escribir(dimension(rd(f"oltp/{t}"), t), f"{r.silver}/{t}")
    for c in ("divipola_geografia", "festivos_colombia", "metas_venta"):
        escribir(rd(f"catalogos/{c}").drop("_fuente", "_lote", "_archivo", "_ingestado_en"), f"{r.silver}/{c}")

    # --- reporte de calidad (evidencia) ---
    s_f, s_c = spark.read.parquet(f"{r.silver}/factura"), spark.read.parquet(f"{r.silver}/cliente")
    s_d, s_p = spark.read.parquet(f"{r.silver}/detalle_factura"), spark.read.parquet(f"{r.silver}/pago_factura")
    reporte = [
        ("factura_entrada", f_all.count()), ("factura_silver", s_f.count()),
        ("factura_duplicadas_eliminadas", f_all.count() - s_f.count()),
        ("factura_anuladas", s_f.filter("es_anulada").count()),
        ("factura_contingencia", s_f.filter("es_contingencia").count()),
        ("factura_consumidor_final", s_f.filter("cliente_key = 0").count()),
        ("factura_ganada_oltp", s_f.filter("fuente = 'oltp'").count()),
        ("factura_ganada_lote_01", s_f.filter("fuente = 'lote_01'").count()),
        ("factura_ganada_lote_02", s_f.filter("fuente = 'lote_02'").count()),
        ("detalle_silver", s_d.count()), ("pago_silver", s_p.count()),
        ("fecha_hora_nula", s_f.filter("fecha_hora is null").count()),
        ("cliente_entrada", c_all.count()), ("cliente_silver", s_c.count()),
        ("cliente_municipio_invalido", s_c.filter("municipio_valido = false").count()),
        ("cliente_municipio_nulo", s_c.filter("cod_municipio_dane is null").count()),
        ("detalle_sin_factura", s_d.join(s_f, K_FACT, "left_anti").count()),
        ("factura_sin_detalle", s_f.join(s_d.select(K_FACT).distinct(), K_FACT, "left_anti").count()),
    ]
    rep = spark.createDataFrame(reporte, ["regla", "filas"])
    escribir(rep.coalesce(1), f"{r.silver}/_reporte_calidad")
    for regla, n in reporte:
        print(f"SILVER {regla}: {n}")
    return dict(reporte)


if __name__ == "__main__":
    main()
