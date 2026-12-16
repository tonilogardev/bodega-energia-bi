"""Consultas SQL para el Dashboard de Rendimientos Energéticos de la Bodega.

Todas las consultas operan sobre SQLite (`bodega_energia.db`) y devuelven
diccionarios listos para serializar a JSON en la API REST.
"""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent.parent / "bodega_energia.db"

# Factor de emisión medio red eléctrica española (~0.24 kg CO2 / kWh)
CO2_KG_PER_KWH = 0.24
# Precio medio ponderado si no se desglosa por tarifa
AVG_EUR_PER_KWH = 0.155


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _since_iso(days: int) -> str:
    """Devuelve el timestamp ISO inicial para el rango solicitado respecto a la última lectura."""
    with get_connection() as conn:
        row = conn.execute("SELECT MAX(timestamp) AS max_ts FROM lecturas_energia").fetchone()
        if row and row["max_ts"]:
            max_dt = datetime.fromisoformat(row["max_ts"])
        else:
            max_dt = datetime.now().replace(minute=0, second=0, microsecond=0)
    start_dt = max_dt - timedelta(hours=max(1, days) * 24 - 1)
    return start_dt.strftime("%Y-%m-%dT%H:00:00")


def get_overview(days: int = 7) -> dict[str, Any]:
    since = _since_iso(days)
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                p.codigo,
                p.tipo,
                p.capacidad_kwp,
                COALESCE(SUM(l.energia_kwh), 0) AS total_kwh,
                COALESCE(AVG(l.potencia_kw), 0) AS avg_kw,
                COALESCE(MAX(l.potencia_kw), 0) AS peak_kw
            FROM puntos_medicion p
            LEFT JOIN lecturas_energia l
                ON l.punto_id = p.id AND l.timestamp >= ?
            GROUP BY p.id
            """,
            (since,),
        ).fetchall()

        # Coste real aplicando tarifas horarias sobre la entrada general ENT-001
        cost_row = conn.execute(
            """
            SELECT
                COALESCE(SUM(
                    l.energia_kwh * CASE
                        WHEN CAST(substr(l.timestamp, 12, 2) AS INTEGER) BETWEEN 10 AND 13 THEN 0.215
                        WHEN CAST(substr(l.timestamp, 12, 2) AS INTEGER) BETWEEN 18 AND 21 THEN 0.215
                        WHEN CAST(substr(l.timestamp, 12, 2) AS INTEGER) BETWEEN 0 AND 7 THEN 0.085
                        ELSE 0.145
                    END
                ), 0) AS coste_red_eur
            FROM lecturas_energia l
            JOIN puntos_medicion p ON p.id = l.punto_id
            WHERE p.codigo = 'ENT-001' AND l.timestamp >= ?
            """,
            (since,),
        ).fetchone()

        alert_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM alertas_energeticas WHERE resuelta = 0 AND timestamp >= ?",
            (since,),
        ).fetchone()["cnt"]

    entrada_red_kwh = 0.0
    entrada_peak_kw = 0.0
    solar_total_kwh = 0.0
    solar_1_kwh = 0.0
    solar_2_kwh = 0.0
    solar_1_peak = 0.0
    solar_2_peak = 0.0
    solar_1_kwp = 165.0
    solar_2_kwp = 100.0
    consumo_bodega_kwh = 0.0

    for r in rows:
        if r["codigo"] == "ENT-001":
            entrada_red_kwh = r["total_kwh"]
            entrada_peak_kw = r["peak_kw"]
        elif r["codigo"] == "SOL-001":
            solar_1_kwh = r["total_kwh"]
            solar_1_peak = r["peak_kw"]
            solar_1_kwp = r["capacidad_kwp"] or 165.0
            solar_total_kwh += r["total_kwh"]
        elif r["codigo"] == "SOL-002":
            solar_2_kwh = r["total_kwh"]
            solar_2_peak = r["peak_kw"]
            solar_2_kwp = r["capacidad_kwp"] or 100.0
            solar_total_kwh += r["total_kwh"]
        elif r["tipo"] == "consumo":
            consumo_bodega_kwh += r["total_kwh"]

    autoconsumo_kwh = min(solar_total_kwh, consumo_bodega_kwh - entrada_red_kwh)
    autoconsumo_kwh = max(0.0, autoconsumo_kwh)
    excedente_kwh = max(0.0, solar_total_kwh - autoconsumo_kwh)
    pct_autoconsumo = (autoconsumo_kwh / consumo_bodega_kwh * 100.0) if consumo_bodega_kwh > 0 else 0.0
    pct_red = (entrada_red_kwh / consumo_bodega_kwh * 100.0) if consumo_bodega_kwh > 0 else 0.0

    coste_red_eur = cost_row["coste_red_eur"] if cost_row else entrada_red_kwh * AVG_EUR_PER_KWH
    ahorro_solar_eur = autoconsumo_kwh * 0.175  # Principalmente en horas punta/llano
    co2_evitado_kg = solar_total_kwh * CO2_KG_PER_KWH

    return {
        "days": days,
        "since": since,
        "entrada_red_kwh": round(entrada_red_kwh, 1),
        "entrada_peak_kw": round(entrada_peak_kw, 1),
        "solar_total_kwh": round(solar_total_kwh, 1),
        "solar_1": {
            "codigo": "SOL-001",
            "kwh": round(solar_1_kwh, 1),
            "peak_kw": round(solar_1_peak, 1),
            "capacidad_kwp": solar_1_kwp,
            "rendimiento_especifico": round(solar_1_kwh / solar_1_kwp, 2) if solar_1_kwp else 0.0,
        },
        "solar_2": {
            "codigo": "SOL-002",
            "kwh": round(solar_2_kwh, 1),
            "peak_kw": round(solar_2_peak, 1),
            "capacidad_kwp": solar_2_kwp,
            "rendimiento_especifico": round(solar_2_kwh / solar_2_kwp, 2) if solar_2_kwp else 0.0,
        },
        "consumo_bodega_kwh": round(consumo_bodega_kwh, 1),
        "autoconsumo_kwh": round(autoconsumo_kwh, 1),
        "excedente_kwh": round(excedente_kwh, 1),
        "pct_autoconsumo": round(pct_autoconsumo, 1),
        "pct_red": round(pct_red, 1),
        "coste_red_eur": round(coste_red_eur, 2),
        "ahorro_solar_eur": round(ahorro_solar_eur, 2),
        "co2_evitado_kg": round(co2_evitado_kg, 1),
        "alertas_activas": alert_count,
    }


def get_timeseries(days: int = 7, resolution: str | None = None) -> dict[str, Any]:
    since = _since_iso(days)
    if resolution is None:
        resolution = "hour" if days <= 3 else "day"

    bucket_expr = "l.timestamp" if resolution == "hour" else "substr(l.timestamp, 1, 10)"

    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT
                {bucket_expr} AS bucket,
                SUM(CASE WHEN p.codigo = 'ENT-001' THEN l.energia_kwh ELSE 0 END) AS red_kwh,
                SUM(CASE WHEN p.codigo = 'SOL-001' THEN l.energia_kwh ELSE 0 END) AS solar1_kwh,
                SUM(CASE WHEN p.codigo = 'SOL-002' THEN l.energia_kwh ELSE 0 END) AS solar2_kwh,
                SUM(CASE WHEN p.tipo = 'consumo' THEN l.energia_kwh ELSE 0 END) AS consumo_kwh
            FROM lecturas_energia l
            JOIN puntos_medicion p ON p.id = l.punto_id
            WHERE l.timestamp >= ?
            GROUP BY bucket
            ORDER BY bucket ASC
            """,
            (since,),
        ).fetchall()

    return {
        "resolution": resolution,
        "days": days,
        "labels": [r["bucket"] for r in rows],
        "red_kwh": [round(r["red_kwh"], 2) for r in rows],
        "solar1_kwh": [round(r["solar1_kwh"], 2) for r in rows],
        "solar2_kwh": [round(r["solar2_kwh"], 2) for r in rows],
        "consumo_kwh": [round(r["consumo_kwh"], 2) for r in rows],
    }


def get_meters(days: int = 7, zona: str = "all") -> dict[str, Any]:
    since = _since_iso(days)
    params: list[Any] = [since]
    zona_filter = ""
    if zona and zona != "all":
        zona_filter = "WHERE p.zona = ?"
        params.append(zona)

    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT
                p.id,
                p.codigo,
                p.nombre,
                p.tipo,
                p.zona,
                p.potencia_nominal_kw,
                p.capacidad_kwp,
                p.umbral_alerta_kwh,
                p.descripcion,
                COALESCE(SUM(l.energia_kwh), 0) AS total_kwh,
                COALESCE(AVG(l.potencia_kw), 0) AS avg_kw,
                COALESCE(MAX(l.potencia_kw), 0) AS peak_kw,
                COALESCE(AVG(l.factor_potencia), 0.95) AS avg_pf,
                COALESCE(AVG(l.voltaje_v), 400.0) AS avg_volt,
                SUM(CASE WHEN l.estado = 'alerta' THEN 1 ELSE 0 END) AS num_alertas,
                (
                    SELECT l2.energia_kwh
                    FROM lecturas_energia l2
                    WHERE l2.punto_id = p.id
                    ORDER BY l2.timestamp DESC
                    LIMIT 1
                ) AS ultima_lectura_kwh,
                (
                    SELECT l2.estado
                    FROM lecturas_energia l2
                    WHERE l2.punto_id = p.id
                    ORDER BY l2.timestamp DESC
                    LIMIT 1
                ) AS ultimo_estado
            FROM puntos_medicion p
            LEFT JOIN lecturas_energia l
                ON l.punto_id = p.id AND l.timestamp >= ?
            {zona_filter}
            GROUP BY p.id
            ORDER BY
                CASE p.tipo WHEN 'red_general' THEN 1 WHEN 'solar' THEN 2 ELSE 3 END,
                p.codigo ASC
            """,
            params,
        ).fetchall()

        total_consumo = sum(r["total_kwh"] for r in rows if r["tipo"] == "consumo")
        zonas_rows = conn.execute(
            "SELECT DISTINCT zona FROM puntos_medicion WHERE tipo = 'consumo' ORDER BY zona"
        ).fetchall()

    meters = []
    for r in rows:
        pct_consumo = (
            round(r["total_kwh"] / total_consumo * 100.0, 2)
            if r["tipo"] == "consumo" and total_consumo > 0
            else None
        )
        meters.append(
            {
                "id": r["id"],
                "codigo": r["codigo"],
                "nombre": r["nombre"],
                "tipo": r["tipo"],
                "zona": r["zona"],
                "potencia_nominal_kw": r["potencia_nominal_kw"],
                "capacidad_kwp": r["capacidad_kwp"],
                "umbral_alerta_kwh": r["umbral_alerta_kwh"],
                "descripcion": r["descripcion"],
                "total_kwh": round(r["total_kwh"], 1),
                "avg_kw": round(r["avg_kw"], 2),
                "peak_kw": round(r["peak_kw"], 2),
                "avg_pf": round(r["avg_pf"], 2),
                "avg_volt": round(r["avg_volt"], 1),
                "num_alertas": r["num_alertas"],
                "ultima_lectura_kwh": round(r["ultima_lectura_kwh"] or 0.0, 2),
                "ultimo_estado": r["ultimo_estado"] or "ok",
                "pct_consumo": pct_consumo,
            }
        )

    return {
        "days": days,
        "zonas": [z["zona"] for z in zonas_rows],
        "meters": meters,
    }


def get_meter_detail(codigo: str, days: int = 7) -> dict[str, Any] | None:
    since = _since_iso(days)
    with get_connection() as conn:
        punto = conn.execute(
            "SELECT * FROM puntos_medicion WHERE codigo = ?", (codigo,)
        ).fetchone()
        if not punto:
            return None

        lecturas = conn.execute(
            """
            SELECT timestamp, energia_kwh, potencia_kw, factor_potencia, voltaje_v, estado
            FROM lecturas_energia
            WHERE punto_id = ? AND timestamp >= ?
            ORDER BY timestamp ASC
            """,
            (punto["id"], since),
        ).fetchall()

    return {
        "meter": dict(punto),
        "days": days,
        "readings": [dict(r) for r in lecturas],
    }


def get_zones_breakdown(days: int = 7) -> list[dict[str, Any]]:
    since = _since_iso(days)
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                p.zona,
                COUNT(DISTINCT p.id) AS num_puntos,
                COALESCE(SUM(l.energia_kwh), 0) AS total_kwh,
                COALESCE(MAX(l.potencia_kw), 0) AS max_kw
            FROM puntos_medicion p
            LEFT JOIN lecturas_energia l
                ON l.punto_id = p.id AND l.timestamp >= ?
            WHERE p.tipo = 'consumo'
            GROUP BY p.zona
            ORDER BY total_kwh DESC
            """,
            (since,),
        ).fetchall()

    grand_total = sum(r["total_kwh"] for r in rows) or 1.0
    return [
        {
            "zona": r["zona"],
            "num_puntos": r["num_puntos"],
            "total_kwh": round(r["total_kwh"], 1),
            "max_kw": round(r["max_kw"], 1),
            "pct": round(r["total_kwh"] / grand_total * 100.0, 1),
        }
        for r in rows
    ]


def get_alerts(limit: int = 25) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                a.id,
                a.timestamp,
                a.severidad,
                a.mensaje,
                a.valor_kwh,
                a.umbral_kwh,
                a.resuelta,
                p.codigo,
                p.nombre,
                p.zona
            FROM alertas_energeticas a
            JOIN puntos_medicion p ON p.id = a.punto_id
            ORDER BY a.resuelta ASC, a.timestamp DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def export_csv(days: int = 7) -> str:
    since = _since_iso(days)
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                l.timestamp,
                p.codigo,
                p.nombre,
                p.tipo,
                p.zona,
                l.energia_kwh,
                l.potencia_kw,
                l.factor_potencia,
                l.voltaje_v,
                l.estado
            FROM lecturas_energia l
            JOIN puntos_medicion p ON p.id = l.punto_id
            WHERE l.timestamp >= ?
            ORDER BY l.timestamp DESC, p.codigo ASC
            """,
            (since,),
        ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["timestamp", "codigo", "nombre", "tipo", "zona", "energia_kwh", "potencia_kw", "factor_potencia", "voltaje_v", "estado"]
    )
    for r in rows:
        writer.writerow(list(r))
    return output.getvalue()
