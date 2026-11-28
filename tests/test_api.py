import json
import os
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lambda" / "api"))
import handler  # noqa: E402


class Col:
    def __init__(self, name):
        self.name = name


class FakeCursor:
    def __init__(self):
        self.description = [Col(c) for c in ("cod_tienda", "venta_total")]
        self.args = None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, args):
        self.args = args

    def fetchall(self):
        return [("BOG001", Decimal("1500.50"))]


class FakeConn:
    def __init__(self):
        self.cur = FakeCursor()

    def cursor(self):
        return self.cur


def evento(ruta, **q):
    return {"rawPath": ruta, "requestContext": {"http": {"method": "GET"}}, "queryStringParameters": q or None}


def test_salud():
    r = handler.lambda_handler(evento("/salud"))
    assert r["statusCode"] == 200 and json.loads(r["body"]) == {"estado": "ok"}


def test_ventas_mensuales_devuelve_json_con_decimales():
    c = FakeConn()
    r = handler.lambda_handler(evento("/ventas/mensuales", anio_mes="2026-08", limite="5"), conexion=c)
    body = json.loads(r["body"])
    assert r["statusCode"] == 200 and body["datos"][0] == {"cod_tienda": "BOG001", "venta_total": 1500.5}
    assert c.cur.args == ("2026-08", 5)


@pytest.mark.parametrize("q", [{}, {"anio_mes": "2026-13"}, {"anio_mes": "x'; DROP TABLE y;--"}])
def test_anio_mes_invalido_es_400(q):
    assert handler.lambda_handler(evento("/ventas/mensuales", **q), conexion=FakeConn())["statusCode"] == 400


def test_limite_se_acota():
    c = FakeConn()
    handler.lambda_handler(evento("/ventas/mensuales", anio_mes="2026-08", limite="99999"), conexion=c)
    assert c.cur.args[1] == 200


def test_ruta_inexistente_y_metodo():
    assert handler.lambda_handler(evento("/otra"))["statusCode"] == 404
    ev = evento("/salud"); ev["requestContext"]["http"]["method"] = "POST"
    assert handler.lambda_handler(ev)["statusCode"] == 405


@pytest.mark.skipif(not os.environ.get("DW_URL"), reason="requiere un DW cargado (DW_URL)")
def test_contra_dw_real():
    r = handler.lambda_handler(evento("/ventas/mensuales", anio_mes="2026-08", limite="3"))
    body = json.loads(r["body"])
    assert r["statusCode"] == 200 and 0 < body["tiendas"] <= 3
