# Plantilla de Configuración Playwright — Companion

Archivos independientes para la [Plantilla de Configuración Playwright](https://qapractices.com/es/templates/playwright-config-template/) de QAPractices.

## Contenido

- `playwright.config.ts` — `defineConfig` comentado (Playwright 1.49+) organizado por decisión: paralelismo, retries/timeouts, reporters, bloque `use` compartido, projects, `webServer`.
- `.github/workflows/playwright.yml` — workflow de GitHub Actions con sharding ×4, instalación de navegadores con `--with-deps` y subida de artefactos para el reporte HTML.
- `.env.example` — las variables de entorno que la config lee (`CI`, `BASE_URL`).

## Cómo usarla

1. Copia los tres archivos; ajusta `testDir`, `baseURL` y el comando de `webServer`.
2. Empieza con Chromium + un project extra — crece la matriz con intención.
3. Mantén `retries: process.env.CI ? 2 : 0` — reintentar en local oculta bugs reales.
