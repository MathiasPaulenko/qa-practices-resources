# Pruebas de integridad de datos — laboratorio PostgreSQL reproducible

Companion de la [guía de integridad de datos](https://qapractices.com/es/documentation/data-integrity/) en QAPractices. No es una colección de snippets que asumen que tu warehouse ya existe: es un laboratorio PostgreSQL autocontenido con seed determinista, una copia controlada de origen a destino, siete defectos sembrados y salidas versionadas que muestran exactamente qué control detecta cada corrupción.

## Qué demuestra el laboratorio

La línea base sana pasa todos los checks SQL dirigidos, reconcilia origen y destino, coincide con el fixture golden y supera la suite de Great Expectations. Después, las mutaciones muestran el límite de cada capa:

- los emails duplicados, las órdenes huérfanas, los totales nulos, los totales inconsistentes y las inversiones temporales los detecta el SQL dirigido;
- un drift de redondeo consistente mantiene iguales los conteos de filas y deja el destino internamente consistente, así que el SQL dirigido y la suite GX pasan mientras fallan la reconciliación por agregados, los checksums y el diff golden;
- las filas perdidas son invisibles para el invariante del total de la orden, pero la reconciliación por conteos sí las detecta;
- el diff golden estático detecta todas las mutaciones de este fixture, algo útil para una línea base conocida pero insuficiente como único control sobre datos de producción que cambian todo el tiempo.

Los resultados medidos están en `results/mutation-matrix.json`, `results/reconciliation-output.txt` y `results/gx-output.txt`. El JSON de la matriz también guarda el diff golden a nivel de fila para cada mutación. Los dos paneles SVG de evidencia se generan desde ese JSON; no están dibujados a mano.

## Requisitos

- Docker con el plugin Compose (probado con Docker Engine 29.10.1 y Compose v5.8.1)
- Node 20+ solo para el fixture opcional de UI/API

El laboratorio principal no necesita PostgreSQL, Python ni Great Expectations instalados localmente.

## Ejecutar el laboratorio principal

```bash
docker compose up --build --abort-on-container-exit --exit-code-from runner runner
docker compose run --rm --no-deps runner python generate_mutation_matrix_svg.py
```

El primer comando reconstruye la base desde `schema.sql` + `seed.sql`, copia source a target con `etl_copy.sql` y después aplica cada archivo de `mutations/` sobre una línea base limpia. Sale con código 0 cuando el harness se ejecutó bien; los fallos de las mutaciones son datos de la matriz, no errores del proceso.

Salidas:

| Archivo | Contenido |
|---|---|
| `results/mutation-matrix.json` | Matriz estable defecto × control en formato máquina; sin timestamps volátiles |
| `results/reconciliation-output.txt` | Transcripción legible con conteos, sumas, checksums y capas que dejan escapar el defecto |
| `results/gx-output.txt` | Resultado conciso de Great Expectations en baseline y mutaciones |
| `results/mutation-matrix.svg` | Visualización desktop defecto × control generada desde el JSON |
| `results/mutation-matrix-mobile.svg` | Visualización móvil defecto × control generada desde el JSON |
| `results/rounding-drift-diff.svg` | Diff desktop a nivel de fila para la mutación de redondeo consistente |
| `results/rounding-drift-diff-mobile.svg` | Diff móvil a nivel de fila para la mutación de redondeo consistente |

## Archivos

| Ruta | Qué hace |
|---|---|
| `schema.sql` | Crea tablas `source` con constraints y tablas `target` deliberadamente sin ellos |
| `seed.sql` | Clientes, órdenes, ítems y ventanas de validez deterministas |
| `etl_copy.sql` | Transición controlada mínima de source a target |
| `integrity_checks.sql` | Checks SQL dirigidos más la query de reconciliación source/target |
| `mutations/*.sql` | Siete controles negativos, un defecto por archivo |
| `golden/*.csv` | Fixture golden versionado del target sano |
| `run_integrity_lab.py` | Harness que resetea, muta, evalúa y escribe evidencia estable |
| `gx_expectations.py` | Suite correcta de Great Expectations 1.25 con query asset y `batch.validate(suite)` |
| `generate_mutation_matrix_svg.py` | Genera las variantes SVG de la matriz y del diff de redondeo desde el JSON medido |
| `mock-order-server.js` + `order-total.spec.ts` | Capa opcional UI/API para el caso sin acceso a la base de datos, con la sonda de API visible para inspección |

## Fixture opcional de UI/API

Úsalo cuando la pregunta no es “¿la fila almacenada está bien?” sino “¿el usuario ve el mismo valor que devolvió el backend?”

```bash
npm install
npm run serve:mock
# en otra terminal
npx playwright test order-total.spec.ts
```

El mock sirve `GET /orders/42` y `GET /api/orders/42` en `127.0.0.1:4317`. El fixture sano pasa con `@playwright/test` 1.66.1. Para el control negativo, corrompe solo el valor renderizado y vuelve a ejecutar:

```bash
DISPLAY_TOTAL=140.37 npm run serve:mock
npx playwright test order-total.spec.ts   # esperado: falla con unexpected value "$140.37"
```

## Discriminable por construcción

El harness no es teatro en verde. Cada mutación es un sabotaje con un patrón de detectores esperado, y el fixture UI/API tiene su propio control negativo mediante `DISPLAY_TOTAL`. Si el harness deja de detectar un defecto sembrado, la matriz cambia de inmediato.

Versiones fijadas: PostgreSQL 16.16, Python 3.12.12, psycopg 3.2.13, psycopg2-binary 2.9.11, SQLAlchemy 2.0.45, Great Expectations 1.25.0.
