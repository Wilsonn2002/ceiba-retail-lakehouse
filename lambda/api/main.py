"""Punto de entrada unico de la Lambda de la API.

Agrupa las dos familias de rutas del proyecto:
  - handler.py        -> /salud y /ventas/mensuales
  - dashboard_api.py  -> /periodos y /panel

Se usa como handler `main.lambda_handler` en la funcion Lambda.
"""
import handler
import dashboard_api


def lambda_handler(event, context=None):
    metodo = (
        event.get("requestContext", {}).get("http", {}).get("method")
        or event.get("httpMethod", "GET")
    ).upper()
    if metodo == "OPTIONS":
        return handler.respuesta(204, {})

    ruta = event.get("rawPath") or event.get("path", "")
    if ruta.endswith("/salud") or ruta.endswith("/ventas/mensuales"):
        return handler.lambda_handler(event, context)
    return dashboard_api.lambda_handler(event, context)
