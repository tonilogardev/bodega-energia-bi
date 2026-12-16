"""Pruebas automatizadas para la base de datos SQL y API REST del dashboard."""

from __future__ import annotations

import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from app import DashboardHandler
from db.queries import (
    export_csv,
    get_alerts,
    get_meter_detail,
    get_meters,
    get_overview,
    get_timeseries,
    get_zones_breakdown,
)


def test_meters_counts_and_types():
    data = get_meters(days=7)
    meters = data["meters"]
    assert len(meters) == 23
    assert sum(1 for m in meters if m["tipo"] == "red_general") == 1
    assert sum(1 for m in meters if m["tipo"] == "solar") == 2
    assert sum(1 for m in meters if m["tipo"] == "consumo") == 20


def test_overview_energy_balance():
    ov = get_overview(days=7)
    assert ov["entrada_red_kwh"] > 0
    assert ov["solar_total_kwh"] > 0
    assert ov["consumo_bodega_kwh"] > 0
    assert 0 <= ov["pct_autoconsumo"] <= 100
    assert ov["solar_1"]["kwh"] > ov["solar_2"]["kwh"]


def test_timeseries_and_zones():
    ts = get_timeseries(days=7, resolution="day")
    assert len(ts["labels"]) >= 7
    assert len(ts["red_kwh"]) == len(ts["labels"])
    zones = get_zones_breakdown(days=7)
    assert len(zones) >= 8
    assert round(sum(z["pct"] for z in zones), 0) == 100.0


def test_meter_detail_and_alerts():
    detail = get_meter_detail("BOD-06", days=3)
    assert detail is not None
    assert detail["meter"]["codigo"] == "BOD-06"
    assert len(detail["readings"]) == 72

    alerts = get_alerts(limit=10)
    assert len(alerts) > 0

    csv_text = export_csv(days=1)
    assert "ENT-001" in csv_text
    assert "BOD-20" in csv_text


def test_http_endpoints():
    server = ThreadingHTTPServer(("127.0.0.1", 0), DashboardHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        for path in ("/", "/planta.html", "/planta.js", "/api/health", "/api/overview?days=7", "/api/meters?days=7", "/api/meters/SOL-001?days=7"):
            with opener.open(f"http://127.0.0.1:{port}{path}", timeout=5) as resp:
                assert resp.status == 200
                body = resp.read().decode("utf-8")
                if path.startswith("/api/"):
                    parsed = json.loads(body)
                    assert isinstance(parsed, dict)
                elif path == "/planta.html":
                    assert "Plano Energético de Planta" in body
                elif path == "/planta.js":
                    assert "loadPlantData" in body
                else:
                    assert "Bodega Energía BI" in body
    finally:
        server.shutdown()
        server.server_close()
