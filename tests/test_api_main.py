import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lambda" / "api"))

import dashboard_api  # noqa: E402
import main  # noqa: E402


def evento(ruta, **q):
    return {"rawPath": ruta, "requestContext": {"http": {"method": "GET"}}, "queryStringParameters": q or None}


def test_salud_se_enruta_al_handler_de_ventas():
    r = main.lambda_handler(evento("/salud"))
    assert r["statusCode"] == 200


def test_panel_se_enruta_al_handler_del_dashboard(monkeypatch):
    monkeypatch.setattr(dashboard_api, "lambda_handler", lambda event, context=None: {"statusCode": 418, "body": "{}"})
    assert main.lambda_handler(evento("/panel", anio_mes="2026-08"))["statusCode"] == 418


def test_options_responde_sin_consultar_la_base():
    ev = evento("/panel")
    ev["requestContext"]["http"]["method"] = "OPTIONS"
    assert main.lambda_handler(ev)["statusCode"] == 204
