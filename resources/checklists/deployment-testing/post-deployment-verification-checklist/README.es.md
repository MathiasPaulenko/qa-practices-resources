# Checklist de Verificación Post-Deploy — Companion

Companion ejecutable del recurso [Checklist de Verificación Post-Deploy](https://qapractices.com/es/checklists/post-deployment-verification-checklist).

Los archivos ejecutables cubren las partes de las primeras dos horas que sí se pueden verificar desde una terminal: salud del release, un endpoint smoke específico del release, una pasada mínima de Playwright y la checklist importable. Todo se maneja con variables de entorno, así que nada apunta a un host de producción hardcodeado.

## Archivos

| Archivo | Contenido |
|---|---|
| `checklist-items.csv` | Los 68 ítems de la checklist con área y riesgo, listos para importar en un ticket o spreadsheet |
| `health-check.sh` | Check con curl + Node de que `/health` devuelve 200, `status` es `healthy` y los componentes requeridos reportan `up` |
| `smoke-test.js` | Smoke test con k6 (5 VUs, 30s) contra una ruta crítica del release, con umbrales de latencia p95 y error rate |
| `post-deployment-verification.spec.ts` | Spec inicial de Playwright para identidad del release y una ruta crítica |
| `package.json` | Dependencia local de `@playwright/test` y script npm para la spec inicial |
| `mock-health-server.mjs` | Servidor local determinista de health usado para probar `health-check.sh` |
| `verify-health-check.sh` | Corre los casos healthy y cache-down y compara su salida contra los transcripts versionados |
| `evidence/health-check-pass.txt` | Salida PASS esperada para la respuesta healthy del mock |
| `evidence/health-check-fail.txt` | Salida FAIL esperada cuando `cache` reporta `down` |
| `evidence/health-check-transcript.txt` | Transcript combinado PASS/FAIL mostrado en el recurso del sitio |

## Uso

- `BASE_URL=https://api.yourdomain.com ./health-check.sh` — corre apenas termina el deploy; sale con error ante un no-200, un estado distinto de `healthy` o cualquier componente requerido que no esté `up`.
- `k6 run -e BASE_URL=https://api.yourdomain.com -e SMOKE_PATH=/health smoke-test.js` — pasada corta de carga contra la ruta que tocó el release; falla si el p95 supera 500 ms o los errores superan 1%.
- `npm install` — instala una sola vez la dependencia local `@playwright/test`, necesaria antes de correr la spec.
- `npx playwright install chromium` — descarga el navegador una vez en una máquina que todavía no lo tenga.
- `BASE_URL=https://app.yourdomain.com EXPECTED_VERSION=2026.12.23 CRITICAL_PATH=/checkout npx playwright test post-deployment-verification.spec.ts --reporter=list` — verifica identidad del release y la ruta crítica.
- En git-bash/MSYS de Windows, antepone `MSYS_NO_PATHCONV=1` a los comandos del spec y de k6 — la shell reescribe valores como `CRITICAL_PATH=/checkout` o `SMOKE_PATH=/health` como rutas de Windows; el spec falla con un `ERR_FILE_NOT_FOUND` críptico y k6 sale con código 99 tras una pared de warnings de URL inválida que nunca mencionan la causa real.
- `./verify-health-check.sh` — repite los casos locales healthy y cache-down y compara la salida byte por byte con la evidencia versionada.
- Importa `checklist-items.csv` en el ticket del release antes del deploy y marca los ítems durante la ventana en lugar de reconstruir la lista a mano.

Los umbrales de k6 son puntos de partida, no criterios universales de rollback. Escribe la tabla de rollback específica del release antes del deploy, como exige la sección 9 de la checklist.

Recurso en el sitio: [qapractices.com/es/checklists/post-deployment-verification-checklist](https://qapractices.com/es/checklists/post-deployment-verification-checklist)
