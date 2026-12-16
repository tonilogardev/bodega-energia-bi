# Arquitectura y Arranque — Bodega Energía BI

## Index

1. [Arquitectura del Sistema](#1-arquitectura-del-sistema)
2. [Estructura del Proyecto](#2-estructura-del-proyecto)
3. [Arranque Rápido](#3-arranque-rápido)
4. [Next steps](#4-next-steps)

---

## 1 Arquitectura del Sistema

- **Visual**:
  ![Arquitectura SQL a Dashboard](./img/arquitectura_sql.svg)
- **Flujo de datos**:
  1. Almacena las lecturas horarias en [bodega_energia.db](../bodega_energia.db) usando el esquema [schema.sql](../sql/schema.sql).
  2. Ejecuta las consultas agregadas desde [queries.py](../db/queries.py).
  3. Expón los endpoints JSON/CSV y los archivos estáticos mediante [app.py](../app.py).
  4. Renderiza las vistas en [index.html](../static/index.html) y [planta.html](../static/planta.html).

[←Index](#index)

## 2 Estructura del Proyecto

- [sql/](../sql/) — Esquema relacional en [schema.sql](../sql/schema.sql).
- [db/](../db/) — Generador de datos [seed.py](../db/seed.py) y consultas SQL [queries.py](../db/queries.py).
- [static/](../static/) — Frontend: [index.html](../static/index.html), [app.js](../static/app.js), [planta.html](../static/planta.html), [planta.js](../static/planta.js) y [styles.css](../static/styles.css).
- [tests/](../tests/) — Suite de pruebas en [test_api.py](../tests/test_api.py).
- [app.py](../app.py) — Servidor HTTP sin dependencias externas.
- [README.md](../README.md) — Resumen general del proyecto.

[←Index](#index)

## 3 Arranque Rápido

- Genera la base de datos SQLite de ejemplo:
  ```powershell
  python db/seed.py
  ```
- Inicia el servidor en `127.0.0.1:8000` ejecutando [app.py](../app.py):
  ```powershell
  python app.py
  ```
- Abre `http://127.0.0.1:8000` en el navegador.
- Ejecuta las pruebas de [test_api.py](../tests/test_api.py):
  ```powershell
  python -m pytest -v
  ```

[←Index](#index)

## 4 Next steps

- [Base de Datos SQL](./02_base_de_datos_sql.md)
- [API REST y Vistas](./03_api_y_vistas.md)
