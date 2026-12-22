# Guía de Pruebas de Autenticación — Scripts Complementarios

Scripts complementarios para la [Guía de Pruebas de Autenticación](https://qapractices.com/es/documentation/authentication-testing-guide/) en QAPractices.com.

## Scripts

| Script | Lenguaje | Qué hace |
| --- | --- | --- |
| `scripts/login-flow.spec.ts` | TypeScript | Spec de Playwright que cubre el camino feliz, el chequeo de enumeración de usuarios (mismo error para contraseña incorrecta y usuario inexistente) y la invalidación de sesión server-side en logout. |
| `scripts/session-timing-probe.py` | Python 3.10+ | Mide los tiempos medianos de respuesta del login para un usuario válido con contraseña incorrecta vs. un usuario inexistente. Marca diferencias de timing mayores a 50 ms. |
| `scripts/test-data.json` | JSON | Usuarios de prueba compartidos usados por la spec de Playwright. |

## Requisitos

- Python 3.10+ con `pip install requests==2.32.3`
- Node 20+, `@playwright/test` 1.55

## Uso

```bash
# 1. Ejecuta la spec de login de Playwright (solo staging, usuarios de prueba sembrados)
export BASE_URL=https://staging.example.com
npx playwright test scripts/login-flow.spec.ts

# 2. Sondea el endpoint de login buscando fugas de timing
python scripts/session-timing-probe.py https://staging.example.com/api/login
```

Ejecuta estos scripts únicamente contra entornos propios o autorizados.
