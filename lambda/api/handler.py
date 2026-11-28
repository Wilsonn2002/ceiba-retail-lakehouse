"""API REST de ventas (AWS Lambda + API Gateway HTTP API) sobre el Data Warehouse en Neon.

Rutas:
  GET /salud                                      -> {"estado": "ok"}
  GET /ventas/mensuales?anio_mes=2026-08&limite=20 -> ventas por tienda de un mes, contra la meta

La cadena de conexion nunca esta en el codigo: se lee de Secrets Manager (DW_SECRET_ID)
o, solo para pruebas locales, de la variable DW_URL.
"""
import json
import os
import re
from decimal import Decimal

_CONEXION = None
CORS = {"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"}

SQL_MENSUAL = """
SELECT cod_tienda, nombre_tienda, nombre_departamento, region,
       venta_total, facturas, meta_venta,
       CASE WHEN meta_venta > 0 THEN round(venta_total / meta_venta * 100, 1) END AS cumplimiento_pct
FROM dw.v_ventas_mensuales
WHERE anio_mes = %s
ORDER BY venta_total DESC
LIMIT %s
"""


def _url_dw() -> str:
    if os.environ.get("DW_URL"):
        return os.environ["DW_URL"]
    import boto3  # incluido en el runtime de Lambda

    s = boto3.client("secretsmanager").get_secret_value(SecretId=os.environ["DW_SECRET_ID"])
    return s["SecretString"]


def _conexion():
    """Reutiliza la conexion entre invocaciones del mismo contenedor."""
    global _CONEXION
    import psycopg

    if _CONEXION is None or _CONEXION.closed:
        _CONEXION = psycopg.connect(_url_dw(), autocommit=True, connect_timeout=10)
    return _CONEXION


def _json(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(type(obj).__name__)


def respuesta(codigo: int, cuerpo) -> dict:
    return {"statusCode": codigo, "headers": CORS, "body": json.dumps(cuerpo, default=_json, ensure_ascii=False)}


def ventas_mensuales(params: dict, conexion) -> dict:
    anio_mes = (params or {}).get("anio_mes", "")
    if not re.fullmatch(r"20\d{2}-(0[1-9]|1[0-2])", anio_mes):
        return respuesta(400, {"error": "anio_mes es obligatorio con formato AAAA-MM, por ejemplo 2026-08"})
    try:
        limite = int((params or {}).get("limite", 20))
    except ValueError:
        return respuesta(400, {"error": "limite debe ser un entero"})
    limite = max(1, min(limite, 200))

    with conexion.cursor() as cur:
        cur.execute(SQL_MENSUAL, (anio_mes, limite))
        columnas = [c.name for c in cur.description]
        filas = [dict(zip(columnas, f)) for f in cur.fetchall()]
    return respuesta(200, {"anio_mes": anio_mes, "tiendas": len(filas), "datos": filas})


def lambda_handler(event, context=None, conexion=None):
    ruta = event.get("rawPath") or event.get("path", "")
    metodo = (event.get("requestContext", {}).get("http", {}).get("method") or event.get("httpMethod", "GET")).upper()
    if metodo == "OPTIONS":
        return respuesta(204, {})
    if metodo != "GET":
        return respuesta(405, {"error": "metodo no permitido"})
    if ruta.endswith("/salud"):
        return respuesta(200, {"estado": "ok"})
    if ruta.endswith("/ventas/mensuales"):
        try:
            return ventas_mensuales(event.get("queryStringParameters"), conexion or _conexion())
        except Exception as e:  # no se filtran detalles internos al cliente
            print(f"ERROR consulta: {type(e).__name__}: {e}")
            return respuesta(500, {"error": "error interno"})
    return respuesta(404, {"error": "ruta no encontrada"})
