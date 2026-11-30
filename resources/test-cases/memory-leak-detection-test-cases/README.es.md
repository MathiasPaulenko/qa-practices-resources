# Casos de Prueba de Fugas de Memoria

> Companion imprimible y ejemplos ejecutables de [Casos de Prueba de Fugas de Memoria](https://qapractices.com/es/test-cases/memory-leak-detection-test-cases).

Este repositorio contiene una versión imprimible del conjunto de casos de prueba más scripts de ejemplo para adaptar a tu proyecto.

## Archivos

- `memory-leak-detection-test-cases.es.md` — Versión en Markdown, lista para pegar en una herramienta de gestión de pruebas.
- `memory-leak-detection-test-cases.json` — JSON estructurado con todos los casos, casos de borde y prioridades.
- `scripts/` — Scripts de ejemplo:
  - `node-heap-baseline.js` — Capturar una lectura base de `heapUsed`.
  - `node-heap-monitor.js` — Monitorear `process.memoryUsage()` en el tiempo.
  - `playwright-spa-memory.test.js` — Prueba de Playwright para nodos DOM desconectados.

## Cómo usar

1. Abrí `memory-leak-detection-test-cases.es.md` en tu herramienta de test management.
2. Ejecutá `node scripts/node-heap-baseline.js` para establecer una línea base en tu entorno.
3. Ejecutá `node scripts/node-heap-monitor.js` mientras aplicás carga.
4. Usá `playwright-spa-memory.test.js` como punto de partida para pruebas de SPA.

## Requisitos

- Node.js 20+ (para `--heapsnapshot-near-heap-limit` y `process.memoryUsage()`)
- Playwright 1.48+ (para pruebas de SPA)
- Chrome / Chromium (para capturas de heap de DevTools)

k6 v1.8.3 y Valgrind 3.28.0 son las versiones de referencia para los casos que las usan. No son necesarias para ejecutar los tres scripts de `scripts/`.
