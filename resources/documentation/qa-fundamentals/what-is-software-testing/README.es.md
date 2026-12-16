# ¿Qué es el software testing? — Primera prueba ejecutable

Companion ejecutable de [¿Qué es el software testing? Ejecuta tu primera prueba](https://qapractices.com/es/documentation/what-is-software-testing/) en QAPractices.

## Contenido

| Archivo | Propósito |
|---|---|
| `package.json` | Fija `@playwright/test` 1.61.1 y el script de pruebas |
| `playwright.config.ts` | Configuración solo Chromium contra el playground publicado |
| `tests/first-test.spec.ts` | Automatiza email malformado, contraseña débil, registro duplicado y la verificación de login pendiente a activo de la guía |

## Uso

```bash
npm install
npx playwright install chromium
npm test
```

El spec se ejecuta contra `https://qapractices.com/playground/auth/registration?seed=42`; no necesita servidor local. La seed hace deterministas el catálogo de usernames existentes y el primer token de confirmación.
