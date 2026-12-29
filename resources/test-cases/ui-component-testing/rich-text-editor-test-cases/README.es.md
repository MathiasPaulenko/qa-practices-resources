# Casos de prueba de editor de texto enriquecido — companion ejecutable

Companion de [Casos de Prueba de Editor de Texto Enriquecido en Vivo](https://qapractices.com/es/test-cases/rich-text-editor-test-cases/). La spec se ejecuta contra los laboratorios públicos y sembrados de QAPractices; no necesita una app local, credenciales ni un editor simulado.

## Contenido

| Archivo | Contenido |
|---|---|
| `rich-text-editor-test-cases.csv` | Matriz importable con los 46 casos TC-RTE: precondiciones, datos, pasos, oráculo, URL de práctica, entorno de ejecución y prioridad |
| `rich-text-editor-test-cases.json` | Versión machine-readable de la misma matriz de 46 casos |
| `rich-text-editor.spec.ts` | Cuatro verificaciones Playwright 1.48 contra producción: selección/formato, sanitización de pegado, undo/redo y contratos de portapapeles |
| `playwright.config.ts` | `baseURL=https://qapractices.com`, Chromium y trace conservado en caso de fallo |
| `evidence/playwright-output.txt` | Corrida verde real capturada contra producción |

## Ejecutar

```bash
npm install
npx playwright install chromium
npm test
```

La corrida capturada pasó 4/4 tests en 22,3 segundos. La spec usa seed `42`, así que el objetivo de formato siempre es `release`, el marker de pegado es `PST-BB3D` y el token de portapapeles es `CLIP-B035`.

## Qué demuestran las verificaciones en vivo

1. `seed 42 formats the target word and exposes it in serialized state` — `#ed-select-target` más `#ed-bold` dejan `release` marcado como bold dentro de `data-editor-state`; la aserción lee bloques y segmentos semánticos, no el `innerHTML` dependiente del navegador.
2. `seeded paste strips active markup differently in sanitize and preserve lanes` — el mismo payload sembrado llega al carril sanitize como texto plano y al carril preserve como estructura bold/italic/lista; `<script>` nunca ejecuta. Un segundo payload fijo tipo Word añade contaminación `mso-`/`<o:p>` al mismo pipeline.
3. `undo and redo cross the paste boundary without resurrecting dirty markup` — `Control+Z` devuelve el editor preserve al texto plano exacto anterior al paste y `Control+Y` restaura el contenido pegado ya sanitizado.
4. `clipboard denial feedback and paste-only normalization are machine-readable` — el fallo de permiso simulado expone `error/none`, mientras el input paste-only normaliza espacios y bloquea la entrada normal de caracteres.

## Control discriminable

Este harness no es teatro en verde. Estas mutaciones tienen que hacerlo fallar:

- Si el pipeline de paste deja de eliminar `<script>`, el segundo test falla en `window.qapPasteAttack` o en el oráculo de tags eliminados.
- Si la serialización deja de exponer marcas inline en `data-editor-state`, el primer test falla en el segmento `release` y en el contrato `boldChars`.
- Si undo guarda el paste crudo en vez de la inserción sanitizada, el tercer test falla porque el estado previo o la estructura rehecha ya no coinciden.
- Si los fallos de portapapeles dejan de aparecer en `data-clipboard-feedback`, el cuarto test falla de inmediato.

Al verificar una build local del playground, muta uno de esos comportamientos y reejecuta `npm test`; el fallo esperado es la evidencia de que el oráculo es real.

## Límites

Los laboratorios en vivo cubren formato, selección, paste, undo/redo y feedback de portapapeles. No sustituyen pruebas de persistencia con backend, integración real del portapapeles del sistema operativo, matrices táctiles móviles, edición colaborativa ni pasadas con lector de pantalla. Esas filas quedan marcadas explícitamente como entornos manual, backend o vendor en la matriz.
