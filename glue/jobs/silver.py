
"""Job Glue: Bronze -> Silver.

Normaliza las fuentes de datos, elimina duplicados,
valida la integridad e incorpora los lotes comerciales.
"""

import sys

sys.path.insert(0, __file__.rsplit("jobs", 1)[0])

from pyspark.sql import functions as funciones

from ceiba_etl.common import escribir, get_spark, leer_rutas

from ceiba_etl.silver_rules import (
    RANK_FUENTE,
    marcar_factura,
    normalizar_documento,
    tomar_de_fuente_ganadora,
    ts_csv,
    ultima_version,
    vacio_a_nulo,
)


LLAVES_FACTURA = ["cod_tienda", "prefijo", "numero"]
LLAVES_DETALLE = LLAVES_FACTURA + ["linea"]
LLAVES_PAGO = LLAVES_FACTURA + ["secuencia"]
LLAVES_CLIENTE = ["tipo_documento", "numero_documento"]


# ==================================================
# FUNCIONES DE NORMALIZACION
# ==================================================

def booleano(columna):

    return funciones.lower(
        funciones.trim(funciones.col(columna))
    ).isin("t", "true", "1").cast("boolean")


def normalizar_lote_03(dataframe):

    return dataframe.toDF(
        *[columna.lower() for columna in dataframe.columns]
    )


def decimal_regional(columna):

    return funciones.regexp_replace(
        funciones.trim(funciones.col(columna)),
        ",",
        "."
    )


def fecha_regional(expresion):

    fecha = funciones.to_timestamp(
        expresion,
        "dd/MM/yyyy HH:mm:ss"
    )

    return funciones.date_format(
        funciones.to_utc_timestamp(
            fecha,
            "America/Bogota"
        ),
        "yyyy-MM-dd HH:mm:ss"
    )


# ==================================================
# FACTURAS
# ==================================================

def factura_texto(dataframe, fuente):

    facturas_normalizadas = dataframe.select(

        vacio_a_nulo("cod_tienda").alias("cod_tienda"),

        vacio_a_nulo("prefijo").alias("prefijo"),

        funciones.col("numero").cast("long").alias("numero"),

        vacio_a_nulo("cufe").alias("cufe"),

        ts_csv("fecha_hora").alias("fecha_hora"),

        funciones.col("num_caja").cast("int").alias("num_caja"),

        vacio_a_nulo("cod_canal").alias("cod_canal"),

        vacio_a_nulo("cliente_tipo_doc").alias("cliente_tipo_doc"),

        vacio_a_nulo("cliente_num_doc").alias("cliente_num_doc"),

        *[
            funciones.col(columna)
            .cast("decimal(18,2)")
            .alias(columna)

            for columna in (
                "subtotal",
                "descuento",
                "iva",
                "total"
            )
        ],

        vacio_a_nulo("estado").alias("estado"),

        ts_csv("updated_at").alias("updated_at"),

    ).withColumn(
        "src_rank",
        funciones.lit(RANK_FUENTE[fuente])
    ).withColumn(
        "fuente",
        funciones.lit(fuente)
    )

    return normalizar_documento(
        facturas_normalizadas,
        "cliente_tipo_doc",
        "cliente_num_doc"
    )


# ==================================================
# DETALLES DE FACTURA
# ==================================================

def detalle_texto(dataframe, fuente):

    return dataframe.select(

        vacio_a_nulo("cod_tienda").alias("cod_tienda"),

        vacio_a_nulo("prefijo").alias("prefijo"),

        funciones.col("numero").cast("long").alias("numero"),

        funciones.col("linea").cast("int").alias("linea"),

        vacio_a_nulo("sku").alias("sku"),

        funciones.col("cantidad")
        .cast("decimal(18,3)")
        .alias("cantidad"),

        funciones.col("precio_unitario")
        .cast("decimal(18,2)")
        .alias("precio_unitario"),

        funciones.coalesce(
            funciones.col("descuento_linea").cast("decimal(18,2)"),
            funciones.lit(0).cast("decimal(18,2)")
        ).alias("descuento_linea"),

        funciones.col("iva_linea")
        .cast("decimal(18,2)")
        .alias("iva_linea"),

        funciones.col("total_linea")
        .cast("decimal(18,2)")
        .alias("total_linea"),

    ).withColumn(
        "src_rank",
        funciones.lit(RANK_FUENTE[fuente])
    )


# ==================================================
# PAGOS
# ==================================================

def pago_texto(dataframe, fuente):

    return dataframe.select(

        vacio_a_nulo("cod_tienda").alias("cod_tienda"),

        vacio_a_nulo("prefijo").alias("prefijo"),

        funciones.col("numero").cast("long").alias("numero"),

        funciones.col("secuencia").cast("int").alias("secuencia"),

        vacio_a_nulo("cod_medio_pago").alias("cod_medio_pago"),

        funciones.col("valor")
        .cast("decimal(18,2)")
        .alias("valor"),

        vacio_a_nulo("franquicia").alias("franquicia"),

        funciones.col("cuotas").cast("int").alias("cuotas"),

        vacio_a_nulo("num_autorizacion").alias("num_autorizacion"),

    ).withColumn(
        "src_rank",
        funciones.lit(RANK_FUENTE[fuente])
    )


# ==================================================
# CLIENTES
# ==================================================

def cliente_texto(dataframe, fuente):

    clientes_normalizados = dataframe.select(

        vacio_a_nulo("tipo_documento").alias("tipo_documento"),

        vacio_a_nulo("numero_documento").alias("numero_documento"),

        vacio_a_nulo("nombres").alias("nombres"),

        vacio_a_nulo("apellidos").alias("apellidos"),

        vacio_a_nulo("razon_social").alias("razon_social"),

        funciones.lower(vacio_a_nulo("email")).alias("email"),

        vacio_a_nulo("celular").alias("celular"),

        funciones.to_date(
            funciones.col("fecha_nacimiento")
        ).alias("fecha_nacimiento"),

        vacio_a_nulo("genero").alias("genero"),

        funciones.lpad(
            vacio_a_nulo("cod_municipio_dane"),
            5,
            "0"
        ).alias("cod_municipio_dane"),

        booleano("autoriza_datos").alias("autoriza_datos"),

        ts_csv("fecha_registro").alias("fecha_registro"),

        ts_csv("updated_at").alias("updated_at"),

    ).withColumn(
        "src_rank",
        funciones.lit(RANK_FUENTE[fuente])
    )

    return normalizar_documento(
        clientes_normalizados,
        "tipo_documento",
        "numero_documento"
    )


# ==================================================
# NORMALIZACION DEL LOTE 02 - JSON
# ==================================================

def l2_factura(dataframe):

    def como_texto(columna):
        return funciones.col(columna).cast("string")

    return dataframe.select(

        como_texto("codTienda").alias("cod_tienda"),
        como_texto("prefijo").alias("prefijo"),
        como_texto("numero").alias("numero"),
        como_texto("cufe").alias("cufe"),
        como_texto("fechaHora").alias("fecha_hora"),
        como_texto("numCaja").alias("num_caja"),
        como_texto("codCanal").alias("cod_canal"),
        como_texto("clienteTipoDoc").alias("cliente_tipo_doc"),
        como_texto("clienteNumDoc").alias("cliente_num_doc"),
        como_texto("subtotal").alias("subtotal"),
        como_texto("descuento").alias("descuento"),
        como_texto("iva").alias("iva"),
        como_texto("total").alias("total"),
        como_texto("estado").alias("estado"),
        como_texto("updatedAt").alias("updated_at"),
    )


def l2_detalle(dataframe):

    detalles = dataframe.select(

        funciones.col("codTienda").cast("string").alias("cod_tienda"),

        funciones.col("prefijo").cast("string").alias("prefijo"),

        funciones.col("numero").cast("string").alias("numero"),

        funciones.explode("detalle").alias("elemento_json"),

    )

    def como_texto(columna):

        return funciones.col(
            f"elemento_json.{columna}"
        ).cast("string")

    return detalles.select(

        "cod_tienda",
        "prefijo",
        "numero",

        como_texto("linea").alias("linea"),
        como_texto("sku").alias("sku"),
        como_texto("cantidad").alias("cantidad"),
        como_texto("precioUnitario").alias("precio_unitario"),
        como_texto("descuentoLinea").alias("descuento_linea"),
        como_texto("ivaLinea").alias("iva_linea"),
        como_texto("totalLinea").alias("total_linea"),
    )


def l2_pago(dataframe):

    pagos = dataframe.select(

        funciones.col("codTienda").cast("string").alias("cod_tienda"),

        funciones.col("prefijo").cast("string").alias("prefijo"),

        funciones.col("numero").cast("string").alias("numero"),

        funciones.explode_outer("pagos").alias("elemento_json"),

    ).filter(
        funciones.col("elemento_json").isNotNull()
    )

    def como_texto(columna):

        return funciones.col(
            f"elemento_json.{columna}"
        ).cast("string")

    return pagos.select(

        "cod_tienda",
        "prefijo",
        "numero",

        como_texto("secuencia").alias("secuencia"),
        como_texto("codMedioPago").alias("cod_medio_pago"),
        como_texto("valor").alias("valor"),
        como_texto("franquicia").alias("franquicia"),
        como_texto("cuotas").alias("cuotas"),
        como_texto("numAutorizacion").alias("num_autorizacion"),
    )


def l2_cliente(dataframe):

    def como_texto(columna):

        return funciones.col(columna).cast("string")

    return dataframe.select(

        como_texto("tipoDocumento").alias("tipo_documento"),
        como_texto("numeroDocumento").alias("numero_documento"),
        como_texto("nombres").alias("nombres"),
        como_texto("apellidos").alias("apellidos"),
        como_texto("razonSocial").alias("razon_social"),
        como_texto("email").alias("email"),
        como_texto("celular").alias("celular"),
        como_texto("fechaNacimiento").alias("fecha_nacimiento"),
        como_texto("genero").alias("genero"),
        como_texto("codMunicipioDane").alias("cod_municipio_dane"),
        como_texto("autorizaDatos").alias("autoriza_datos"),
        como_texto("fechaRegistro").alias("fecha_registro"),
        como_texto("updatedAt").alias("updated_at"),
    )


# ==================================================
# NORMALIZACION DEL LOTE 03 - CSV REGIONAL
# ==================================================

def l3_factura(dataframe):

    dataframe = normalizar_lote_03(dataframe)

    fecha_hora = funciones.concat_ws(
        " ",
        funciones.trim(funciones.col("fecha")),
        funciones.trim(funciones.col("hora"))
    )

    return dataframe.select(

        funciones.col("tienda").alias("cod_tienda"),

        "prefijo",

        funciones.col("nro_factura").alias("numero"),

        "cufe",

        fecha_regional(fecha_hora).alias("fecha_hora"),

        funciones.col("caja").alias("num_caja"),

        funciones.col("canal").alias("cod_canal"),

        funciones.col("tipo_doc_cliente").alias("cliente_tipo_doc"),

        funciones.col("doc_cliente").alias("cliente_num_doc"),

        decimal_regional("vr_bruto").alias("subtotal"),

        decimal_regional("vr_descuento").alias("descuento"),

        decimal_regional("vr_iva").alias("iva"),

        decimal_regional("vr_total").alias("total"),

        funciones.when(
            funciones.upper(funciones.trim(funciones.col("estado"))) == "ANULADA",
            "A"
        ).when(
            funciones.upper(funciones.trim(funciones.col("estado"))) == "EMITIDA",
            "E"
        ).otherwise(
            funciones.col("estado")
        ).alias("estado"),

        fecha_regional(
            funciones.trim(funciones.col("fecha_modificacion"))
        ).alias("updated_at"),

    )


def l3_detalle(dataframe):

    dataframe = normalizar_lote_03(dataframe)

    return dataframe.select(

        funciones.col("tienda").alias("cod_tienda"),

        "prefijo",

        funciones.col("nro_factura").alias("numero"),

        "linea",

        "sku",

        decimal_regional("cantidad").alias("cantidad"),

        decimal_regional("precio_unitario").alias("precio_unitario"),

        decimal_regional("descuento").alias("descuento_linea"),

        decimal_regional("iva").alias("iva_linea"),

        decimal_regional("total").alias("total_linea"),

    )


def l3_pago(dataframe):

    dataframe = normalizar_lote_03(dataframe)

    return dataframe.select(

        funciones.col("tienda").alias("cod_tienda"),

        "prefijo",

        funciones.col("nro_factura").alias("numero"),

        "secuencia",

        funciones.col("medio_pago").alias("cod_medio_pago"),

        decimal_regional("valor").alias("valor"),

        "franquicia",

        "cuotas",

        funciones.col("autorizacion").alias("num_autorizacion"),

    )


# ==================================================
# CATALOGOS Y DIMENSIONES
# ==================================================

TIPOS_DIMENSIONES = {

    "tienda": {
        "latitud": "decimal(10,6)",
        "longitud": "decimal(10,6)",
        "area_venta_m2": "decimal(12,2)",
        "fecha_apertura": "date",
        "fecha_cierre": "date",
        "updated_at": "timestamp",
    },

    "producto": {
        "contenido": "decimal(12,3)",
        "tarifa_iva": "decimal(5,2)",
        "fecha_creacion": "date",
    },

    "precio_producto": {
        "vigente_desde": "date",
        "vigente_hasta": "date",
        "precio_venta": "decimal(18,2)",
    },

    "horario_tienda": {
        "dia_semana": "int",
        "vigente_desde": "date",
        "vigente_hasta": "date",
    },

    "caja": {
        "num_caja": "int",
    },

    "categoria": {
        "nivel": "int",
    },
}


BOOLEANOS = {

    "producto": ["es_granel", "activo"],
    "caja": ["activa"],
    "canal_venta": ["es_digital"],
    "marca": ["es_marca_propia"],
    "zona_comercial": ["activa"],
    "horario_tienda": ["es_24h"],
}


def dimension(dataframe, tabla):

    dataframe = dataframe.drop(
        "_fuente",
        "_lote",
        "_archivo",
        "_ingestado_en"
    )

    for columna in dataframe.columns:

        dataframe = dataframe.withColumn(
            columna,
            vacio_a_nulo(columna)
        )

    for columna, tipo in TIPOS_DIMENSIONES.get(tabla, {}).items():

        if tipo == "timestamp":

            dataframe = dataframe.withColumn(
                columna,
                ts_csv(columna)
            )

        else:

            dataframe = dataframe.withColumn(
                columna,
                funciones.col(columna).cast(tipo)
            )

    for columna in BOOLEANOS.get(tabla, []):

        dataframe = dataframe.withColumn(
            columna,
            booleano(columna)
        )

    return dataframe


def integrar_novedades(original, novedades, tabla, llaves):

    novedades = normalizar_lote_03(novedades)

    if tabla == "tienda":

        for columna in ("latitud", "longitud", "area_venta_m2"):

            novedades = novedades.withColumn(
                columna,
                decimal_regional(columna)
            )

    original = dimension(original, tabla).withColumn(
        "src_rank",
        funciones.lit(0)
    )

    novedades = dimension(novedades, tabla).withColumn(
        "src_rank",
        funciones.lit(3)
    )

    dataframe = original.unionByName(novedades)

    if tabla == "tienda":

        dataframe = ultima_version(
            dataframe,
            llaves,
            ("updated_at", "src_rank")
        )

    else:

        dataframe = ultima_version(
            dataframe,
            llaves,
            ("src_rank",)
        )

    return dataframe.drop("src_rank")


# ==================================================
# PROCESAMIENTO PRINCIPAL
# ==================================================

def main(argv=None):

    rutas = leer_rutas(argv)

    spark = get_spark("ceiba-silver")

    def leer_bronze(tabla):

        return spark.read.parquet(
            f"{rutas.bronze}/{tabla}"
        )

    # --------------------------------------------------
    # FACTURAS
    # --------------------------------------------------

    facturas_entrada = (

        factura_texto(
            leer_bronze("oltp/factura"),
            "oltp"
        ).unionByName(

            factura_texto(
                leer_bronze("lote_01/facturas"),
                "lote_01"
            )

        ).unionByName(

            factura_texto(
                l2_factura(
                    leer_bronze("lote_02/ventas")
                ),
                "lote_02"
            )

        )

    )

    if rutas.incluir_lote_03:

        facturas_entrada = facturas_entrada.unionByName(

            factura_texto(

                l3_factura(
                    leer_bronze("lote_03/ventas")
                ),

                "lote_03"
            )
        )

    facturas_ganadoras = marcar_factura(

        ultima_version(
            facturas_entrada,
            LLAVES_FACTURA
        )

    ).cache()

    # --------------------------------------------------
    # DETALLES
    # --------------------------------------------------

    detalles_entrada = (

        detalle_texto(
            leer_bronze("oltp/detalle_factura"),
            "oltp"
        ).unionByName(

            detalle_texto(
                leer_bronze("lote_01/detalle_factura"),
                "lote_01"
            )

        ).unionByName(

            detalle_texto(
                l2_detalle(
                    leer_bronze("lote_02/ventas")
                ),
                "lote_02"
            )

        )

    )

    if rutas.incluir_lote_03:

        detalles_entrada = detalles_entrada.unionByName(

            detalle_texto(

                l3_detalle(
                    leer_bronze("lote_03/detalle_factura")
                ),

                "lote_03"
            )
        )

    detalles = tomar_de_fuente_ganadora(

        detalles_entrada,

        facturas_ganadoras,

        LLAVES_FACTURA,

    ).dropDuplicates(LLAVES_DETALLE)

    # --------------------------------------------------
    # PAGOS
    # --------------------------------------------------

    pagos_entrada = (

        pago_texto(
            leer_bronze("oltp/pago_factura"),
            "oltp"
        ).unionByName(

            pago_texto(
                leer_bronze("lote_01/pagos_factura"),
                "lote_01"
            )

        ).unionByName(

            pago_texto(
                l2_pago(
                    leer_bronze("lote_02/ventas")
                ),
                "lote_02"
            )

        )

    )

    if rutas.incluir_lote_03:

        pagos_entrada = pagos_entrada.unionByName(

            pago_texto(

                l3_pago(
                    leer_bronze("lote_03/pagos_factura")
                ),

                "lote_03"
            )
        )

    pagos = tomar_de_fuente_ganadora(

        pagos_entrada,

        facturas_ganadoras,

        LLAVES_FACTURA,

    ).dropDuplicates(LLAVES_PAGO)

    # --------------------------------------------------
    # CLIENTES
    # --------------------------------------------------

    clientes_entrada = (

        cliente_texto(
            leer_bronze("oltp/cliente"),
            "oltp"
        ).unionByName(

            cliente_texto(
                leer_bronze("lote_01/clientes"),
                "lote_01"
            )

        ).unionByName(

            cliente_texto(
                l2_cliente(
                    leer_bronze("lote_02/clientes")
                ),
                "lote_02"
            )

        )

    )

    if rutas.incluir_lote_03:

        clientes_entrada = clientes_entrada.unionByName(

            cliente_texto(

                normalizar_lote_03(
                    leer_bronze("lote_03/clientes")
                ),

                "lote_03"
            )
        )

    divipola = leer_bronze(
        "catalogos/divipola_geografia"
    ).select(

        funciones.lpad(
            funciones.trim(funciones.col("codigo_municipio")),
            5,
            "0"
        ).alias("_mun")

    ).distinct()

    clientes = (

        ultima_version(
            clientes_entrada,
            LLAVES_CLIENTE
        )

        .join(

            divipola,

            funciones.col("cod_municipio_dane") ==
            funciones.col("_mun"),

            "left"

        )

        .withColumn(

            "municipio_valido",

            funciones.when(
                funciones.col("cod_municipio_dane").isNull(),
                None
            ).otherwise(
                funciones.col("_mun").isNotNull()
            )

        )

        .drop("_mun")

        .withColumn(

            "cliente_key",

            funciones.xxhash64(
                "tipo_documento",
                "numero_documento"
            )

        )

    )

    # --------------------------------------------------
    # GUARDAR TABLAS PRINCIPALES
    # --------------------------------------------------

    escribir(
        facturas_ganadoras,
        f"{rutas.silver}/factura"
    )

    escribir(
        detalles,
        f"{rutas.silver}/detalle_factura"
    )

    escribir(
        pagos,
        f"{rutas.silver}/pago_factura"
    )

    escribir(
        clientes,
        f"{rutas.silver}/cliente"
    )

    # --------------------------------------------------
    # NOVEDADES Y CATALOGOS
    # --------------------------------------------------

    configuracion_novedades = {

        "tienda": (
            "novedades_tiendas",
            ["cod_tienda"]
        ),

        "caja": (
            "novedades_cajas",
            ["cod_tienda", "num_caja"]
        ),

        "horario_tienda": (
            "novedades_horarios",
            ["cod_tienda", "dia_semana", "vigente_desde"]
        ),

    }

    tablas_dimension = [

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
    ]

    for tabla in tablas_dimension:

        dataframe_original = leer_bronze(
            f"oltp/{tabla}"
        )

        if rutas.incluir_lote_03 and tabla in configuracion_novedades:

            nombre_novedades, llaves = configuracion_novedades[tabla]

            dataframe = integrar_novedades(

                dataframe_original,

                leer_bronze(
                    f"lote_03/{nombre_novedades}"
                ),

                tabla,

                llaves,

            )

        else:

            dataframe = dimension(
                dataframe_original,
                tabla
            )

        escribir(
            dataframe,
            f"{rutas.silver}/{tabla}"
        )

    for catalogo in (
        "divipola_geografia",
        "festivos_colombia",
        "metas_venta"
    ):

        dataframe = leer_bronze(
            f"catalogos/{catalogo}"
        ).drop(
            "_fuente",
            "_lote",
            "_archivo",
            "_ingestado_en"
        )

        escribir(
            dataframe,
            f"{rutas.silver}/{catalogo}"
        )

    # --------------------------------------------------
    # REPORTE DE CALIDAD
    # --------------------------------------------------

    facturas_silver = spark.read.parquet(
        f"{rutas.silver}/factura"
    )

    detalles_silver = spark.read.parquet(
        f"{rutas.silver}/detalle_factura"
    )

    pagos_silver = spark.read.parquet(
        f"{rutas.silver}/pago_factura"
    )

    clientes_silver = spark.read.parquet(
        f"{rutas.silver}/cliente"
    )

    total_facturas_entrada = facturas_entrada.count()

    total_facturas_silver = facturas_silver.count()

    reporte = [

        (
            "factura_entrada",
            total_facturas_entrada
        ),

        (
            "factura_silver",
            total_facturas_silver
        ),

        (
            "factura_duplicadas_eliminadas",
            total_facturas_entrada - total_facturas_silver
        ),

        (
            "factura_anuladas",
            facturas_silver.filter("es_anulada").count()
        ),

        (
            "factura_contingencia",
            facturas_silver.filter("es_contingencia").count()
        ),

        (
            "factura_consumidor_final",
            facturas_silver.filter("cliente_key = 0").count()
        ),

        (
            "factura_ganada_oltp",
            facturas_silver.filter("fuente = 'oltp'").count()
        ),

        (
            "factura_ganada_lote_01",
            facturas_silver.filter("fuente = 'lote_01'").count()
        ),

        (
            "factura_ganada_lote_02",
            facturas_silver.filter("fuente = 'lote_02'").count()
        ),

        (
            "factura_ganada_lote_03",
            facturas_silver.filter("fuente = 'lote_03'").count()
        ),

        (
            "detalle_silver",
            detalles_silver.count()
        ),

        (
            "pago_silver",
            pagos_silver.count()
        ),

        (
            "fecha_hora_nula",
            facturas_silver.filter("fecha_hora is null").count()
        ),

        (
            "cliente_entrada",
            clientes_entrada.count()
        ),

        (
            "cliente_silver",
            clientes_silver.count()
        ),

        (
            "cliente_municipio_invalido",
            clientes_silver.filter("municipio_valido = false").count()
        ),

        (
            "cliente_municipio_nulo",
            clientes_silver.filter("cod_municipio_dane is null").count()
        ),

        (
            "detalle_sin_factura",

            detalles_silver.join(
                facturas_silver,
                LLAVES_FACTURA,
                "left_anti"
            ).count()
        ),

        (
            "factura_sin_detalle",

            facturas_silver.join(
                detalles_silver.select(*LLAVES_FACTURA).distinct(),
                LLAVES_FACTURA,
                "left_anti"
            ).count()
        ),

    ]

    dataframe_reporte = spark.createDataFrame(
        reporte,
        ["regla", "filas"]
    )

    escribir(
        dataframe_reporte.coalesce(1),
        f"{rutas.silver}/_reporte_calidad"
    )

    print(f"SILVER incluir_lote_03: {rutas.incluir_lote_03}")

    for regla, cantidad_filas in reporte:

        print(f"SILVER {regla}: {cantidad_filas}")

    facturas_ganadoras.unpersist()

    return dict(reporte)


if __name__ == "__main__":

    main()
