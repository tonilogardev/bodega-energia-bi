# Bodega Energía BI — Dashboard SQL de Rendimientos Energéticos

Dashboard web conectado a una base de datos SQL para monitorizar el rendimiento energético de una fábrica de vinos:

- **1 Entrada General de Compañía (`ENT-001`)**: Acometida principal de red eléctrica.
- **2 Subestaciones Solares (`SOL-001` y `SOL-002`)**: Cubierta de naves (165 kWp) y marquesinas/almacén (100 kWp).
- **20 Puntos de Medición kWh (`BOD-01` .. `BOD-20`)**: Recepción de uva, prensas, fermentación, planta de frío, crianza en barricas, embotellado, EDAR, iluminación, oficinas, enoturismo y laboratorio.

## Estructura del Proyecto

- `sql/schema.sql`: Esquema SQL relacional (`puntos_medicion`, `lecturas_energia`, `tarifas_energia`, `alertas_energeticas`).
- `db/seed.py`: Generador de base de datos SQLite de demostración (`bodega_energia.db`) con 30 días de lecturas horarias (16.560 registros) y balance energético coherente.
- `db/queries.py`: Capa de consultas SQL parametrizadas (fácilmente adaptable a PostgreSQL, MySQL o SQL Server).
- `app.py`: Servidor web y API REST en Python estándar (`http.server.ThreadingHTTPServer`), sin dependencias externas.
- `static/`: Interfaz web moderna (Tailwind CSS + Chart.js + Lucide Icons).
- `tests/test_api.py`: Pruebas automatizadas con `pytest`.

## Cómo ejecutarlo

1. (Opcional) Regenerar la base de datos de ejemplo:
   ```powershell
   python db/seed.py
   ```
2. Iniciar el servidor del dashboard:
   ```powershell
   python app.py
   ```
3. Abrir en el navegador:
   `http://127.0.0.1:8000`
