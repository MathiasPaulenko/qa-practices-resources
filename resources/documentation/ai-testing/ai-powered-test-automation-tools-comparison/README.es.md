# Comparativa de alternativas a Testim — Companion

Companion de [Alternativas a Testim: coste, lock-in y self-healing](https://qapractices.com/es/documentation/ai-powered-test-automation-tools-comparison). Las afirmaciones del artículo sobre locator rot, cadenas de fallback y falsos verdes son ejecutables aquí contra el playground seed-determinista de QAPractices.

## Archivos

| Archivo | Contenido |
|---|---|
| `src/self_healing_fallback.py` | Cadena de fallback con verificación de identidad para Selenium 4.x: cada candidato debe confirmar un ancla de identidad antes de contar como heal, con log de decisiones completo |
| `src/smart_tests_subset.sh` | Selección predictiva de CloudBees Smart Tests (antes Launchable) con la secuencia actual del CLI `smart-tests` |
| `tests/test_self_healing_fallback.py` | Cinco tests de navegador contra el playground locator-rot en vivo, incluido el caso de rechazo de elemento equivocado |
| `tests/probe_locator_rot.py` | Regenera el JSON de evidencia de locator-rot (secuencia de mutación de ids, etiquetas y orden con seed 42) |
| `tests/probe_locator_playground.py` | Regenera el JSON de evidencia broad-vs-anchored (2.000 coincidencias contra 1) |
| `evidence/locator-rot-mutation-seed-42-2026-12-25.json` | Secuencia de mutación capturada: ids, etiquetas, reshuffles y supervivencia de locators |
| `evidence/locator-playground-wide-vs-anchored-seed-42-2026-12-25.json` | Conteos capturados: el fallback amplio matchea 2.000 nodos, el target anclado 1, overlap 1 |
| `tool-facts.json` | Matriz verificada de pricing, licenciamiento y mecanismos de las diez herramientas de la comparativa, con fuentes y fecha de verificación |
| `.github/workflows/ai-test-automation-comparison.yml` (raíz del repo) | Workflow de CI que ejecuta la suite de navegador en cada cambio de este companion |

## Ejecutar la suite de navegador

```bash
python -m pip install selenium pytest
python -m pytest tests/test_self_healing_fallback.py -v
```

La suite corre Chrome headless contra `https://qapractices.com/playground/flaky-elements/locator-rot/?seed=42`. La verificación del 2026-12-25 pasó 5/5 con Python 3.15 y selenium 4.53.

Casos discriminables que la suite protege:

- `test_fallback_heals_after_id_mutation` depende de que `data-testid` sobreviva la mutación del id. Si el playground pierde el atributo, este test falla.
- `test_wrong_element_heal_is_rejected` depende de que el ancla de identidad se aplique. Quita la verificación del helper y el heal al elemento equivocado pasa — este test falla.
- `test_fallback_without_identity_anchor_accepts_wrong_element` es el control: la misma cadena *sin* ancla sana hacia el botón equivocado. Ese es el mecanismo del falso verde, demostrado en una sola aserción.

## Regenerar la evidencia

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/probe_locator_rot.py
python tests/probe_locator_playground.py
```

Ambas sondas golpean producción y reescriben los JSON de `evidence/`. Los archivos no llevan timestamps ni valores dependientes de la máquina, así que una corrida limpia contra un escenario sin cambios produce output byte-idéntico. Si alguna sonda diverge del JSON versionado, o cambió el escenario del playground o el artículo quedó viejo — las dos cosas conviene saberlas.

## Requisitos

- Python 3.13+
- selenium 4.x y un Chrome local para los tests de fallback
- Python Playwright para las sondas
- CLI `smart-tests` (opcional, solo para el script de selección predictiva): `pip install smart-tests`

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica (igualdad byte a byte cuando el artefacto es determinista, campos clave cuando son datos de medición). Reescribir la evidencia canónica es una operación de mantenimiento y requiere el flag explícito `--write-canonical`.
