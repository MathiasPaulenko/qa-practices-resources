# Selenium Best Practices — Companion

Recurso companion de [Selenium Best Practices: guía en español y práctica en vivo](https://qapractices.com/es/documentation/selenium-best-practices/).

Aquí está la evidencia ejecutable detrás de la guía. La suite de pytest corre Selenium contra el playground público de QA Practices y comprueba las cuatro familias de fallos que usa el artículo: localizadores mutables, renderizado asíncrono, referencias obsoletas del DOM y ventanas de timing. El benchmark mide lo que cuesta un sleep fijo cuando la página ya estaba lista.

## Qué muestra la evidencia

- En el benchmark versionado, `time.sleep(3.0)` tuvo una mediana de **3025ms**; `WebDriverWait` tuvo una mediana de **1033ms** para un contenido cuya demora sembrada era de **700ms**. El sleep fijo pasó, pero pagó unos **2325ms** de tiempo muerto por ejecución.
- Un sleep más corto tampoco lo resuelve: a los **500ms**, ese mismo contenido todavía no existe en la sonda.
- En `locator-rot` con seed 42, el id del botón cambia de `flaky-morph-0002` a `flaky-morph-6837`; buscar otra vez el primer id lanza `NoSuchElementException`, mientras que `[data-testid="flaky-morph"]` completa el ejercicio.
- En `stale-dom`, reutilizar el `WebElement` cacheado lanza `StaleElementReferenceException`; volver a buscar el elemento completa el ejercicio.
- En `timing`, el click durante la animación de entrada se ignora, mientras que esperar por `data-settled="true"` completa el ejercicio.

## Requisitos

- Python 3.10+
- Google Chrome instalado; Selenium Manager resuelve el driver
- Acceso de red a `https://qapractices.com`

Entorno canónico de medición: Windows 11 build 26300, Python 3.15.2, Selenium 4.53.0, pytest 8.3.5, Chrome 159.0.8154.112 headless. Los tiempos son una medición en ese entorno, no una constante universal.

## Ejecutar la suite

```bash
cd python
pip install -r requirements.txt
python -m pytest -q
```

Los tests apuntan por defecto al playground de producción. Para correrlos contra un build local, define primero `QAP_BASE_URL`:

```bash
export QAP_BASE_URL=http://localhost:4200
python -m pytest -q
```

## Regenerar los artefactos

Desde `python/`:

```bash
python run_wait_strategy_benchmark.py
python capture_playground_evidence.py
```

El benchmark hace 40 cargas reales de página (20 por estrategia) y tarda unos minutos. Regenéralo solo cuando quieras actualizar la evidencia publicada; las diferencias de red y navegador pueden mover los tiempos crudos aunque la demora sembrada de la página siga siendo 700ms.

Desde la raíz del companion:

```bash
python generate_wait_strategy_svg.py
```

Los SVG son una representación determinista de `artifacts/wait-strategy-runs.csv`; no incluyen datos de reloj.

## Archivos

| Ruta | Propósito |
|---|---|
| `python/test_wait_strategy_benchmark.py` | Comprueba las medianas citadas en el CSV y ejecuta en vivo el control negativo del sleep corto |
| `python/test_locator_contracts.py` | Demuestra que ids, textos y posiciones mutables fallan mientras los contratos estables sobreviven |
| `python/test_stale_dom_contracts.py` | Demuestra que las referencias cacheadas mueren tras el re-render y que volver a buscar recupera el control |
| `python/test_timing_contracts.py` | Demuestra que la animación y la carrera exigen sincronizar con el estado terminal |
| `python/run_wait_strategy_benchmark.py` | Regenera las mediciones crudas de esperas |
| `python/capture_playground_evidence.py` | Regenera los transcripts de texto |
| `artifacts/wait-strategy-runs.csv` | Filas crudas usadas por el gráfico del artículo |
| `artifacts/locator-contract-transcript.txt` | Transcript determinista de locator-rot |
| `artifacts/failure-mode-probes.txt` | Salida de las sondas para las cuatro familias de fallos |
| `artifacts/selenium-wait-strategy-distribution*.svg` | Gráficos desktop y móvil generados desde el CSV |

## Casos discriminables

El harness está hecho para fallar cuando cambia el contrato del playground. Los controles negativos son:

- `test_short_fixed_sleep_misses_state_that_explicit_wait_waits_for` falla si el contenido ya está visible a los 500ms o si la visibilidad explícita nunca llega.
- `test_mutable_id_dies_while_testid_contract_completes` falla si el id mutado sigue siendo válido o si desaparece el contrato estable `data-testid`.
- `test_cached_reference_dies_but_refinding_completes` falla si el nodo re-renderizado deja de quedar obsoleto.
- `test_animation_click_requires_the_settled_state` falla si los clicks durante la animación se aceptan o si el contrato de estado settled nunca aparece.

Esos fallos son precisamente la señal buscada: demuestran que los tests miden el comportamiento que afirma la guía en lugar de pasar en verde sin probar nada.
