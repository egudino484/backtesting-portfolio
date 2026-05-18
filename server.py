#!/usr/bin/env python3
"""
Local server: sirve investment_calculator.html y expone /api/stock usando yfinance.
Uso: .venv/bin/python server.py
"""

import json
import urllib.parse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf

PORT = 8765


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"  {args[0]} {args[1]}")

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/stock":
            self._handle_stock(parsed.query)
        else:
            super().do_GET()

    def _handle_stock(self, qs):
        params  = urllib.parse.parse_qs(qs)
        ticker  = params.get("ticker",   [""])[0].upper()
        start   = params.get("start",    [""])[0]
        end     = params.get("end",      [""])[0]
        interval = params.get("interval", ["1d"])[0]

        if not ticker or not start or not end:
            return self._err(400, 'Faltan parámetros: ticker, start, end')

        try:
            # yfinance end es exclusivo — sumar 1 día para incluir hoy
            end_dt  = datetime.strptime(end, "%Y-%m-%d") + timedelta(days=1)
            end_str = end_dt.strftime("%Y-%m-%d")

            df = yf.download(
                ticker, start=start, end=end_str,
                interval=interval,
                auto_adjust=True, progress=False,
            )

            if df.empty:
                return self._err(404, f'No hay datos para "{ticker}" en ese período. Verifica el ticker.')

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df = df[["Close"]].dropna()

            timestamps = [int(pd.Timestamp(t).timestamp()) for t in df.index]
            closes     = [round(float(v), 6) for v in df["Close"]]

            self._json(200, {"ticker": ticker, "timestamps": timestamps, "closes": closes})

        except Exception as e:
            self._err(500, str(e))

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _err(self, code, msg):
        self._json(code, {"error": msg})


if __name__ == "__main__":
    import os
    os.chdir(Path(__file__).parent)
    httpd = HTTPServer(("localhost", PORT), Handler)
    print(f"\n  http://localhost:{PORT}/investment_calculator.html\n")
    print("  Ctrl+C para detener.\n")
    httpd.serve_forever()
