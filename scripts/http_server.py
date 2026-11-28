#!/usr/bin/env python3
"""Servidor HTTP mínimo que sirve una carpeta y registra cada petición (para ver cuándo
el robot descarga el pack).

Uso: python3 http_server.py CARPETA [PUERTO]   (puerto por defecto 8000)
"""
import datetime, functools, http.server, sys

carpeta = sys.argv[1]
puerto = int(sys.argv[2]) if len(sys.argv) > 2 else 8000


class H(http.server.SimpleHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        print(f"[{datetime.datetime.now():%H:%M:%S}] {self.client_address[0]} "
              f"{self.command} {self.path} -> {code}", flush=True)


http.server.ThreadingHTTPServer(
    ("0.0.0.0", puerto), functools.partial(H, directory=carpeta)).serve_forever()
