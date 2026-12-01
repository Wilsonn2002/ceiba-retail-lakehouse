"""Servidor local de Ceiba: frontend y API en el mismo origen HTTP."""
import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'lambda' / 'api'))
import dashboard_api
import handler


class Servidor(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / 'frontend' / 'prototipo'), **kwargs)

    def do_GET(self):
        url = urlsplit(self.path)
        if not url.path.startswith('/api/'):
            if url.path == '/':
                self.path = '/dashboard_ceiba_v3.html'
            return super().do_GET()
        ruta = url.path[4:]
        event = {'rawPath': ruta, 'requestContext': {'http': {'method': 'GET'}},
                 'queryStringParameters': {k: v[-1] for k, v in parse_qs(url.query).items()}}
        if ruta in ('/salud', '/ventas/mensuales'):
            if ruta == '/salud':
                result = handler.lambda_handler(event)
            else:
                try:
                    import psycopg
                    with psycopg.connect(os.environ['DW_URL'], connect_timeout=30) as con:
                        con.execute('SET TRANSACTION READ ONLY')
                        con.execute('SET LOCAL statement_timeout = 60000')
                        result = handler.lambda_handler(event, conexion=con)
                except Exception as exc:
                    print('API:', type(exc).__name__, flush=True)
                    result = dashboard_api.respuesta(500, {'error': 'No fue posible consultar el DW'})
        else:
            result = dashboard_api.lambda_handler(event)
        data = result['body'].encode('utf-8')
        self.send_response(result['statusCode'])
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == '__main__':
    if not (os.environ.get('NEON_DW_URL') or os.environ.get('DW_URL')):
        sys.exit('Configura NEON_DW_URL en esta terminal antes de iniciar.')
    os.environ['DW_URL'] = os.environ.get('NEON_DW_URL') or os.environ['DW_URL']
    with ThreadingHTTPServer(('127.0.0.1', 8080), Servidor) as server:
        print('Ceiba Retail | http://127.0.0.1:8080/ | Ctrl+C para detener', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print('\nServidor detenido.')
