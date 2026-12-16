# Base de Datos SQL — Esquema y Puntos de Medición

## Index

1. [Tablas del Esquema SQL](#1-tablas-del-esquema-sql)
2. [Los 23 Puntos de Medición](#2-los-23-puntos-de-medición)
3. [Conexión a SQL Externo](#3-conexión-a-sql-externo)
4. [Next steps](#4-next-steps)

---

## 1 Tablas del Esquema SQL

Define la estructura en [schema.sql](../sql/schema.sql):

- `puntos_medicion`: Catálogo maestro (`codigo`, `nombre`, `tipo`, `zona`, `potencia_nominal_kw`, `capacidad_kwp`, `umbral_alerta_kwh`).
- `lecturas_energia`: Serie temporal horaria (`punto_id`, `timestamp`, `energia_kwh`, `potencia_kw`, `factor_potencia`, `voltaje_v`, `estado`).
- `tarifas_energia`: Tramos horarios (`P1 Punta`, `P2 Llano`, `P3 Valle`) para cálculo de coste y ahorro.
- `alertas_energeticas`: Registro de picos y anomalías (`punto_id`, `severidad`, `mensaje`, `valor_kwh`, `umbral_kwh`, `resuelta`).

[←Index](#index)

## 2 Los 23 Puntos de Medición

Puebla los 23 puntos desde [seed.py](../db/seed.py):

- **Entrada General (1)**: `ENT-001` — Acometida General Compañía 20 kV / 400 V.
- **Subestaciones Solares (2)**: `SOL-001` (165 kWp, Cubierta Naves) y `SOL-002` (100 kWp, Marquesinas y Almacén).
- **Puntos de Consumo Bodega (20)**:
  - `BOD-01`..`BOD-03`: Recepción de uva, Prensas neumáticas y Bombas de trasiego.
  - `BOD-04`..`BOD-06`: Fermentación Blancos, Fermentación Tintos y Planta de Frío (Glicol).
  - `BOD-07`..`BOD-08`: Nave de Crianza en Barricas y Botellero Climatizado.
  - `BOD-09`..`BOD-10`: Línea de Embotellado y Etiquetadora.
  - `BOD-11`..`BOD-20`: Compresor, Caldera CIP, EDAR, Bombeo de Agua, Logística, Iluminación Interior/Exterior, Oficinas, Sala de Catas y Laboratorio.

[←Index](#index)

## 3 Conexión a SQL Externo

Sustituye SQLite por PostgreSQL, MySQL o SQL Server siguiendo estos pasos:

- Adapta el DDL de [schema.sql](../sql/schema.sql) al motor destino (reemplaza `AUTOINCREMENT` por `SERIAL` / `IDENTITY`).
- Modifica `get_connection()` en [queries.py](../db/queries.py) para devolver la conexión del driver (`psycopg`, `pyodbc` o `mysql.connector`).
- Mantén los nombres de columna (`codigo`, `energia_kwh`, `potencia_kw`, `factor_potencia`, `voltaje_v`, `estado`) para conservar compatibilidad con [app.py](../app.py).

[←Index](#index)

## 4 Next steps

- [Arquitectura y Arranque](./01_arquitectura_y_arranque.md)
- [API REST y Vistas](./03_api_y_vistas.md)
