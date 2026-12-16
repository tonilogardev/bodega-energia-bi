"""Servidor web y API REST para el Dashboard Energético de la Bodega.

Sirve los archivos estáticos de `static/` y expone los endpoints `/api/*`
conectados directamente a la base de datos SQLite (`bodega_energia.db`).
"""

from __future__ import annotations

import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from db.queries import (
    DB_PATH,
    export_csv,
    get_alerts,
    get_meter_detail,
    get_meters,
    get_overview,
    get_timeseries,
    get_zones_breakdown,
)
from db.seed import seed_database

STATIC_DIR = Path(__file__).resolve().parent / "static"


class DashboardHandler(BaseHTTPRequestHandler):
    """Manejador HTTP para la API REST y archivos estáticos del dashboard."""

    server_version = "BodegaEnergiaBI/1.0"

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        # Log conciso en consola
        print(f"[{self.address_string()}] {format % args}")

    def _send_json(self, payload: object, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_csv(self, csv_text: str, filename: str) -> None:
        body = csv_text.encode("utf-8-sig")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_static(self, rel_path: str) -> None:
        clean = rel_path.lstrip("/") or "index.html"
        target = (STATIC_DIR / clean).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            self._send_json({"error": "Recurso no encontrado"}, status=404)
            return

        mime, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        def _int_param(name: str, default: int, min_v: int = 1, max_v: int = 90) -> int:
            try:
                val = int(qs.get(name, [str(default)])[0])
                return max(min_v, min(max_v, val))
            except ValueError:
                return default

        if path == "/api/health":
            self._send_json({"status": "ok", "db": str(DB_PATH.name)})
            return

        if path == "/api/overview":
            days = _int_param("days", 7)
            self._send_json(get_overview(days=days))
            return

        if path == "/api/timeseries":
            days = _int_param("days", 7)
            res = qs.get("resolution", [None])[0]
            if res not in ("hour", "day", None):
                res = None
            self._send_json(get_timeseries(days=days, resolution=res))
            return

        if path == "/api/meters":
            days = _int_param("days", 7)
            zona = qs.get("zona", ["all"])[0]
            self._send_json(get_meters(days=days, zona=zona))
            return

        if path.startswith("/api/meters/"):
            codigo = path.split("/api/meters/", 1)[1].strip("/")
            days = _int_param("days", 7)
            detail = get_meter_detail(codigo=codigo, days=days)
            if detail is None:
                self._send_json({"error": f"Punto '{codigo}' no encontrado"}, status=404)
            else:
                self._send_json(detail)
            return

        if path == "/api/zones":
            days = _int_param("days", 7)
            self._send_json({"days": days, "zones": get_zones_breakdown(days=days)})
            return

        if path == "/api/alerts":
            limit = _int_param("limit", 25, min_v=1, max_v=200)
            self._send_json({"alerts": get_alerts(limit=limit)})
            return

        if path == "/api/export/csv":
            days = _int_param("days", 7)
            csv_data = export_csv(days=days)
            self._send_csv(csv_data, f"bodega_energia_{days}d.csv")
            return

        if not path.startswith("/api/"):
            self._serve_static(path)
            return

        self._send_json({"error": "Endpoint no encontrado"}, status=404)


def run_server() -> None:
    if not DB_PATH.exists():
        print("Base de datos no encontrada. Generando datos de ejemplo...")
        seed_database(days=30)

    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), DashboardHandler)
    print(f"Dashboard Energético Bodega escuchando en http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
