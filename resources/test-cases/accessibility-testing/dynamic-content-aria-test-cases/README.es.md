# Casos de Prueba de Contenido Dinámico ARIA — Companion de Regiones Activas

Companion para [Casos de Prueba de Contenido Dinámico ARIA](https://qapractices.com/es/test-cases/dynamic-content-aria-test-cases/).

- `live-region-demo.html` — fixture pequeño con un estado de guardado polite, un resumen de carrito atómico y una actualización de progreso agrupada.
- `announcement-observer.js` — helper con MutationObserver que registra escrituras en una región activa.
- `dynamic-content-aria.spec.ts` — comprobaciones de Playwright 1.48.0 + `@axe-core/playwright` 4.10.0 cargadas mediante `file://`, sin servidor local.
- `playwright.config.ts` — override opcional de executable-path para equipos que ya tienen una build compatible de Chromium.

## Ejecutar

```bash
npm install
npx playwright install chromium   # primera vez
npm test
```

Estas pruebas verifican timing del DOM, atributos y comportamiento de mutaciones. **No** demuestran lo que anuncia NVDA, JAWS o VoiceOver. Cuando pasen, ejecuta la matriz manual con lectores de pantalla descrita en el recurso.

Para entender el punto de TC-001, mueve `<div id="save-status">` para que se cree solo después del clic en Save. La prueba de navegador fallará porque el locator ya no existe durante el render inicial — la misma clase de error de timing que suele producir silencio en un lector de pantalla real.
