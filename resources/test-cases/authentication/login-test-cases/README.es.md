# Casos de prueba de login — Companion

Archivos companion de [25 casos de prueba de login que sí puedes verificar](https://qapractices.com/es/test-cases/login-test-cases).

## Archivos

| Archivo | Contenido |
|---|---|
| `login-test-cases.csv` | Matriz importable de 25 casos con precondiciones, pasos, evidencia de pasar/fallar, entorno de ejecución y prioridad |
| `login-test-cases.json` | Versión machine-readable de la misma matriz de 25 casos |
| `test-data.json` | Usuarios del playground, entradas de borde y payloads SQLi/XSS |
| `tests/remember-me-evidence.spec.ts` | Spec principal de Playwright para login válido, almacenamiento remember-me, logout y paridad visible de errores |
| `tests/login-session-evidence.spec.ts` | Evidencia Playwright para Enter, normalización, recuperación tras caducidad y revocación |
| `backend/test_login_contract.py` | Contratos pytest + httpx para paridad de enumeration, throttling, rotación de sesión y redirects externos |
| `backend/mock_auth_server.py` | Fixture local seguro/vulnerable para ejercitar el contrato backend sin una aplicación real |
| `evidence/playwright-output.txt` | Salida capturada de la verificación 7/7 con Playwright |
| `evidence/backend-evidence-output.txt` | Salida capturada de la ejecución 4/4 del contrato backend |
| `evidence/backend-evidence.json` | Resumen estable de oráculos pasar/fallar del contrato backend |
| `backend/capture_timing_evidence.py` | Captura única de mediciones para los gráficos: muestras por intento de enumeration y secuencias de estado de throttling en ambos modos del fixture |
| `backend/generate_timing_charts.py` | Reconstruye los SVG de evidencia byte a byte idénticos desde las mediciones versionadas — regenerar, nunca re-medir, al verificar |
| `evidence/backend-timing-data.json` | Mediciones crudas versionadas detrás de los gráficos de timing |
| `evidence/enumeration-timing.svg` | Gráfico de dispersión del timing de autenticación por intento en modo seguro frente a vulnerable |
| `evidence/throttling-ramp.svg` | Secuencia de estados para 15 contraseñas incorrectas consecutivas más una sonda con la correcta en ambos modos |

## Uso

### Evidencia con Playwright

```bash
npm install
npx playwright install chromium
npm test
```

La suite se ejecuta contra el playground en vivo de QAPractices. La verificación del 2026-12-17 pasó 7/7 tests con Playwright 1.61.1. Los casos que dependen de backend están marcados como `backend-required`; el playground estático no prueba bloqueo, CSRF, inyección SQL, flags de cookies ni validación de redirects en tu aplicación.

### Harness de contrato backend

```bash
cd backend
python -m pip install -r requirements.txt
python -m pytest -q
```

La ejecución por defecto levanta el mock seguro embebido y pasa 4/4 checks con pytest 8.3 + httpx 0.28. Para adaptar el contrato a un login real de staging, define `LOGIN_BASE_URL` y, cuando haga falta, `LOGIN_PATH`, `PROTECTED_PATH`, `LOGIN_USERNAME_FIELD`, `LOGIN_PASSWORD_FIELD`, `LOGIN_RETURN_TO_FIELD`, `LOGIN_SESSION_COOKIE`, `LOGIN_VALID_USERNAME` y `LOGIN_VALID_PASSWORD`. El harness asume un payload JSON; ajusta `post_login` si la aplicación usa form encoding.

El control negativo es deliberado: ejecuta los mismos tests con `AUTH_MOCK_MODE=vulnerable` y los cuatro fallan donde deben — la enumeration cambia, el throttling nunca entra, el identificador de sesión se reutiliza y el `returnTo` externo se respeta. Así la verificación tiene algo real que sabotear, no una suite que solo puede salir en verde.

Los gráficos de timing son evidencia, no instrumentación en vivo: `capture_timing_evidence.py` se ejecutó una vez contra el mock embebido y su salida está versionada en `evidence/backend-timing-data.json`. `generate_timing_charts.py` convierte ese JSON en `enumeration-timing.svg` y `throttling-ramp.svg` de forma determinista — la misma entrada produce siempre los mismos bytes, así que quien verifica puede reconstruir los gráficos y comparar hashes en lugar de confiar en imágenes. Los mismos SVG se publican byte a byte idénticos en la página del recurso.

Recurso del sitio: [qapractices.com/es/test-cases/login-test-cases](https://qapractices.com/es/test-cases/login-test-cases)

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, la salida incluye una comparación de la captura nueva contra la evidencia canónica (campos clave para datos de medición, igualdad byte a byte para artefactos deterministas). Reescribir la evidencia canónica es una operación de mantenimiento: pasa `--write-canonical` a pytest (los scripts aceptan el mismo flag directamente).
