# Jest vs Vitest vs Mocha: companion de evidencia

Recurso companion para [Jest vs Vitest vs Mocha: evidencia reproducible](https://qapractices.com/es/documentation/unit-testing-frameworks-comparison).

Este harness sirve para decidir en un proyecto greenfield; no es una demo de características. Ejecuta el mismo comportamiento observable bajo Jest 30.5.2, Vitest 5.1.2 y Mocha 12.0.3, y guarda coste de setup, probes de comportamiento, controles negativos y tiempos de proceso como JSON versionado.

## Qué demuestra

- El mismo comportamiento smoke pasa en los tres runners, incluido mocking asíncrono de módulos.
- El mocking de módulos ESM en TypeScript funciona en los tres stacks, pero el coste operativo cambia: Jest usa `jest.unstable_mockModule`, Vitest usa `vi.mock`, y Mocha necesita cablear `tsx` con el loader de `testdouble`.
- Los runners realmente discriminan: `negative-control/` contiene un test rojo intencionado por runner, y `npm run verify:negative` solo pasa cuando los tres reportan ese fallo.
- Los números de `results/greenfield-benchmark.json` vienen de una suite generada de 500 tests medida en la máquina registrada. Son evidencia de este harness, no una ley universal de rendimiento.

## Contenido

- `src/math.js` y `src/api.js`: módulo smoke ESM nativo y dependencia asíncrona.
- `src/math.test.js`: test smoke de Jest con `jest.unstable_mockModule`.
- `src/math.test.ts`: test smoke de Vitest con `vi.mock`.
- `src/math.test.mocha.js`: test smoke de Mocha con Chai y `testdouble.replaceEsm`.
- `typescript/`: probes de transpilación TypeScript y de mocking ESM TypeScript en los tres runners.
- `setup-profiles/`: perfiles mínimos de package/config usados para calcular el coste de setup.
- `negative-control/`: tests que fallan a propósito para demostrar que cada runner puede ponerse rojo.
- `scripts/`: harnesses de inventario, probes de comportamiento, controles negativos y benchmark.
- `results/`: artefactos de referencia versionados que consume el artículo.

## Requisitos

- Node.js `^22.12.0`, `^24.0.0` o `>=26.0.0` (el rango de engines de Vitest 5.1.2)
- npm

Jest 30.5.2 acepta líneas de Node más antiguas y Mocha 12.0.3 acepta Node 20.19, pero el harness combinado sigue la puerta más estricta de Vitest. Por eso Node 20.x es una restricción real para un setup greenfield con Vitest 5, no una nota teórica de compatibilidad.

## Uso

```bash
npm install
npm run verify
```

`npm-shrinkwrap.json` está versionado para que `npm install` reproduzca también el árbol transitivo de dependencias, no solo las versiones directas de `package.json`.

`npm run verify` ejecuta los tests smoke, reejecuta los probes de comportamiento, comprueba los controles negativos, typecheckea los probes TypeScript y valida que el inventario y benchmark versionados existen y están sincronizados.

Ejecuta una pieza cada vez:

```bash
npm run test:jest
npm run test:vitest
npm run test:mocha
npm run test:typescript:jest
npm run test:typescript:vitest
npm run test:typescript:mocha
npm run verify:negative
```

Los probes de cobertura están incluidos porque la cobertura forma parte del coste de setup:

```bash
npm run coverage:jest
npm run coverage:vitest
npm run coverage:mocha
```

## Artefactos de evidencia

- `results/setup-inventory.json`: conteos mecánicos desde `setup-profiles/`: dependencias dev directas, archivos de setup, líneas no vacías, scripts y empaquetado por capacidad.
- `results/behavior-probes.json`: resultados de referencia para mocking ESM TypeScript, warnings de loaders y `tsc --noEmit`.
- `results/greenfield-benchmark.json`: entorno, metodología, muestras y medianas de una suite generada de 50 archivos × 10 tests por runner.

La comprobación del inventario es determinista. Regenéralo solo después de revisar un cambio deliberado de setup:

```bash
npm run record:inventory
npm run verify:artifacts
```

## Reproducción del benchmark

```bash
npm run measure
```

El script genera 50 archivos de test por runner, mide invocaciones de proceso con un solo test, calienta cada suite completa una vez, alterna cinco rondas medidas de suite completa y después mide un archivo objetivo de 10 tests. Imprime números frescos sin sobrescribir el artefacto de referencia.

Para refrescar intencionadamente la referencia tras un cambio de entorno o versión:

```bash
npm run record:benchmark
```

El benchmark mide tiempo wall-clock por invocación de proceso. No mide latencia HMR de watch mode, memoria, transforms grandes, entornos DOM ni setup de una aplicación real. Esa limitación es parte del resultado.

## Caso discriminable para verificación

El sabotaje más simple está en `negative-control/jest.test.js`, `negative-control/vitest.test.ts` o `negative-control/mocha.test.js`: cada uno afirma que `2 + 2` es `5`. Si un runner o el script de verificación deja de reportar esos fallos, el harness ya no discrimina.

Un sabotaje de comportamiento está en `typescript/mocha/module-mock.test.ts`: al cambiar `td.replaceEsm('../fixtures/mocked-client.ts')` de vuelta al especificador `.js`, el probe falla con `ERR_MODULE_NOT_FOUND` en esta combinación de tsx/testdouble. Ese fallo es evidencia intencionada de lo estrecho que es el camino de Mocha con TypeScript ESM.
