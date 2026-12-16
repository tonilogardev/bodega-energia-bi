-- ============================================================================
-- Esquema SQL: Dashboard de Rendimientos Energéticos - Fábrica de Vinos
-- Compatible con SQLite 3 (y fácilmente adaptable a PostgreSQL / SQL Server / MySQL)
-- ============================================================================

PRAGMA foreign_keys = ON;

-- 1. Catálogo de puntos de medición (1 Entrada General, 2 Subestaciones Solares, 20 Puntos Bodega)
CREATE TABLE IF NOT EXISTS puntos_medicion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,           -- Ej: ENT-001, SOL-001, SOL-002, BOD-01..BOD-20
    nombre TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('red_general', 'solar', 'consumo')),
    zona TEXT NOT NULL,                    -- Ej: Acometida, Generación Solar, Fermentación, Crianza...
    potencia_nominal_kw REAL NOT NULL,     -- Potencia contratada/instalada o nominal del equipo
    capacidad_kwp REAL DEFAULT NULL,       -- Solo para subestaciones solares (kWp)
    umbral_alerta_kwh REAL NOT NULL,       -- Umbral horario para detección de picos/anomalías
    activo INTEGER NOT NULL DEFAULT 1,
    descripcion TEXT
);

-- 2. Lecturas horarias de energía (kWh), potencia (kW), factor de potencia y tensión
CREATE TABLE IF NOT EXISTS lecturas_energia (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    punto_id INTEGER NOT NULL,
    timestamp TEXT NOT NULL,               -- Formato ISO-8601: YYYY-MM-DDTHH:00:00
    energia_kwh REAL NOT NULL,             -- Energía acumulada en la hora (kWh)
    potencia_kw REAL NOT NULL,             -- Potencia media instantánea en la hora (kW)
    factor_potencia REAL NOT NULL,         -- Cos(phi) típico entre 0.82 y 0.99
    voltaje_v REAL NOT NULL,               -- Tensión media (400V trifásico / 230V monofásico)
    estado TEXT NOT NULL DEFAULT 'ok' CHECK (estado IN ('ok', 'pico', 'alerta')),
    FOREIGN KEY (punto_id) REFERENCES puntos_medicion(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_lecturas_punto_ts ON lecturas_energia(punto_id, timestamp);
CREATE INDEX IF NOT EXISTS idx_lecturas_ts ON lecturas_energia(timestamp);

-- 3. Tarifas eléctricas por periodo horario (para cálculo de costes y ahorro solar)
CREATE TABLE IF NOT EXISTS tarifas_energia (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    periodo TEXT NOT NULL UNIQUE,          -- P1 Punta, P2 Llano, P3 Valle
    precio_kwh_eur REAL NOT NULL,
    hora_inicio INTEGER NOT NULL,          -- 0..23
    hora_fin INTEGER NOT NULL              -- 0..23
);

-- 4. Registro de alertas energéticas detectadas
CREATE TABLE IF NOT EXISTS alertas_energeticas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    punto_id INTEGER NOT NULL,
    timestamp TEXT NOT NULL,
    severidad TEXT NOT NULL CHECK (severidad IN ('alta', 'media', 'baja')),
    mensaje TEXT NOT NULL,
    valor_kwh REAL NOT NULL,
    umbral_kwh REAL NOT NULL,
    resuelta INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (punto_id) REFERENCES puntos_medicion(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_alertas_ts ON alertas_energeticas(timestamp DESC);
