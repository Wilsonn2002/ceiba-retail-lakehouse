
"""Job Glue: Silver -> Gold.

Construye el modelo dimensional estrella,
las tablas de hechos y las validaciones
de integridad referencial.
"""

import sys

sys.path.insert(0, __file__.rsplit("jobs", 1)[0])

from pyspark.sql import functions as funciones

from ceiba_etl.common import escribir, get_spark, leer_rutas


MESES = {
    "ene": 1,
    "feb": 2,
    "mar": 3,
    "abr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dic": 12,
}


LLAVES_FACTURA = [
    "cod_tienda",
    "prefijo",
    "numero"
]


# ==================================================
# LLAVES SUSTITUTAS
# ==================================================

def llave(columna):

    return funciones.xxhash64(columna)


# ==================================================
# DIMENSION FECHA
# ==================================================

def dim_fecha(spark, festivos):

    fechas = spark.sql(
        """
        SELECT explode(
            sequence(
                to_date('2025-01-01'),
                to_date('2026-12-31'),
                interval 1 day
            )
        ) AS fecha
        """
    )

    festivos_agrupados = (

        festivos.select(

            funciones.to_date(
                funciones.substring("fecha", 1, 10)
            ).alias("fecha"),

            funciones.col(
                "nombre_del_festivo"
            ).alias("nombre")

        )

        .groupBy("fecha")

        .agg(

            funciones.concat_ws(

                " / ",

                funciones.sort_array(
                    funciones.collect_set("nombre")
                )

            ).alias("nombre_festivo")

        )

    )

    return (

        fechas.join(
            festivos_agrupados,
            "fecha",
            "left"
        )

        .select(

            funciones.date_format(
                "fecha",
                "yyyyMMdd"
            ).cast("int").alias("fecha_key"),

            "fecha",

            funciones.year("fecha").alias("anio"),

            funciones.quarter("fecha").alias("trimestre"),

            funciones.month("fecha").alias("mes"),

            funciones.date_format(
                "fecha", "yyyy-MM"
            ).alias("anio_mes"),

            funciones.dayofmonth("fecha").alias("dia"),

            funciones.dayofweek("fecha").alias("dia_semana"),

            funciones.dayofweek(
                "fecha"
            ).isin(1, 7).alias("es_fin_de_semana"),

            funciones.col(
                "nombre_festivo"
            ).isNotNull().alias("es_festivo"),

            "nombre_festivo",

        )

    )


# ==================================================
# NORMALIZACION DE METAS COMERCIALES
# ==================================================

def metas_largas(metas):

    columnas_meses = [

        columna

        for columna in metas.columns

        if columna not in (
            "codigo_tienda",
            "tienda"
        )

    ]

    pares = ", ".join(

        f"'{columna}', `{columna}`"

        for columna in columnas_meses

    )

    metas_por_mes = metas.select(

        funciones.col("codigo_tienda").alias("cod_tienda"),

        funciones.expr(

            f"stack({len(columnas_meses)}, {pares}) as (periodo, meta)"

        )

    )

    mapa_meses = funciones.create_map(

        *[

            elemento

            for nombre_mes, numero_mes in MESES.items()

            for elemento in (
                funciones.lit(nombre_mes),
                funciones.lit(numero_mes)
            )

        ]

    )

    return (

        metas_por_mes

        .withColumn(

            "mes",

            mapa_meses[
                funciones.split("periodo", "_")[0]
            ]

        )

        .withColumn(

            "anio",

            funciones.lit(2000) +
            funciones.split("periodo", "_")[1].cast("int")

        )

        .withColumn(

            "meta_venta",

            funciones.regexp_replace(
                "meta", ",", ""
            ).cast("decimal(18,2)")

        )

        .select(

            "cod_tienda",

            "anio",

            "mes",

            (
                funciones.col("anio") * 100 +
                funciones.col("mes")
            ).alias("anio_mes_key"),

            "meta_venta",

        )

        .filter(

            funciones.col("cod_tienda").isNotNull() &

            funciones.col("meta_venta").isNotNull()

        )

    )


# ==================================================
# PROCESAMIENTO PRINCIPAL
# ==================================================

def main(argv=None):

    rutas = leer_rutas(argv)

    spark = get_spark("ceiba-gold")

    def leer_silver(tabla):

        return spark.read.parquet(
            f"{rutas.silver}/{tabla}"
        )

    # --------------------------------------------------
    # FACTURAS VALIDAS
    # --------------------------------------------------

    facturas = leer_silver("factura")

    facturas_validas = facturas.filter(

        ~funciones.col("es_anulada")

    )

    # --------------------------------------------------
    # DIMENSION TIENDA
    # --------------------------------------------------

    geografia = leer_silver(
        "divipola_geografia"
    ).select(

        funciones.lpad(
            funciones.col("codigo_municipio"),
            5,
            "0"
        ).alias("cod_municipio_dane"),

        "nombre_departamento",
        "nombre_municipio",
        "region",

    )

    dimension_tienda = (

        leer_silver("tienda")

        .join(
            geografia,
            "cod_municipio_dane",
            "left"
        )

        .select(

            llave("cod_tienda").alias("tienda_key"),

            "cod_tienda",

            funciones.col("nombre").alias("nombre_tienda"),

            "formato",
            "cod_zona",
            "cod_municipio_dane",
            "nombre_municipio",
            "nombre_departamento",
            "region",
            "latitud",
            "longitud",
            "area_venta_m2",
            "estado",
            "fecha_apertura",
            "fecha_cierre",

        )

    )

    # --------------------------------------------------
    # DIMENSION PRODUCTO
    # --------------------------------------------------

    categorias = leer_silver("categoria").select(

        "cod_categoria",

        funciones.col("nombre").alias("categoria"),

        "cod_categoria_padre",

        funciones.col("nivel").alias("nivel_categoria"),

    )

    marcas = leer_silver("marca").select(

        "cod_marca",

        funciones.col("nombre").alias("marca"),

        "es_marca_propia",

    )

    dimension_producto = (

        leer_silver("producto")

        .join(
            categorias,
            "cod_categoria",
            "left"
        )

        .join(
            marcas,
            "cod_marca",
            "left"
        )

        .select(

            llave("sku").alias("producto_key"),

            "sku",
            "ean13",
            "descripcion",
            "cod_categoria",
            "categoria",
            "cod_categoria_padre",
            "cod_marca",
            "marca",
            "es_marca_propia",
            "unidad_medida",
            "contenido",
            "es_granel",
            "tarifa_iva",
            "activo",

        )

    )

    # --------------------------------------------------
    # DIMENSION CLIENTE
    # --------------------------------------------------

    dimension_cliente = leer_silver(
        "cliente"
    ).select(

        "cliente_key",

        "tipo_documento",

        "numero_documento",

        funciones.coalesce(

            "razon_social",

            funciones.concat_ws(
                " ",
                "nombres",
                "apellidos"
            )

        ).alias("nombre_cliente"),

        (
            funciones.col("tipo_documento") == "NIT"
        ).alias("es_empresa"),

        "genero",

        "fecha_nacimiento",

        "cod_municipio_dane",

        "municipio_valido",

        "autoriza_datos",

    )

    consumidor_final = spark.range(1).select(

        funciones.lit(0)
        .cast("long").alias("cliente_key"),

        funciones.lit("NA").alias("tipo_documento"),

        funciones.lit("0").alias("numero_documento"),

        funciones.lit("Consumidor final").alias("nombre_cliente"),

        funciones.lit(False).alias("es_empresa"),

        funciones.lit(None).cast("string").alias("genero"),

        funciones.lit(None).cast("date").alias("fecha_nacimiento"),

        funciones.lit(None).cast("string").alias("cod_municipio_dane"),

        funciones.lit(None).cast("boolean").alias("municipio_valido"),

        funciones.lit(None).cast("boolean").alias("autoriza_datos"),

    )

    dimension_cliente = dimension_cliente.unionByName(
        consumidor_final
    )

    # --------------------------------------------------
    # CABECERAS DE FACTURAS
    # --------------------------------------------------

    fecha_hora_colombia = funciones.from_utc_timestamp(

        "fecha_hora",

        "America/Bogota"

    )

    cabeceras = facturas_validas.select(

        *LLAVES_FACTURA,

        llave("cod_tienda").alias("tienda_key"),

        funciones.date_format(

            fecha_hora_colombia,

            "yyyyMMdd"

        ).cast("int").alias("fecha_key"),

        funciones.hour(
            fecha_hora_colombia
        ).alias("hora"),

        "cod_canal",

        llave("cod_canal").alias("canal_key"),

        "cliente_key",

        "es_contingencia",

        "fuente",

    )

    # --------------------------------------------------
    # DETALLES DE VENTAS
    # --------------------------------------------------

    detalles = leer_silver(
        "detalle_factura"
    ).select(

        *LLAVES_FACTURA,

        "linea",

        "sku",

        llave("sku").alias("producto_key"),

        "cantidad",

        "precio_unitario",

        "descuento_linea",

        "iva_linea",

        "total_linea",

    )

    # --------------------------------------------------
    # TABLA DE HECHOS VENTAS
    # --------------------------------------------------

    hechos_ventas = (

        cabeceras.join(

            detalles,

            LLAVES_FACTURA,

            "inner"

        )

        .select(

            "tienda_key",
            "cod_tienda",
            "prefijo",
            "numero",
            "linea",
            "fecha_key",
            "hora",
            "canal_key",
            "cod_canal",
            "cliente_key",
            "producto_key",
            "sku",
            "cantidad",
            "precio_unitario",
            "descuento_linea",
            "iva_linea",
            "total_linea",
            "es_contingencia",
            "fuente",

        )

    )

    # --------------------------------------------------
    # TABLA DE HECHOS PAGOS
    # --------------------------------------------------

    hechos_pagos = (

        cabeceras.join(

            leer_silver("pago_factura"),

            LLAVES_FACTURA,

            "inner"

        )

        .select(

            "tienda_key",
            "cod_tienda",
            "prefijo",
            "numero",
            "secuencia",
            "fecha_key",

            llave(
                "cod_medio_pago"
            ).alias("medio_pago_key"),

            "cod_medio_pago",
            "valor",
            "franquicia",
            "cuotas",

        )

    )

    # --------------------------------------------------
    # TABLA DE METAS COMERCIALES
    # --------------------------------------------------

    metas = metas_largas(
        leer_silver("metas_venta")
    )

    metas_descartadas = metas.join(

        dimension_tienda.select("cod_tienda"),

        "cod_tienda",

        "left_anti"

    ).count()

    metas = metas.join(

        dimension_tienda.select("cod_tienda"),

        "cod_tienda",

        "left_semi"

    )

    # --------------------------------------------------
    # DIMENSIONES Y HECHOS FINALES
    # --------------------------------------------------

    salidas = {

        "dim_fecha": dim_fecha(
            spark,
            leer_silver("festivos_colombia")
        ),

        "dim_tienda": dimension_tienda,

        "dim_producto": dimension_producto,

        "dim_cliente": dimension_cliente,

        "dim_canal": leer_silver(
            "canal_venta"
        ).select(

            llave("cod_canal").alias("canal_key"),
            "cod_canal",
            "nombre",
            "es_digital"

        ),

        "dim_medio_pago": leer_silver(
            "medio_pago"
        ).select(

            llave("cod_medio_pago").alias("medio_pago_key"),
            "cod_medio_pago",
            "nombre",
            "tipo"

        ),

        "fact_ventas": hechos_ventas,

        "fact_pagos": hechos_pagos,

        "fact_meta_ventas": metas.withColumn(

            "tienda_key",

            llave("cod_tienda")

        ).select(

            "tienda_key",
            "cod_tienda",
            "anio",
            "mes",
            "anio_mes_key",
            "meta_venta",

        ),

    }

    # --------------------------------------------------
    # ESCRITURA DE LAS TABLAS GOLD
    # --------------------------------------------------

    for nombre_tabla, dataframe in salidas.items():

        escribir(
            dataframe,
            f"{rutas.gold}/{nombre_tabla}"
        )

    # --------------------------------------------------
    # VALIDACION DE RESULTADOS
    # --------------------------------------------------

    def leer_gold(tabla):

        return spark.read.parquet(
            f"{rutas.gold}/{tabla}"
        )

    ventas_gold = leer_gold("fact_ventas")

    pagos_gold = leer_gold("fact_pagos")

    metas_gold = leer_gold("fact_meta_ventas")

    suma_lineas = ventas_gold.agg(

        funciones.sum("total_linea")

    ).first()[0]

    suma_cabeceras = facturas_validas.agg(

        funciones.sum("total")

    ).first()[0]

    resumen = [

        (
            tabla,
            leer_gold(tabla).count()
        )

        for tabla in salidas

    ]

    resumen += [

        (
            "ventas_suma_lineas",
            float(suma_lineas or 0)
        ),

        (
            "ventas_suma_cabecera",
            float(suma_cabeceras or 0)
        ),

        (
            "ventas_sin_dim_tienda",

            ventas_gold.join(
                leer_gold("dim_tienda"),
                "tienda_key",
                "left_anti"
            ).count()

        ),

        (
            "ventas_sin_dim_producto",

            ventas_gold.join(
                leer_gold("dim_producto"),
                "producto_key",
                "left_anti"
            ).count()

        ),

        (
            "ventas_sin_dim_canal",

            ventas_gold.join(
                leer_gold("dim_canal"),
                "canal_key",
                "left_anti"
            ).count()

        ),

        (
            "ventas_sin_dim_cliente",

            ventas_gold.join(
                leer_gold("dim_cliente"),
                "cliente_key",
                "left_anti"
            ).count()

        ),

        (
            "ventas_sin_dim_fecha",

            ventas_gold.join(
                leer_gold("dim_fecha"),
                "fecha_key",
                "left_anti"
            ).count()

        ),

        (
            "pagos_sin_dim_tienda",

            pagos_gold.join(
                leer_gold("dim_tienda"),
                "tienda_key",
                "left_anti"
            ).count()

        ),

        (
            "pagos_sin_dim_medio_pago",

            pagos_gold.join(
                leer_gold("dim_medio_pago"),
                "medio_pago_key",
                "left_anti"
            ).count()

        ),

        (
            "pagos_sin_dim_fecha",

            pagos_gold.join(
                leer_gold("dim_fecha"),
                "fecha_key",
                "left_anti"
            ).count()

        ),

        (
            "metas_sin_dim_tienda",

            metas_gold.join(
                leer_gold("dim_tienda"),
                "tienda_key",
                "left_anti"
            ).count()

        ),

        (
            "metas_descartadas",
            metas_descartadas

        ),

        (
            "metas_nulas",

            metas_gold.filter(
                "meta_venta is null"
            ).count()

        ),

        (
            "llaves_sustitutas_nulas",

            sum(

                leer_gold(tabla).filter(

                    f"{llave_sustituta} is null"

                ).count()

                for tabla, llave_sustituta in (

                    ("dim_tienda", "tienda_key"),

                    ("dim_producto", "producto_key"),

                    ("dim_canal", "canal_key"),

                    ("dim_medio_pago", "medio_pago_key"),

                )

            )

        ),

    ]

    print(f"GOLD incluir_lote_03: {rutas.incluir_lote_03}")

    for indicador, valor in resumen:

        print(f"GOLD {indicador}: {valor}")

    return dict(resumen)


if __name__ == "__main__":

    main()
