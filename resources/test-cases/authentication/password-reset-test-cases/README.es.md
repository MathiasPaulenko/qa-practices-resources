# Casos de prueba de reset de contraseña — Companion

Archivos complementarios de [Casos de prueba de reset de contraseña que puedes ejecutar](https://qapractices.com/es/test-cases/password-reset-test-cases).

## Archivos

| Archivo | Contenido |
|---|---|
| `password-reset-test-cases.csv` | Matriz importable de 24 casos con precondiciones, datos, pasos, oráculo esperado, etiqueta de ejecución y prioridad |
| `password-reset-test-cases.json` | Versión machine-readable de la misma matriz |
| `generate_matrix.py` | Regenera los dos artefactos de la matriz desde los datos canónicos |
| `playwright/password-reset-evidence.spec.ts` | Nueve comprobaciones Playwright contra el playground en vivo y con seed |
| `tests/mock_reset_server.py` | Fixture backend local determinista en modo seguro/vulnerable |
| `tests/test_reset_request.py` | Contratos de enumeración, formato inválido, Host header, returnTo, fallo de entrega, SSO y contenido del email |
| `tests/test_reset_confirm.py` | Contratos de completado válido, confirmación, contraseña vieja/nueva, invalidación de sesiones/API tokens y MFA |
| `tests/test_token_security.py` | Contratos de replay, tokens reemplazados, manipulación/binding, fuerza bruta, Referrer-Policy, portabilidad y entropía |
| `tests/test_password_policy.py` | Contratos de contraseña débil y reutilización actual/reciente |
| `tests/test_rate_limiting.py` | Contrato de rate limiting en solicitudes de reset |
| `tests/test_audit_log.py` | Contratos de auditoría del ciclo y redacción de secretos |
| `tests/capture_reset_evidence.py` | Captura única de mediciones de timing y evidencia de Host header hostil |
| `tests/capture_reset_browser_evidence.py` | Graba el ciclo de navegador con seed como mp4 más composite de frames y escribe un manifiesto de captura con timestamps |
| `tests/generate_reset_timing_chart.py` | Reconstruye el SVG de timing byte a byte desde las mediciones JSON versionadas |
| `tests/generate_negative_control_matrix.py` | Reconstruye el JSON y SVG de la matriz segura/vulnerable byte a byte desde la evidencia pytest versionada |
| `tests/capture_reset_session_invalidation_evidence.py` | Captura evidencia por frames de que una sesión existente sobrevive brevemente al completado y se invalida en la siguiente interacción |
| `postman/password-reset-test-cases.postman_collection.json` | Collection ejecutable de 12 requests contra el mock local |
| `evidence/reset-lifecycle-seed-42.mp4` | Ciclo de navegador grabado con seed: rechazo de contraseña débil, completado válido, rechazo de replay y transición de credencial |
| `evidence/reset-lifecycle-keyframes-seed-42.webp` | Seis frames reales de esa captura como fallback estático |
| `evidence/reset-session-invalidation-keyframes-seed-42.webp` | Tres frames reales de invalidación de sesión tras reset |
| `evidence/negative-control-matrix.svg` / `.json` | Matriz visual y machine-readable del control seguro/vulnerable |
| `evidence/` | Salidas capturadas de Playwright, pytest, Newman, timing, Host header, ciclo de navegador e invalidación de sesión |

## Evidencia Playwright

```bash
npm install
npx playwright install chromium
npm test
```

La suite corre contra `https://qapractices.com/playground/auth/password-reset?seed=42`. La verificación del 2026-12-24 pasó 9/9 tests con Playwright 1.61.1; la salida está en `evidence/playwright-output.txt` y el resumen de ejecución en `evidence/playwright-evidence.json`.

El playground prueba el ciclo visible en navegador: emisión de token con seed, completado válido, consumo single-use, expiración tras envejecer el store, tokens reemplazados, rechazo de contraseña débil/actual, muerte de la contraseña vieja, ausencia de auto-login e invalidación de sesión al interactuar. No prueba la entrega de email, el manejo de Host headers, la auditoría ni el rate limiting de tu backend.

## Ciclo de navegador grabado

```bash
python tests/capture_reset_browser_evidence.py
```

El script de captura graba el flujo real con seed contra producción usando Python Playwright y lo codifica con ffmpeg. El mp4, el composite y el manifiesto canónicos quedan en `evidence/`; cuando hay un checkout de `qa-practices-web` al lado de este repositorio, el script también los copia byte a byte en los assets del sitio. Define `QAP_WEB_ROOT` para usar otro checkout web. Sin checkout web, la captura del companion igualmente termina. Instala la dependencia opcional de navegador con `python -m pip install playwright` y `python -m playwright install chromium` antes de ejecutarlo.

La captura del 2026-12-24 usó Python Playwright 1.65.3 y ffmpeg 9.1. Produjo un mp4 de 10,13 segundos (680x748, h264 baseline, 152 frames), un composite WebP de seis frames y `evidence/reset-lifecycle-seed-42.json`. El manifiesto guarda el estado DOM después de cada acción, los hashes de salida y el digest de la grabación cruda. Cubre TC-005, TC-007, TC-012 y TC-016: rechazo de contraseña débil sin consumir el token, completado válido sin auto-login, rechazo de replay y transición de credencial vieja/nueva.

## Invalidación de sesión grabada

```bash
python tests/capture_reset_session_invalidation_evidence.py
```

El script captura tres frames reales del navegador contra producción en lugar de grabar un segundo vídeo: una sesión existente antes del reset, la misma sesión todavía activa justo después de completarlo y `invalidated` tras el siguiente sync del workspace. Esa transición discreta es el oráculo de TC-017. El composite WebP y el manifiesto canónicos quedan en `evidence/` y se copian byte a byte en un checkout de `qa-practices-web` vecino o configurado cuando existe.

La captura del 2026-12-24 produjo un composite WebP de 1020x388 y `evidence/reset-session-invalidation-seed-42.json`. El manifiesto guarda timestamps, estado DOM después de cada acción, hashes de frames y la transformación exacta de crop/etiqueta.

## Harness de contrato backend

```bash
cd tests
python -m pip install -r requirements.txt
python -m pytest -q
```

La ejecución por defecto levanta el mock seguro embebido. La corrida del 2026-12-24 pasó 24/24 checks con pytest 8.3 + httpx 0.28; la salida y los oráculos quedaron versionados en `evidence/backend-evidence-output.txt` y `evidence/backend-evidence.json`.

El control negativo importa tanto como la corrida verde:

```bash
cd tests
AUTH_MOCK_MODE=vulnerable python -m pytest -q
```

En modo vulnerable, la corrida del 2026-12-24 produjo 13 fallos esperados y 11 passes. Los fallos discriminan controles reales: el timing de enumeración se separa, los Host headers hostiles envenenan enlaces, el replay funciona, la fuerza bruta de tokens no se frena, los artefactos viejos sobreviven, Referrer-Policy desaparece y la auditoría filtra secretos. Las filas que pasan son comportamiento independiente de la política o rutas del fixture que no forman parte del oráculo del control negativo.

`tests/generate_negative_control_matrix.py` reconstruye `evidence/negative-control-matrix.json` y `evidence/negative-control-matrix.svg` byte a byte desde los dos archivos pytest versionados y la salida vulnerable de terminal. El JSON conserva cada oráculo, observación segura, resultado vulnerable y primera señal de aserción; el SVG convierte eso en una matriz visual de 24 filas.

Para adaptar el harness a un staging, define `RESET_BASE_URL` y revisa las constantes de `tests/conftest.py` para emails y contraseñas de prueba. El harness asume endpoints JSON tipo `/auth/reset-request`, `/auth/reset-confirm`, `/auth/login`, más un adaptador de mailbox/auditoría solo para testing. Si tu servicio usa otros nombres, cambia las funciones helper en lugar de debilitar las aserciones.

## Evidencia Postman/Newman

Levanta el mock local en una terminal:

```bash
python tests/mock_reset_server.py
```

Después ejecuta la collection:

```bash
npx newman run postman/password-reset-test-cases.postman_collection.json --color off
```

La corrida del 2026-12-24 ejecutó 12 requests y 12 assertions con Newman 6.2.3, todas verdes. La salida está versionada en `evidence/postman-output.txt` y resumida en `evidence/postman-evidence.json`.

## Regeneración de evidencia

`tests/capture_reset_evidence.py` se ejecutó una vez contra el mock embebido y sus mediciones quedaron versionadas en:

- `evidence/reset-timing-data.json` — 20 timings alternados de reset para email registrado/desconocido en modo seguro y vulnerable.
- `evidence/host-header-evidence.json` — request con Host/X-Forwarded-Host hostil y enlace generado en cada modo.

`tests/generate_reset_timing_chart.py` reconstruye `evidence/enumeration-timing.svg` byte a byte desde el JSON de timing versionado. No hace falta volver a medir para verificar el gráfico; la regeneración es la prueba de reproducibilidad. En la captura, las medianas seguras fueron 26,01 ms registrado frente a 25,93 ms desconocido; en modo vulnerable se separaron a 41,16 ms frente a 1,90 ms.

## Etiquetas de ejecución

La matriz no finge que todo se puede automatizar en navegador:

- `playground-verified`: el comportamiento central se ejecuta en el playground en vivo con seed.
- `backend-contract`: oráculo del servidor, demostrado contra el contrato del mock incluido.
- `manual-interception`: hace falta proxy de navegador o inspección de tags para verificarlo completo.
- `manual-ux`: requiere verificación humana en navegador, password manager o tecnología asistiva.

Recurso del sitio: [qapractices.com/es/test-cases/password-reset-test-cases](https://qapractices.com/es/test-cases/password-reset-test-cases)

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, la salida incluye una comparación de la captura nueva contra la evidencia canónica (campos clave para datos de medición, igualdad byte a byte para artefactos deterministas). Reescribir la evidencia canónica es una operación de mantenimiento: pasa `--write-canonical` a pytest (los scripts aceptan el mismo flag directamente).
