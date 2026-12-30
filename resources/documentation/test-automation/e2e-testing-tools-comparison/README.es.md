# Selenium vs Cypress vs Playwright — benchmark de CI reproducible

Companion ejecutable de la guía de QA Practices
[Selenium vs Cypress vs Playwright: benchmark CI 2026](https://qapractices.com/es/documentation/e2e-testing-tools-comparison).

En lugar de comparar tablas de características, este repositorio ejecuta **los mismos tres escenarios con
semilla fija** contra el [playground de QA Practices](https://qapractices.com/es/playground) en producción
con las tres herramientas, y mide tiempo total, duración por escenario, speedup en paralelo y artefactos de
depuración.

## Versiones fijadas

| Herramienta | Versión | Binding |
|---|---|---|
| Playwright | 1.66.1 | `@playwright/test` (JavaScript) |
| Cypress | 16.7.0 | `cypress` (JavaScript) |
| Selenium | 4.55.0 | `selenium-webdriver` (JavaScript) |

JavaScript en las tres, cero reintentos, Chrome headless: lo que se compara es el runner, no el lenguaje.

## Escenarios medidos

Todos los escenarios golpean el playground de producción con datos sembrados, así que cualquiera puede
reproducir los números:

| Escenario | Zona del playground | Qué ejercita |
|---|---|---|
| `checkout` | ecommerce-flow / catalog-cart | Formulario multipaso, iframes de pago, cupón `QAP-FFEC`, tarjeta rechazada `4000 0000 0000 0002` y luego válida `4242 4242 4242 4242`, orden `ORD-C9670970` |
| `flaky-timing` | escenario de timing inestable | Renderizado diferido, aserciones sensibles a carreras, estrategia de espera |
| `network` | rest-crud | Intercepción de red / estados de UI guiados por API |

Hay dos specs adicionales que son **checks de capacidad**, no se cronometran: `iframes` (interacción con
iframes anidados) y `network-interception` (mock de respuestas). Sus resultados van a
`capability-matrix.json`.

## Cómo ejecutarlo

```bash
npm ci

# Humo: una repetición, un worker (~4 minutos)
npm run bench:quick

# Benchmark completo: 3 repeticiones x 1 y 4 workers por herramienta
npm run bench

# Solo la matriz de capacidades (rápido)
npm run test:iframes

# Medición de artefactos de depuración (aparte, porque trazas y vídeo cambian el coste de ejecución)
node bench/measure-artifacts.mjs

# Generar los SVG desde benchmark-summary.json
npm run charts
```

La corrida canónica medida está versionada en `results/` (`benchmark-summary.json` y `.csv`,
`capability-matrix.json`, `artifact-summary.json`, más el stdout/stderr crudo en `results/raw/`).
Las reproducciones escriben en `results/local/` (gitignored) para no pisar la evidencia:

- `benchmark-summary.json` / `.csv` — medianas por corrida y agregadas, p95, speedup, entorno.
- `capability-matrix.json` — pass/fail por capacidad y herramienta.
- `artifact-summary.json` — qué produce cada runner para depurar una corrida verde, en bytes.
- `raw/` — stdout/stderr intactos de cada corrida, para auditar los números.

## Qué mide el harness (y qué no)

- `wallClockMs` — tiempo externo del proceso, de principio a fin. Es el número que importa para el coste de CI.
- `runnerDurationMs` — la duración de suite que reporta la propia herramienta.
- `medianRunnerOverheadMs` — wall-clock menos duración del runner: arranque, lanzamiento del navegador y teardown.
- `medianScenarioMs` — mediana de duraciones individuales por escenario.

**No** mide experiencia de autoría, coste de migración ni tasas de flakiness a lo largo de semanas: eso
requiere un proyecto real, y la guía lo dice explícitamente.

## Notas de reproducción

- El playground es un sitio en producción. Los escenarios usan datos sembrados y deterministas, pero la
  latencia de red varía; por eso el benchmark usa repeticiones y medianas en vez de corridas únicas.
- Cypress reescribe `window.parent` en iframes same-origin cuando `modifyObstructiveCode` está activo (el
  default), lo que rompe los iframes de pago del playground. La config lo desactiva — ver
  `cypress.config.mjs`. Este es exactamente el tipo de hallazgo para el que existe el benchmark.
- Cypress 16.7 paraleliza con el flag `--workers` de CLI; no hace falta cuenta de Cloud.
- Las copias de specs generadas viven en `tests/*/bench-generated/` durante la corrida y se limpian después.
