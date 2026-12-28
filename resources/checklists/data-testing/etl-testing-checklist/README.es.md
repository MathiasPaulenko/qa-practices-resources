# Checklist de Testing ETL — Companion Ejecutable

Kit de verificación ejecutable para la [checklist de testing ETL](https://qapractices.com/es/checklists/etl-testing-checklist/). Cada número que la checklist cita sale de este repositorio, y la suite de tests reejecuta el pipeline para que las afirmaciones no puedan degradarse en silencio.

## Qué contiene

- `fixtures/orders_source.csv` — un extracto fuente de 50 filas con defectos sembrados a propósito: una fila sin `order_id`, una con total negativo, una con email malformado, dos filas de cuentas internas de prueba que las reglas de negocio excluyen, y dos duplicados reextraídos. Las ciudades UTF-8 (`São Paulo`, `München`) demuestran que la codificación sobrevive al pipeline.
- `tools/etl_harness.py` — un simulador de pipeline por lotes: extracción, filtrado, validación, deduplicación y carga. Cada fila fuente cae en exactamente un bucket (`loaded`, `rejected`, `filtered`, `deduplicated`) con su registro de auditoría, las filas rechazadas van a cuarentena con su razón de rechazo, y la carga es idempotente (`INSERT OR IGNORE` con clave `order_id`).
- `sql/reconciliation.sql` — el paquete de reconciliación: censo de buckets, la identidad contable, totales de control por moneda, la verificación cruzada fact-vs-auditoría y la visibilidad de cuarentena.
- `tools/verify_reconciliation.py` — ejecuta el pipeline y corre cada query del paquete contra el warehouse resultante.
- `tools/drill_silent_drop.py` — el drill de pérdida silenciosa, ejecutable: sabotea una copia en memoria del harness para que las filas deduplicadas se descarten sin registro de auditoría, y la identidad de reconciliación se rompe con exactamente 2 filas sin contabilizar.
- `expectations/gx_orders_validation.py` — una puerta de validación con Great Expectations 1.25 sobre el extracto crudo. Cuatro expectations fallan sobre los defectos sembrados; ese fallo es el comportamiento correcto.
- `evidence/` — transcripciones verbatim de ejecuciones reales, incluidos drills negativos, con hashes sha256 en `manifest.json`.

## Requisitos

Python 3.10 o superior. Lo que obtenés depende de tu intérprete, porque Great Expectations 1.x todavía no soporta Python 3.15 (`requires_python < 3.15` en PyPI, verificado contra 1.25.0 — la última release):

| Tu Python | Lo que instala pip | Lo que obtenés |
|---|---|---|
| 3.10 – 3.14 | pytest, pandas, Great Expectations | La suite completa: **18 passed**, más la puerta de validación GX |
| 3.15+ | solo pytest | **17 passed + 1 skipped** — el test de la puerta GX se salta solo de forma declarada; el harness, el paquete de reconciliación y el drill corren igual, nunca dependieron de GX |

Los markers de entorno en `requirements.txt` hacen esto automático: en 3.15 pip omite limpiamente Great Expectations y pandas en vez de fallar toda la instalación atómicamente. pandas lleva el mismo marker porque todo lo que la consume depende de GX — instalarla en 3.15 sería peso muerto. `python expectations/gx_orders_validation.py` y `python tools/capture_evidence.py` necesitan el entorno completo, así que corren solo en Python 3.10 – 3.14.

## Cómo ejecutarlo

```bash
python -m venv .venv && source .venv/bin/activate   # o .venv\Scripts\activate en Windows
pip install -r requirements.txt
python tools/etl_harness.py
python tools/verify_reconciliation.py
python tools/drill_silent_drop.py
python expectations/gx_orders_validation.py   # solo Python 3.10 – 3.14
python -m pytest tests -q
```

El harness imprime el informe de verificación que la checklist cita:

```text
reconciliation: 50 = 43 loaded + 3 rejected + 2 filtered + 2 deduplicated [OK]
rerun proof: second run of the same batch inserted 0 new rows (fact_orders still 43) [OK]
```

## Los dos drills que vale la pena leer

Ejecutá `python tools/drill_silent_drop.py` (o leé `evidence/drill-silent-drop-breaks-identity.txt`): sabotea el pipeline para que las filas deduplicadas se descarten sin registro de auditoría — la clásica pérdida silenciosa de datos. La carga sigue produciendo 43 filas en fact y todo parece ir bien, excepto que la identidad de reconciliación se rompe con exactamente 2 filas sin contabilizar. Esa ruptura es lo que hay que alertar en producción.

`evidence/drill-gx-clean-fixture-green.txt` es el control negativo: quitando los defectos sembrados en memoria, las mismas seis expectations pasan en verde completo, lo que prueba que la ejecución en rojo la causan los defectos y no reglas rotas.

## Regenerar la evidencia

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica (igualdad byte a byte cuando el artefacto es determinista, campos clave cuando son datos de medición). Reescribir la evidencia canónica es una operación de mantenimiento y requiere el flag explícito `--write-canonical`.

```bash
python tools/capture_evidence.py
```

La captura aborta sin escribir nada si un drill no produce el resultado esperado. El tiempo de pytest y las rutas locales del venv se normalizan y los saltos de línea son LF; nada más se edita, así que ejecuciones idénticas producen transcripciones byte a byte idénticas.
