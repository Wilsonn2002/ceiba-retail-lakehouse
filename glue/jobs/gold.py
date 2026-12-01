"""Job Glue: Silver -> Gold (modelo estrella).

Granos declarados (una fila por...):
  fact_ventas      linea de factura no anulada.
  fact_pagos       pago de factura no anulada.
  fact_meta_ventas tienda y mes.

Llaves sustitutas (bigint, xxhash64 de la llave de negocio; se conserva la llave de negocio
en la dimension para trazabilidad). fecha_key es una llave sustituta inteligente yyyymmdd.
  tienda_key <- cod_tienda        producto_key  <- sku
  canal_key  <- cod_canal         medio_pago_key <- cod_medio_pago
  cliente_key <- hash del documento (0 = consumidor final, 0 filas en dim_cliente)
La fecha se calcula en hora de Colombia (America/Bogota).
dim_cliente NO incluye email ni celular (minimizacion de datos personales en el DW).
"""
import sys

sys.path.insert(0, __file__.rsplit("jobs", 1)[0])

from pyspark.sql import functions as F

from ceiba_etl.common import escribir, get_spark, leer_rutas

MESES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
         "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}
K_FACT = ["cod_tienda", "prefijo", "numero"]


def llave(col):
    """Llave sustituta determinista: xxhash64 de la llave de negocio."""
    return F.xxhash64(col)


def dim_fecha(spark, festivos):
    f = spark.sql("select explode(sequence(to_date('2025-01-01'), to_date('2026-12-31'), interval 1 day)) as fecha")
    # dos festivos pueden coincidir el mismo dia: se unen los nombres para conservar una fila por fecha
    fest = (festivos.select(F.to_date(F.substring("fecha", 1, 10)).alias("fecha"),
                            F.col("nombre_del_festivo").alias("nombre"))
            .groupBy("fecha").agg(F.concat_ws(" / ", F.sort_array(F.collect_set("nombre"))).alias("nombre_festivo")))
    return (
        f.join(fest, "fecha", "left")
        .select(
            F.date_format("fecha", "yyyyMMdd").cast("int").alias("fecha_key"),
            "fecha",
            F.year("fecha").alias("anio"), F.quarter("fecha").alias("trimestre"),
            F.month("fecha").alias("mes"), F.date_format("fecha", "yyyy-MM").alias("anio_mes"),
            F.dayofmonth("fecha").alias("dia"),
            F.dayofweek("fecha").alias("dia_semana"),  # 1=domingo ... 7=sabado
            F.dayofweek("fecha").isin(1, 7).alias("es_fin_de_semana"),
            F.col("nombre_festivo").isNotNull().alias("es_festivo"),
            "nombre_festivo",
        )
    )


def metas_largas(metas):
    """Convierte la hoja de metas (un mes por columna) a filas (tienda, mes, meta)."""
    cols = [c for c in metas.columns if c not in ("codigo_tienda", "tienda")]
    pares = ", ".join(f"'{c}', `{c}`" for c in cols)
    largo = metas.select(F.col("codigo_tienda").alias("cod_tienda"),
                         F.expr(f"stack({len(cols)}, {pares}) as (periodo, meta)"))
    mes = F.create_map(*[x for k, v in MESES.items() for x in (F.lit(k), F.lit(v))])
    return (
        largo.withColumn("mes", mes[F.split("periodo", "_")[0]])
        .withColumn("anio", (F.lit(2000) + F.split("periodo", "_")[1].cast("int")))
        .withColumn("meta_venta", F.regexp_replace("meta", ",", "").cast("decimal(18,2)"))
        .select("cod_tienda", "anio", "mes", (F.col("anio") * 100 + F.col("mes")).alias("anio_mes_key"), "meta_venta")
        .filter(F.col("cod_tienda").isNotNull() & F.col("meta_venta").isNotNull())  # celda vacia = tienda aun sin operar
    )


def main(argv=None):
    r = leer_rutas(argv)
    spark = get_spark("ceiba-gold")
    rd = lambda t: spark.read.parquet(f"{r.silver}/{t}")

    factura = rd("factura")
    ok = factura.filter(~F.col("es_anulada"))

    # ---- dimensiones ----
    geo = rd("divipola_geografia").select(
        F.lpad(F.col("codigo_municipio"), 5, "0").alias("cod_municipio_dane"),
        "nombre_departamento", "nombre_municipio", "region")
    d_tienda = rd("tienda").join(geo, "cod_municipio_dane", "left").select(
        llave("cod_tienda").alias("tienda_key"),
        "cod_tienda", F.col("nombre").alias("nombre_tienda"), "formato", "cod_zona",
        "cod_municipio_dane", "nombre_municipio", "nombre_departamento", "region",
        "latitud", "longitud", "area_venta_m2", "estado", "fecha_apertura", "fecha_cierre")

    cat = rd("categoria").select("cod_categoria", F.col("nombre").alias("categoria"),
                                 F.col("cod_categoria_padre"), F.col("nivel").alias("nivel_categoria"))
    mar = rd("marca").select("cod_marca", F.col("nombre").alias("marca"), "es_marca_propia")
    d_producto = (rd("producto").join(cat, "cod_categoria", "left").join(mar, "cod_marca", "left")
                  .select(llave("sku").alias("producto_key"), "sku", "ean13", "descripcion",
                          "cod_categoria", "categoria", "cod_categoria_padre",
                          "cod_marca", "marca", "es_marca_propia", "unidad_medida", "contenido",
                          "es_granel", "tarifa_iva", "activo"))

    cli = rd("cliente")
    d_cliente = cli.select(
        "cliente_key", "tipo_documento", "numero_documento",
        F.coalesce("razon_social", F.concat_ws(" ", "nombres", "apellidos")).alias("nombre_cliente"),
        (F.col("tipo_documento") == "NIT").alias("es_empresa"),
        "genero", "fecha_nacimiento", "cod_municipio_dane", "municipio_valido", "autoriza_datos")
    cf = spark.range(1).select(
        F.lit(0).cast("long").alias("cliente_key"), F.lit("NA").alias("tipo_documento"),
        F.lit("0").alias("numero_documento"), F.lit("Consumidor final").alias("nombre_cliente"),
        F.lit(False).alias("es_empresa"), F.lit(None).cast("string").alias("genero"),
        F.lit(None).cast("date").alias("fecha_nacimiento"), F.lit(None).cast("string").alias("cod_municipio_dane"),
        F.lit(None).cast("boolean").alias("municipio_valido"), F.lit(None).cast("boolean").alias("autoriza_datos"))
    d_cliente = d_cliente.unionByName(cf)

    # ---- hechos ----
    local = F.from_utc_timestamp("fecha_hora", "America/Bogota")
    cab = ok.select(*K_FACT,
                    llave("cod_tienda").alias("tienda_key"),
                    F.date_format(local, "yyyyMMdd").cast("int").alias("fecha_key"),
                    F.hour(local).alias("hora"), "cod_canal",
                    llave("cod_canal").alias("canal_key"), "cliente_key",
                    "es_contingencia", "fuente")
    det = rd("detalle_factura").select(*K_FACT, "linea", "sku",
                                       llave("sku").alias("producto_key"),
                                       "cantidad", "precio_unitario",
                                       "descuento_linea", "iva_linea", "total_linea")
    f_ventas = cab.join(det, K_FACT, "inner").select(
        "tienda_key", "cod_tienda", "prefijo", "numero", "linea", "fecha_key", "hora",
        "canal_key", "cod_canal", "cliente_key", "producto_key", "sku",
        "cantidad", "precio_unitario", "descuento_linea", "iva_linea", "total_linea",
        "es_contingencia", "fuente")
    f_pagos = cab.join(rd("pago_factura"), K_FACT, "inner").select(
        "tienda_key", "cod_tienda", "prefijo", "numero", "secuencia", "fecha_key",
        llave("cod_medio_pago").alias("medio_pago_key"), "cod_medio_pago", "valor",
        "franquicia", "cuotas")

    # ---- metas: solo tiendas existentes en la dimension (integridad referencial) ----
    metas = metas_largas(rd("metas_venta"))
    metas_descartadas = metas.join(d_tienda.select("cod_tienda"), "cod_tienda", "left_anti").count()
    metas = metas.join(d_tienda.select("cod_tienda"), "cod_tienda", "left_semi")

    salidas = {
        "dim_fecha": dim_fecha(spark, rd("festivos_colombia")),
        "dim_tienda": d_tienda, "dim_producto": d_producto, "dim_cliente": d_cliente,
        "dim_canal": rd("canal_venta").select(llave("cod_canal").alias("canal_key"), "cod_canal", "nombre", "es_digital"),
        "dim_medio_pago": rd("medio_pago").select(llave("cod_medio_pago").alias("medio_pago_key"),
                                                  "cod_medio_pago", "nombre", "tipo"),
        "fact_ventas": f_ventas, "fact_pagos": f_pagos,
        "fact_meta_ventas": metas.withColumn("tienda_key", llave("cod_tienda")).select(
            "tienda_key", "cod_tienda", "anio", "mes", "anio_mes_key", "meta_venta"),
    }
    for nombre, df in salidas.items():
        escribir(df, f"{r.gold}/{nombre}")

    # ---- conciliacion ----
    g = lambda t: spark.read.parquet(f"{r.gold}/{t}")
    v = g("fact_ventas")
    pagos = g("fact_pagos")
    metas = g("fact_meta_ventas")
    suma_lineas = v.agg(F.sum("total_linea")).first()[0]
    suma_cab = ok.agg(F.sum("total")).first()[0]
    resumen = [(t, g(t).count()) for t in salidas]
    resumen += [
        ("ventas_suma_lineas", float(suma_lineas)), ("ventas_suma_cabecera", float(suma_cab)),
        ("ventas_sin_dim_tienda", v.join(g("dim_tienda"), "tienda_key", "left_anti").count()),
        ("ventas_sin_dim_producto", v.join(g("dim_producto"), "producto_key", "left_anti").count()),
        ("ventas_sin_dim_canal", v.join(g("dim_canal"), "canal_key", "left_anti").count()),
        ("ventas_sin_dim_cliente", v.join(g("dim_cliente"), "cliente_key", "left_anti").count()),
        ("ventas_sin_dim_fecha", v.join(g("dim_fecha"), "fecha_key", "left_anti").count()),
        ("pagos_sin_dim_tienda", pagos.join(g("dim_tienda"), "tienda_key", "left_anti").count()),
        ("pagos_sin_dim_medio_pago", pagos.join(g("dim_medio_pago"), "medio_pago_key", "left_anti").count()),
        ("pagos_sin_dim_fecha", pagos.join(g("dim_fecha"), "fecha_key", "left_anti").count()),
        ("metas_sin_dim_tienda", metas.join(g("dim_tienda"), "tienda_key", "left_anti").count()),
        ("metas_descartadas", metas_descartadas),
        ("metas_nulas", metas.filter("meta_venta is null").count()),
        ("llaves_sustitutas_nulas", sum(
            g(t).filter(f"{k} is null").count()
            for t, k in (("dim_tienda", "tienda_key"), ("dim_producto", "producto_key"),
                         ("dim_canal", "canal_key"), ("dim_medio_pago", "medio_pago_key")))),
    ]
    for k, n in resumen:
        print(f"GOLD {k}: {n}")
    return dict(resumen)


if __name__ == "__main__":
    main()
