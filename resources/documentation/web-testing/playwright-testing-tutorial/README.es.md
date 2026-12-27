# Tutorial de Playwright — Companion ejecutable

Companion ejecutable del [Tutorial Playwright: aprende rompiendo escenarios reales](https://qapractices.com/es/documentation/playwright-testing-tutorial/) en QAPractices. Cada spec es copia literal del código del tutorial: copia un bloque de la página y se ejecuta.

## Contenido

| Archivo | Sección del tutorial |
|---|---|
| `playwright.config.ts` | Instalación — tres proyectos de navegador, `baseURL` apuntando al playground en vivo, trace en el primer reintento |
| `tests/sign-in-flow.spec.ts` | Tu primer test — rechazo de contraseña incorrecta y el viaje MFA completo contra el escenario de login con semilla |
| `tests/locators.spec.ts` | Locators — el id mutante, el id cacheado muerto, el texto camaleón, la cebra barajada y la violación de strict mode |
| `tests/auto-waiting.spec.ts` | Auto-waiting — el click que aguanta la animación de entrada él solo, más la prueba negativa del click forzado |
| `tests/network.spec.ts` | Red — `waitForResponse` con el baile de primera carga del service worker, mocks con `page.route` y el arreglo `serviceWorkers: 'block'` |
| `.github/workflows/playwright.yml` | CI — instalación de navegadores, sharding y artefacto del informe |

## Uso

```bash
npm install
npx playwright install
npx playwright test
```

Los specs se ejecutan contra los escenarios de práctica en vivo en `https://qapractices.com/playground` — sin servidor local, sin siembra de datos, sin cuenta. Cada URL de escenario lleva `?seed=42`, así que el OTP, los ids mutados y el orden de la lista son idénticos en cada ejecución, en local y en CI.

Verificado en verde: 12/12 por navegador — Chromium, Firefox y WebKit — contra producción.
