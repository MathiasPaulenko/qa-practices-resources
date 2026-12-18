# Casos de prueba de login — Companion

Archivos companion de [Casos de prueba de login que sí puedes verificar](https://qapractices.com/es/test-cases/login-test-cases).

## Archivos

| Archivo | Contenido |
|---|---|
| `login-test-cases.csv` | Matriz de 25 casos con evidencia de pasar/fallar, entorno de ejecución y prioridad |
| `test-data.json` | Usuarios del playground, entradas de borde y payloads SQLi/XSS |
| `tests/remember-me-evidence.spec.ts` | Spec principal de Playwright para login válido, almacenamiento remember-me, logout y paridad visible de errores |
| `tests/login-session-evidence.spec.ts` | Evidencia Playwright para Enter, normalización, recuperación tras caducidad y revocación |
| `evidence/playwright-output.txt` | Salida capturada de la verificación 7/7 |

## Uso

```bash
npm install
npx playwright install chromium
npm test
```

La suite se ejecuta contra el playground en vivo de QAPractices. La verificación del 2026-12-17 pasó 7/7 tests con Playwright 1.61.1. Los casos que dependen de backend están marcados como `backend-required`; el playground estático no prueba bloqueo, CSRF, inyección SQL, flags de cookies ni validación de redirects en tu aplicación.

Recurso del sitio: [qapractices.com/es/test-cases/login-test-cases](https://qapractices.com/es/test-cases/login-test-cases)
