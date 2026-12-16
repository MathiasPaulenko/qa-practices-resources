# Jest vs Vitest — Companion

Recurso complementario de [Jest vs Vitest: riesgos de migración reproducibles](https://qapractices.com/es/documentation/jest-vs-vitest).

Esto es un laboratorio pequeño de migración, no una suite de benchmark. Prueba tres cosas:

1. Los mismos archivos de test pueden correr bajo Jest 30.5.2 y Vitest 5.1.2.
2. Los dos runners necesitan config distinta para el mismo alias `@/` y código ESM.
3. Las roturas de migración de Jest a Vitest son observables en probes ejecutables, incluidos casos que fallan en un runner y dan falsos verdes en el otro.

## Contenido

- `side-by-side/package.json` — versiones fijadas de los runners y npm scripts
- `side-by-side/jest.config.js` — config de Jest 30.5.2 con un alias `moduleNameMapper`
- `side-by-side/babel.config.cjs` — `@babel/preset-env` para que Jest pueda parsear los mismos archivos ESM que Vitest corre de forma nativa
- `side-by-side/vite.config.ts` — config de Vitest 5.1.2 que comparte el mismo alias `@/` mediante `resolve.alias`
- `side-by-side/src/validators.js` — validadores de email y contraseña
- `side-by-side/src/cart.js` — totales de carrito y lógica de descuentos
- `side-by-side/__tests__/validators.test.js` — idéntico bajo ambos runners
- `side-by-side/__tests__/cart.test.js` — ejercita el alias `@/` para demostrar la paridad de configuración
- `side-by-side/migration-probes/` — probes ejecutables de roturas y cambios de comportamiento en migración
- `side-by-side/scripts/verify-side-by-side.mjs` — corre la suite de paridad y los probes, valida resultados deterministas e imprime tiempos frescos
- `side-by-side/results/side-by-side-results.json` — salida de referencia fija de la suite de paridad; la verificación no la reescribe
- `side-by-side/results/migration-probes.json` — resultado esperado versionado de cada corrida de probe, con comandos, exit codes, eventos y extractos de diagnóstico

## Requisitos

- Node 22.12+ (requisito de Vitest 5; la corrida registrada usó Node v26.13.1)
- npm

## Uso

```bash
cd side-by-side
npm install

npm run test:jest      # Jest 30.5.2
npm run test:vitest    # Vitest 5.1.2
npm run test:watch     # Watch mode de Vitest sobre HMR

npm run coverage:jest    # Instrumentación Istanbul, HTML en coverage/jest/lcov-report
npm run coverage:vitest  # Instrumentación v8, HTML en coverage/vitest — los contadores no son comparables directamente

npm run verify         # valida resultados contra results/*.json
```

Registrado el 2026-12-16 sobre Windows x64 con Node v26.13.1: ambos runners pasaron 8/8 tests en 2/2 archivos. El tiempo wall-clock mediano de proceso en cinco rondas alternadas fue 614 ms para Jest y 337 ms para Vitest. Trata esos tiempos como evidencia de que la comparación corre, no como benchmark universal de rendimiento — la suite es diminuta, el arranque de proceso domina y los tiempos exactos varían entre corridas. El JSON conserva estable esa corrida de referencia; `npm run verify` imprime tiempos frescos en vez de sobrescribirlo.

## Probes de migración

Los probes están excluidos de la suite de paridad normal porque su propósito es exponer diferencias. `npm run verify` ejecuta cada corrida listada en `results/migration-probes.json` y falla si cambian el exit code, el resultado, el efecto observable de callback/eventos, el comando o el mensaje de diagnóstico esperado.

| Probe | Resultado observable |
|---|---|
| `mock-reset-semantics` | Jest pasa porque `mockReset` descarta la implementación. Vitest falla porque restaura la implementación original: `AssertionError: expected 'original' to be undefined`. |
| `globals-default` | Jest pasa sin imports. Vitest falla con `ReferenceError: describe is not defined` cuando `globals` es false y pasa cuando `globals` es true. |
| `done-callback-timing` | Ambos runners pueden terminar en verde, pero el archivo marcador solo existe después de Jest. Vitest puede terminar antes de que corra el callback del timer. |
| `clear-mocks-history` | Jest conserva el historial del mock entre tests y pasa. Vitest 5.1.2 lo limpia por defecto y falla la aserción de conteo; el control `clearMocks: false` vuelve a pasar. |
| `clear-mocks-false-green` | Jest falla correctamente la aserción negativa porque setup llamó al mock. Vitest limpia ese historial por defecto y la misma aserción negativa da un falso verde; el control `clearMocks: false` vuelve a rojo. |
| `mock-state-persistence` | Jest recrea el objeto de estado `mock.mock` en `mockClear`, así que la aserción de identidad falla. Vitest conserva la misma referencia y pasa. |
| `module-factory-shape` | Jest acepta una factory que devuelve directamente el valor default. Vitest rechaza esa forma con: `[vitest] vi.mock("./fixtures/greeting.js", factory?: () => unknown) is not returning an object. Did you mean to return an object with a "default" key?` La factory corregida como objeto de exports pasa. |
| `hoisting-and-factory-variables` | El patrón inseguro de variable en factory falla en ambos runners porque ambos hoistean factories. Vitest añade diagnósticos específicos de migración. Un mock registrado dentro de un bloque deja a Jest corriendo contra la implementación real en este probe ESM, mientras Vitest 5 lo rechaza durante transform y ordena mover `vi.mock` al top level. Los controles seguros pasan: closure perezosa en Jest, `vi.hoisted` en Vitest. |
| `hook-order-and-teardown` | Ambos runners pasan, pero sus logs de eventos difieren. Jest ejecuta `afterEach` en orden de declaración e ignora el teardown retornado por `beforeEach`; Vitest invierte los after-hooks en orden de stack y ejecuta el teardown retornado. |

Algunos probes de module mocking usan nombres de archivo específicos por runner. Es intencional: `jest.mock` y `vi.mock` se analizan estáticamente y se hoistean, así que un solo archivo neutro no puede expresar ambas registraciones sin convertir el probe en ruido indirecto.

Mira la guía para la matriz completa de migración, la tabla de decisión y la historia de migración de producción.
