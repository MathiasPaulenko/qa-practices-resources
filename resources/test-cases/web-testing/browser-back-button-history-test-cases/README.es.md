# Casos de prueba del botón Atrás — Companion ejecutable

Companion ejecutable de [Casos de prueba del botón Atrás con un lab BFCache vivo](https://qapractices.com/es/test-cases/browser-back-button-history-test-cases/).

El companion tiene tres piezas:

1. `fixture/server.mjs` — un fixture SPA tipo TaskFlow sin dependencias externas, con filtros de dashboard, navegación board/task, modal en query string, pestañas hash, formulario PRG, login/logout, redirect 301, documento 404 y enlace a un host externo.
2. `tests/history-contract.spec.ts` — 13 tests de Playwright 1.66.1 que cubren el contrato funcional de Back/Forward.
3. `tests/capture-*.mjs` — capturas de evidencia contra el playground vivo de QAPractices, incluida la sonda BFCache no soportada.

## Ejecutar los tests de contrato

```bash
npm install
npm test
```

`playwright.config.ts` levanta el fixture automáticamente en `http://localhost:4173`. La corrida registrada en `evidence/playwright-output.txt` pasó 13/13 tests con Chromium 161.0.8219.4.

Controles útiles del fixture:

- `POST /__reset` reinicia el contador de guardados.
- `GET /__state` expone contadores del lado servidor como `settingsSaves`.
- `/__mode/correct` y `/__mode/broken` cambian el comportamiento correcto/roto del router y del login.
- `/__cache/no-store` y `/__cache/unsafe` cambian la cabecera de caché del HTML autenticado.

## Descargas de la matriz

`matrix-source.json` es la fuente única. Regenera los artefactos públicos con:

```bash
npm run matrix
```

Escribe:

- `browser-back-button-history-test-cases.json`
- `browser-back-button-history-test-cases.csv`
- `generated/test-case-tables.en.md`

Las tablas Markdown en inglés del recurso de QAPractices se generan desde las mismas 20 filas; el recurso en español las traduce fila a fila sin cambiar IDs, datos de prueba ni resultados esperados.

## Evidencia del playground

```bash
npm run capture:playground
```

Esta sonda recorre los escenarios deterministas con seed `42` y escribe `evidence/playground-spa-redirect-evidence.json`:

- `/playground/edge-cases/spa-navigation?seed=42` — la navegación cliente conserva el boot id y se distingue de una recarga completa por los contadores de memoria/storage.
- `/playground/edge-cases/redirect-chain?seed=42` — una cadena de cuatro pasos con `assign` vuelve a `step=3`; con `replace` se salta la cadena y vuelve a la página centinela.

Los identificadores `spaJump` y `navboot`, específicos de cada corrida, se normalizan en el JSON para que dos capturas con seed 42 puedan compararse byte a byte; los contadores y los booleanos de boot id son el oráculo.

## Sonda BFCache — no soportada por diseño

```bash
npm run capture:bfcache
```

El script ejecuta tres sondas contra `/playground/browser-state/history-restoration/`:

1. arranque stock de Playwright;
2. arranque custom de Chrome sin los switches con los que Playwright desactiva BFCache;
3. el mismo arranque custom con el veto `unload` real del escenario armado.

La corrida medida en Chrome 159 está en `evidence/bfcache-probe-evidence.json`. Playwright stock recargó el documento (`persisted=false`, segundo `load`, salto de timer `0`). La sonda custom lo restauró (`persisted=true`, formulario restaurado, sin segundo `load`, salto de timer alrededor de `1232 ms`). Con el veto `unload` armado, Chrome 159 siguió informando `unloadFired=false` y restauró la página.

Se llama **sonda no soportada** a propósito, no test de regresión. Playwright desactiva BFCache por defecto y documenta el testing de restauraciones BFCache como no soportado porque la restauración no emite el ciclo de navegación del que depende su objeto `Page`. Usa la sonda para aprender física del navegador; no la copies a CI como si fuera un contrato estable.

La captura optimizada es `evidence/bfcache-restoration-chrome-159.mp4` (h264, 1214×720, unos 7,3 segundos). Hace falta `ffmpeg` en `PATH` para regenerarla.

## Controles negativos discriminables

```bash
npm run measure:negative-controls
npm run validate:negative-controls
```

La medición copia el companion en un directorio temporal limpio, ejecuta allí la suite completa de 13 tests e invierte una guardia cada vez sin tocar el working tree. Solo escribe `evidence/negative-control-matrix.json` y `.csv` cuando los fallos medidos coinciden con el oráculo.

Medido con Chromium 161.0.8219.4:

- baseline: 13/13 passed;
- guardia `popstate` invertida: 10/13 passed, con TC-001, TC-002 y TC-006 fallando;
- guardia de redirect de login invertida: 11/13 passed, con TC-010 y TC-011 fallando.

El fallo de TC-002 es comportamiento real de la suite completa: la inversión también rompe el renderizado `popstate` del modo correcto además de corregir el control negativo del modo roto. Por eso la matriz mide toda la suite en vez de solo los dos casos de control.

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica. Reescribir la evidencia canónica es una operación de mantenimiento: define `EVIDENCE_WRITE_CANONICAL=1` para los specs de Playwright, o pasa `--write-canonical` a los scripts independientes.
