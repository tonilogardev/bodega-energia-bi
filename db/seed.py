"""Generador de base de datos SQLite de ejemplo para la fábrica de vinos.

Crea `bodega_energia.db` a partir de `sql/schema.sql` e inserta:
- 1 Entrada general de compañía (ENT-001)
- 2 Subestaciones de placas solares (SOL-001, SOL-002)
- 20 Puntos de medición de kWh en distintas zonas de la bodega (BOD-01..BOD-20)
- 30 días de lecturas horarias coherentes (balance energético real) y alertas
"""

from __future__ import annotations

import math
import os
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"
DB_PATH = BASE_DIR / "bodega_energia.db"

PUNTOS_MEDICION = [
    # Entrada general de compañía
    (
        "ENT-001",
        "Acometida General Compañía (Red 20kV)",
        "red_general",
        "Acometida General",
        450.0,
        None,
        320.0,
        "Contador principal bidireccional en centro de transformación de la bodega.",
    ),
    # Dos subestaciones de placas solares
    (
        "SOL-001",
        "Subestación Solar 1 - Cubierta Naves",
        "solar",
        "Generación Solar",
        150.0,
        165.0,
        155.0,
        "Inversores fotovoltaicos sobre cubierta principal de fermentación y embotellado.",
    ),
    (
        "SOL-002",
        "Subestación Solar 2 - Marquesinas y Almacén",
        "solar",
        "Generación Solar",
        90.0,
        100.0,
        95.0,
        "Inversores fotovoltaicos en marquesinas de parking y nave logística.",
    ),
    # 20 puntos de medición de lectura kWh de la fábrica de vinos
    ("BOD-01", "Recepción de Uva y Despalilladora", "consumo", "Vendimia y Recepción", 35.0, None, 28.0, "Tolvas de descarga, sinfines y despalilladora."),
    ("BOD-02", "Prensas Neumáticas", "consumo", "Prensado", 42.0, None, 34.0, "Prensas cerradas de membrana y compresores asociados."),
    ("BOD-03", "Bombas de Trasiego y Pasta", "consumo", "Prensado", 22.0, None, 18.0, "Bombas peristálticas y de rotor helicoidal."),
    ("BOD-04", "Depósitos Fermentación Blancos", "consumo", "Fermentación", 30.0, None, 25.0, "Agitación y válvulas de control térmico de vinos blancos."),
    ("BOD-05", "Depósitos Fermentación Tintos", "consumo", "Fermentación", 38.0, None, 32.0, "Remontados automáticos y camisas de frío en tintos."),
    ("BOD-06", "Planta de Frío y Enfriadores de Glicol", "consumo", "Climatización Industrial", 95.0, None, 82.0, "Chillers principales de agua glicolada para control térmico."),
    ("BOD-07", "Nave de Crianza en Barricas", "consumo", "Crianza", 26.0, None, 22.0, "Climatización de precisión (14 °C / 75% HR) en sala de barricas."),
    ("BOD-08", "Botellero y Almacén Climatizado", "consumo", "Crianza", 24.0, None, 20.0, "Control de temperatura para guarda en botella."),
    ("BOD-09", "Línea de Embotellado y Encorchado", "consumo", "Embotellado", 48.0, None, 40.0, "Lavadora, llenadora isobárica, taponadora y capsuladora."),
    ("BOD-10", "Etiquetadora y Encajonadora", "consumo", "Embotellado", 18.0, None, 15.0, "Etiquetado automático, paletizado y retractilado."),
    ("BOD-11", "Compresor de Aire Comprimido", "consumo", "Servicios Auxiliares", 28.0, None, 24.0, "Central neumática para válvulas, prensas y línea de embotellado."),
    ("BOD-12", "Caldera y Vapor / Agua Caliente", "consumo", "Servicios Auxiliares", 32.0, None, 27.0, "Generación de vapor y agua caliente para limpieza CIP."),
    ("BOD-13", "Depuradora de Aguas Residuales (EDAR)", "consumo", "Agua y Sostenibilidad", 20.0, None, 17.0, "Soplantes biológicas, tamizado y bombeo de depuración."),
    ("BOD-14", "Bombeo de Agua y Pozo", "consumo", "Agua y Sostenibilidad", 16.0, None, 14.0, "Grupo de presión y tratamiento osmótico de agua de proceso."),
    ("BOD-15", "Almacén Logístico y Muelles de Carga", "consumo", "Logística", 22.0, None, 19.0, "Carretillas eléctricas, muelles hidráulicos y climatización."),
    ("BOD-16", "Iluminación Naves de Producción", "consumo", "Iluminación", 14.0, None, 12.0, "Alumbrado LED industrial en zonas de elaboración."),
    ("BOD-17", "Iluminación Exterior y Perímetro", "consumo", "Iluminación", 9.0, None, 8.0, "Farolas viales, zona de carga y seguridad perimetral."),
    ("BOD-18", "Oficinas, Administración y CPD", "consumo", "Edificio Social", 15.0, None, 13.0, "Climatización oficinas, puestos de trabajo y servidores."),
    ("BOD-19", "Sala de Catas y Enoturismo", "consumo", "Edificio Social", 14.0, None, 12.0, "Salón de visitas, vinoteca, climatización y cocina."),
    ("BOD-20", "Laboratorio Enológico y Calidad", "consumo", "Laboratorio", 12.0, None, 10.5, "Espectrofotómetros, estufas, campanas y refrigeración de muestras."),
]

TARIFAS = [
    ("P1 Punta", 0.215, 10, 14),
    ("P2 Llano", 0.145, 8, 10),
    ("P3 Valle", 0.085, 0, 8),
]


def _winery_load_profile(codigo: str, hour: int, weekday: int, rng: random.Random) -> float:
    """Devuelve un consumo horario realista (kWh) para cada punto de la bodega."""
    is_weekend = weekday >= 5
    work_factor = 0.35 if is_weekend else 1.0

    # Equipos continuos 24/7 (frío, barricas, fermentación, EDAR)
    if codigo == "BOD-06":  # Planta de frío
        base = 42.0 + 18.0 * math.sin(max(0.0, (hour - 8) / 14.0) * math.pi)
        return max(26.0, base + rng.uniform(-3.5, 4.5))
    if codigo in ("BOD-04", "BOD-05"):  # Fermentación
        base = 17.0 if codigo == "BOD-04" else 21.0
        bump = 4.5 if 9 <= hour <= 19 else 0.0
        return base + bump + rng.uniform(-1.5, 2.2)
    if codigo in ("BOD-07", "BOD-08"):  # Crianza y botellero
        base = 15.5 if codigo == "BOD-07" else 13.0
        return base + (2.0 if 12 <= hour <= 18 else 0.0) + rng.uniform(-1.0, 1.2)
    if codigo == "BOD-13":  # EDAR
        return (10.5 if 7 <= hour <= 21 else 7.0) + rng.uniform(-0.8, 1.1)

    # Iluminación exterior (noche)
    if codigo == "BOD-17":
        is_night = hour < 7 or hour >= 19
        return (6.2 if is_night else 0.6) + rng.uniform(-0.2, 0.3)

    # Iluminación interior
    if codigo == "BOD-16":
        if 7 <= hour <= 20:
            return (9.2 * work_factor + 1.5) + rng.uniform(-0.4, 0.5)
        return 1.4 + rng.uniform(-0.2, 0.2)

    # Enoturismo (más activo fines de semana y mediodías)
    if codigo == "BOD-19":
        if 10 <= hour <= 19:
            turismo_mult = 1.35 if is_weekend else 0.85
            return 7.8 * turismo_mult + rng.uniform(-0.6, 1.0)
        return 1.1 + rng.uniform(-0.1, 0.2)

    # Turno industrial principal (07:00 - 18:00 L-V)
    shift_profiles = {
        "BOD-01": (19.0, 1.8),
        "BOD-02": (24.5, 2.0),
        "BOD-03": (12.5, 1.5),
        "BOD-09": (31.0, 2.5),
        "BOD-10": (11.5, 1.2),
        "BOD-11": (17.5, 2.2),
        "BOD-12": (18.5, 2.0),
        "BOD-14": (9.5, 1.5),
        "BOD-15": (13.0, 2.0),
        "BOD-18": (9.5, 2.4),
        "BOD-20": (7.8, 1.5),
    }
    peak_val, idle_val = shift_profiles.get(codigo, (10.0, 1.5))
    if 7 <= hour <= 17:
        # Pico suave a media mañana
        shape = 0.82 + 0.22 * math.sin(((hour - 7) / 10.0) * math.pi)
        return max(idle_val, peak_val * shape * work_factor + rng.uniform(-1.2, 1.6))
    if hour in (6, 18, 19):
        return max(idle_val, peak_val * 0.42 * work_factor + rng.uniform(-0.5, 0.8))
    return idle_val + rng.uniform(-0.2, 0.3)


def _solar_generation(codigo: str, hour: int, day_cloud_factor: float, rng: random.Random) -> float:
    """Curva fotovoltaica realista entre las 07:00 y las 20:00."""
    if hour < 7 or hour > 19:
        return 0.0
    # Máximo solar sobre las 13:30
    angle = ((hour - 7) / 12.0) * math.pi
    irradiance = max(0.0, math.sin(angle)) ** 1.25
    max_kw = 138.0 if codigo == "SOL-001" else 84.0
    val = max_kw * irradiance * day_cloud_factor * rng.uniform(0.92, 1.04)
    return round(max(0.0, val), 2)


def seed_database(days: int = 30) -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)

    # Insertar puntos de medición
    conn.executemany(
        """
        INSERT INTO puntos_medicion
            (codigo, nombre, tipo, zona, potencia_nominal_kw, capacidad_kwp, umbral_alerta_kwh, descripcion)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        PUNTOS_MEDICION,
    )

    # Insertar tarifas
    conn.executemany(
        "INSERT INTO tarifas_energia (periodo, precio_kwh_eur, hora_inicio, hora_fin) VALUES (?, ?, ?, ?)",
        TARIFAS,
    )

    # Obtener mapeo codigo -> (id, umbral)
    rows = conn.execute("SELECT id, codigo, umbral_alerta_kwh FROM puntos_medicion").fetchall()
    punto_map = {codigo: (pid, umbral) for pid, codigo, umbral in rows}

    rng = random.Random(42)
    end_dt = datetime.now().replace(minute=0, second=0, microsecond=0)
    start_dt = end_dt - timedelta(hours=days * 24 - 1)

    lecturas_batch = []
    alertas_batch = []

    current_dt = start_dt
    day_clouds: dict[str, float] = {}

    while current_dt <= end_dt:
        day_key = current_dt.strftime("%Y-%m-%d")
        if day_key not in day_clouds:
            # Simular días despejados (0.85-1.0) y algún día nublado (0.35-0.65)
            day_clouds[day_key] = rng.choice([0.96, 0.94, 0.90, 0.86, 0.78, 0.52, 0.95])

        ts_str = current_dt.strftime("%Y-%m-%dT%H:00:00")
        hour = current_dt.hour
        weekday = current_dt.weekday()
        cloud = day_clouds[day_key]

        total_consumo_hora = 0.0
        total_solar_hora = 0.0

        # 1. Calcular los 20 puntos de consumo
        for codigo in [f"BOD-{i:02d}" for i in range(1, 21)]:
            pid, umbral = punto_map[codigo]
            kwh = _winery_load_profile(codigo, hour, weekday, rng)

            # Inyectar picos ocasionales realistas (~0.6% de lecturas en horas laborales)
            if 8 <= hour <= 17 and weekday < 5 and rng.random() < 0.006:
                kwh = umbral * rng.uniform(1.04, 1.18)

            kwh = round(kwh, 2)
            total_consumo_hora += kwh

            if kwh > umbral:
                estado = "alerta"
                alertas_batch.append(
                    (
                        pid,
                        ts_str,
                        "alta" if kwh > umbral * 1.10 else "media",
                        f"Consumo horario ({kwh:.1f} kWh) supera el umbral ({umbral:.1f} kWh) en {codigo}.",
                        kwh,
                        umbral,
                        1 if current_dt < end_dt - timedelta(hours=24) else 0,
                    )
                )
            elif kwh > umbral * 0.88:
                estado = "pico"
            else:
                estado = "ok"

            pf = round(rng.uniform(0.88, 0.98), 2)
            volt = round(rng.uniform(396.0, 405.0), 1)
            lecturas_batch.append((pid, ts_str, kwh, kwh, pf, volt, estado))

        # 2. Calcular las 2 subestaciones solares
        for sol_code in ("SOL-001", "SOL-002"):
            pid, umbral = punto_map[sol_code]
            sol_kwh = _solar_generation(sol_code, hour, cloud, rng)
            total_solar_hora += sol_kwh
            pf = 0.99 if sol_kwh > 0 else 1.0
            volt = round(rng.uniform(399.0, 404.0), 1)
            lecturas_batch.append((pid, ts_str, sol_kwh, sol_kwh, pf, volt, "ok"))

        # 3. Calcular Entrada General de Compañía (balance energético real)
        ent_pid, ent_umbral = punto_map["ENT-001"]
        net_grid_kwh = round(max(0.0, total_consumo_hora - total_solar_hora), 2)
        ent_estado = "alerta" if net_grid_kwh > ent_umbral else ("pico" if net_grid_kwh > ent_umbral * 0.85 else "ok")
        if ent_estado == "alerta":
            alertas_batch.append(
                (
                    ent_pid,
                    ts_str,
                    "alta",
                    f"Demanda de red elevada ({net_grid_kwh:.1f} kWh) supera umbral de {ent_umbral:.1f} kWh.",
                    net_grid_kwh,
                    ent_umbral,
                    1 if current_dt < end_dt - timedelta(hours=24) else 0,
                )
            )
        lecturas_batch.append(
            (ent_pid, ts_str, net_grid_kwh, net_grid_kwh, round(rng.uniform(0.92, 0.98), 2), round(rng.uniform(398.0, 403.0), 1), ent_estado)
        )

        current_dt += timedelta(hours=1)

    conn.executemany(
        """
        INSERT INTO lecturas_energia
            (punto_id, timestamp, energia_kwh, potencia_kw, factor_potencia, voltaje_v, estado)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        lecturas_batch,
    )

    conn.executemany(
        """
        INSERT INTO alertas_energeticas
            (punto_id, timestamp, severidad, mensaje, valor_kwh, umbral_kwh, resuelta)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        alertas_batch,
    )

    conn.commit()
    total_lecturas = conn.execute("SELECT COUNT(*) FROM lecturas_energia").fetchone()[0]
    total_alertas = conn.execute("SELECT COUNT(*) FROM alertas_energeticas").fetchone()[0]
    conn.close()
    print(f"Base de datos creada en: {DB_PATH}")
    print(f"Puntos de medición: {len(PUNTOS_MEDICION)} | Lecturas: {total_lecturas} | Alertas: {total_alertas}")


if __name__ == "__main__":
    seed_database(days=30)
