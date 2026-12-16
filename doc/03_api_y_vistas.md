# API REST, Dashboard BI y Plano SCADA

## Index

1. [Endpoints de la API REST](#1-endpoints-de-la-api-rest)
2. [Dashboard Principal BI](#2-dashboard-principal-bi)
3. [Plano Interactivo de Planta SCADA](#3-plano-interactivo-de-planta-scada)
4. [Next steps](#4-next-steps)

---

## 1 Endpoints de la API REST

Consulta los endpoints implementados en [app.py](../app.py) y [queries.py](../db/queries.py):

- `GET /api/overview?days=7`: KPIs globales (Entrada Red, Solar 1 y 2, Consumo 20 puntos, Autoconsumo, Ahorro, CO₂ y Alertas).
- `GET /api/timeseries?days=7&resolution=hour|day`: Series temporales para el gráfico de balance energético.
- `GET /api/meters?days=7&zona=all`: Resumen agregado de los 23 puntos de medición.
- `GET /api/meters/<codigo>?days=7`: Curva horaria individual de un medidor.
- `GET /api/zones?days=7`: Consumo agrupado por área de la bodega (`GROUP BY zona`).
- `GET /api/alerts?limit=25`: Alertas recientes desde `alertas_energeticas`.
- `GET /api/export/csv?days=7`: Descarga de lecturas en formato CSV.

[←Index](#index)

## 2 Dashboard Principal BI

Gestiona la vista principal desde [index.html](../static/index.html), [app.js](../static/app.js) y [styles.css](../static/styles.css):

- Selecciona el rango (`24h`, `7 Días`, `30 Días`) o filtra por zona de la bodega.
- Inspecciona la comparativa **Red vs Solar 1 vs Solar 2 vs Consumo Total**.
- Haz clic en cualquier fila de la tabla de 23 medidores para abrir su gráfico histórico individual.
- Pulsa **Plano de Planta** en la cabecera para navegar a [planta.html](../static/planta.html).

[←Index](#index)

## 3 Plano Interactivo de Planta SCADA

Visualiza la topología eléctrica en [planta.html](../static/planta.html) y [planta.js](../static/planta.js):

- **Visual**:
  ![Flujo Eléctrico de Planta](./img/flujo_planta.svg)
- **Zonas representadas**:
  1. Estación Media a Baja Tensión (`ENT-001`, 20 kV / 400 V) y dos plantas solares (`SOL-001`, `SOL-002`).
  2. Nave de Línea de Producción y Servicios (`BOD-01`..`BOD-03`, `BOD-09`..`BOD-20`).
  3. Bodega de Fermentación con depósitos inox y Planta de Frío (`BOD-04`..`BOD-06`).
  4. Sala de Barricas de Roble con reposo y bajo consumo lumínico (`BOD-07`, `BOD-08`, `BOD-16`).
- **Inspector de Variables SQL**: Haz clic en cualquier equipo del plano para leer `energia_kwh`, `potencia_kw`, `factor_potencia`, `voltaje_v` y `estado` en tiempo real.

[←Index](#index)

## 4 Next steps

- [Arquitectura y Arranque](./01_arquitectura_y_arranque.md)
- [Base de Datos SQL](./02_base_de_datos_sql.md)
