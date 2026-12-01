"""Consultas analiticas de solo lectura para el dashboard Ceiba.

Usa el mismo modelo dw y contrato HTTP que handler.py. No expone clientes.
"""
import calendar
import json
import os
import re
from decimal import Decimal


def respuesta(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps(body, ensure_ascii=False, default=lambda x: float(x) if isinstance(x, Decimal) else str(x), allow_nan=False)}


def filas(con, sql, params=()):
    with con.cursor() as cur:
        cur.execute(sql, params)
        nombres = [c.name for c in cur.description]
        return [dict(zip(nombres, row)) for row in cur.fetchall()]


def periodos(con):
    return filas(con, """SELECT DISTINCT d.anio_mes FROM dw.dim_fecha d
      WHERE EXISTS (SELECT 1 FROM dw.fact_ventas v WHERE v.fecha_key=d.fecha_key)
      ORDER BY d.anio_mes DESC""")


SQL_TIENDAS = """
WITH ventas AS (
    SELECT tienda_key, sum(total_linea) AS venta_total,
           count(DISTINCT (prefijo, numero)) AS facturas
    FROM dw.fact_ventas WHERE fecha_key BETWEEN %s AND %s GROUP BY tienda_key
)
SELECT t.cod_tienda, t.nombre_tienda, t.formato, t.cod_zona,
       t.cod_municipio_dane, t.nombre_municipio, t.nombre_departamento,
       t.region, t.latitud, t.longitud, t.estado, t.area_venta_m2,
       coalesce(v.venta_total, 0) AS venta_total, coalesce(v.facturas, 0) AS facturas,
       (v.tienda_key IS NOT NULL) AS tiene_ventas, m.meta_venta,
       CASE WHEN m.meta_venta > 0 THEN round(coalesce(v.venta_total,0)/m.meta_venta*100,1) END AS cumplimiento_pct
FROM dw.dim_tienda t LEFT JOIN ventas v ON v.tienda_key=t.tienda_key
LEFT JOIN dw.fact_meta_ventas m ON m.tienda_key=t.tienda_key AND m.anio=%s AND m.mes=%s
ORDER BY venta_total DESC, t.cod_tienda
"""
SQL_CANALES = """
SELECT coalesce(c.nombre,'Sin canal') AS nombre, sum(v.total_linea) AS venta_total
FROM dw.fact_ventas v LEFT JOIN dw.dim_canal c ON c.canal_key=v.canal_key
WHERE v.fecha_key BETWEEN %s AND %s GROUP BY coalesce(c.nombre,'Sin canal') ORDER BY venta_total DESC
"""
SQL_PRODUCTOS = """
SELECT p.sku, p.descripcion, p.categoria, sum(v.total_linea) AS venta_total, sum(v.cantidad) AS unidades
FROM dw.fact_ventas v JOIN dw.dim_producto p ON p.producto_key=v.producto_key
WHERE v.fecha_key BETWEEN %s AND %s GROUP BY p.sku,p.descripcion,p.categoria
ORDER BY venta_total DESC, p.sku LIMIT 10
"""


def panel(con, periodo):
    anio, mes = map(int, periodo.split('-'))
    inicio = anio*10000+mes*100+1
    fin = anio*10000+mes*100+calendar.monthrange(anio, mes)[1]
    tiendas = filas(con, SQL_TIENDAS, (inicio, fin, anio, mes))
    return {"periodo": periodo, "fuente": "Neon DW / Gold AWS V2", "tiendas": tiendas,
            "canales": filas(con, SQL_CANALES, (inicio, fin)),
            "productos": filas(con, SQL_PRODUCTOS, (inicio, fin))}


def lambda_handler(event, context=None, conexion=None):
    ruta = event.get('rawPath') or event.get('path', '')
    metodo = (event.get('requestContext', {}).get('http', {}).get('method') or event.get('httpMethod', 'GET')).upper()
    if metodo != 'GET':
        return respuesta(405, {'error': 'Metodo no permitido'})
    if ruta not in ('/periodos', '/panel'):
        return respuesta(404, {'error': 'Ruta no encontrada'})
    periodo = (event.get('queryStringParameters') or {}).get('anio_mes', '')
    if ruta == '/panel' and not re.fullmatch(r'20\d{2}-(0[1-9]|1[0-2])', periodo):
        return respuesta(400, {'error': 'anio_mes debe tener formato AAAA-MM'})
    def consultar(con):
        disponibles = periodos(con)
        if ruta == '/periodos':
            return respuesta(200, {'periodos': [x['anio_mes'] for x in disponibles]})
        if periodo not in {x['anio_mes'] for x in disponibles}:
            return respuesta(404, {'error': 'Periodo sin datos procesados'})
        return respuesta(200, panel(con, periodo))
    try:
        if conexion is not None:
            return consultar(conexion)
        import psycopg
        url = os.environ.get('DW_URL') or os.environ.get('NEON_DW_URL')
        if not url:
            from handler import _url_dw
            url = _url_dw()
        with psycopg.connect(url, connect_timeout=30) as con:
            con.execute('SET TRANSACTION READ ONLY')
            con.execute('SET LOCAL statement_timeout = 60000')
            return consultar(con)
    except Exception as exc:
        print('Dashboard API:', type(exc).__name__, flush=True)
        return respuesta(500, {'error': 'No fue posible consultar el DW'})
