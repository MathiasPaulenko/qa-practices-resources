# Jest vs Vitest vs Mocha: companion de evidencia

Recurso companion para [Jest vs Vitest vs Mocha: evidencia reproducible](https://qapractices.com/es/documentation/unit-testing-frameworks-comparison).

Este harness sirve para decidir en un proyecto greenfield; no es una demo de características. Ejecuta el mismo comportamiento observable bajo Jest 30.5.2, Vitest 5.1.2 y Mocha 12.0.3, y guarda coste de setup, probes de comportamiento, controles negativos y tiempos de proceso como JSON versionado.

## Qué demuestra

- El mismo comportamiento smoke pasa en los tres runners, incluido mocking asíncrono de módulos.
- El mocking de módulos ESM en TypeScript funciona en los tres stacks, pero el coste operativo cambia: Jest usa `jest.unstable_mockModule`, Vitest usa `vi.mock`, y Mocha necesita cablear `tsx` con el loader de `testdouble`.
- Los runners realmente discriminan: `negative-control/` contiene un test rojo intencionado por runner, y `npm run verify:negative` solo pasa cuando los tres reportan ese fallo.
- Los números de `results/greenfield-benchmark.json` vienen de una suite generada de 500 tests medida en la máquina registrada. Son evidencia de este harness, no una ley universal de rendimiento.
- Los rangos de engine de Node se imponen en instalación, no en ejecución: bajo un binario real de Node 20.20.2, Vitest 5.1.2 ejecuta sus probes fuera del rango declarado, mientras `npm install --engine-strict` falla duro con `EBADENGINE` exactamente en `vitest@5.1.2` y `testdouble@4.1.0`.
- La huella de instalación invierte la intuición del conteo de dependencias: Vitest instala menos paquetes pero más bytes, Jest más archivos, y el perfil Mocha montado es el más ligero en disco.
- El feedback de watch mode no es igual de veraz en los tres: Vitest reejecuta solo el archivo invalidado, Jest reejecuta todo, y los reruns ESM en serie de Mocha ejecutan cero tests y nunca reportan una aserción deliberadamente rota — mientras el watch opt-in con `--parallel` reejecuta en workers frescos y sí la reporta.

## Contenido

- `src/math.js` y `src/api.js`: módulo smoke ESM nativo y dependencia asíncrona.
- `src/math.test.js`: test smoke de Jest con `jest.unstable_mockModule`.
- `src/math.test.ts`: test smoke de Vitest con `vi.mock`.
- `src/math.test.mocha.js`: test smoke de Mocha con Chai y `testdouble.replaceEsm`.
- `typescript/`: probes de transpilación TypeScript y de mocking ESM TypeScript en los tres runners.
- `typecheck-blind/`: un módulo con un error de tipo `TS2322` deliberado más un test por runner — el contraejemplo que prueba que ejecutar tests no es typecheckear.
- `setup-profiles/`: perfiles mínimos de package/config usados para calcular el coste de setup.
- `negative-control/`: tests que fallan a propósito para demostrar que cada runner puede ponerse rojo.
- `scripts/`: harnesses de inventario, probes de comportamiento, controles negativos, benchmark, probes de Node 20, huella de instalación y feedback de watch.
- `results/`: artefactos de referencia versionados que consume el artículo.

## Requisitos

- Node.js `^22.12.0`, `^24.0.0` o `>=26.0.0` (el rango de engines de Vitest 5.1.2)
- npm

Jest 30.5.2 acepta líneas de Node más antiguas y Mocha 12.0.3 acepta Node 20.19, pero el harness combinado sigue la puerta más estricta de Vitest. Los probes de Node 20 miden dónde muerde realmente esa puerta: Vitest 5.1.2 ejecuta bien en Node 20 fuera de su rango declarado, pero las instalaciones estrictas fallan antes de que exista un solo test — la restricción es real para CI aunque la ejecución casual parezca funcionar.

## Uso

```bash
npm install
npm run verify
```

`npm-shrinkwrap.json` está versionado para que `npm install` reproduzca también el árbol transitivo de dependencias, no solo las versiones directas de `package.json`.

`npm run verify` ejecuta los tests smoke, reejecuta los probes de comportamiento, comprueba los controles negativos, typecheckea los probes TypeScript y valida que los seis artefactos versionados existen y están sincronizados.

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
- `results/behavior-probes.json`: resultados de referencia para mocking ESM TypeScript, warnings de loaders, `tsc --noEmit` y el contraejemplo de ceguera de tipos: un módulo con un error TS2322 deliberado que los tres runners ejecutan en verde mientras `tsc` lo rechaza.
- `results/greenfield-benchmark.json`: entorno, metodología, muestras y medianas de una suite generada de 50 archivos × 10 tests por runner.
- `results/node20-runtime-probes.json`: probes de runtime e instalación ejecutados bajo un binario pineado de Node 20.20.2, incluyendo resultados de `--engine-strict` y la comparación de cableados de testdouble.
- `results/install-footprint.json`: bytes instalados, conteos de archivos y de paquetes por perfil, y tiempos de instalación con caché caliente en tres rondas cada una.
- `results/watch-feedback.json`: latencias de guardado-a-rerun, alcances por ronda y resultados de integridad con aserción rota para el watcher de cada runner, incluida la variante opt-in `--parallel` de Mocha.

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

El benchmark mide tiempo wall-clock por invocación de proceso. No mide memoria, transforms grandes, entornos DOM ni setup de una aplicación real. Esa limitación es parte del resultado.

## Reproducción de los probes de Node 20

```bash
npm run probe:node20
```

El script instala Node 20.20.2 y npm 11.20.0 pineados en `.probe-cache/` (ignorado por git, no toca tu Node del sistema), y después ejecuta siete probes de runtime y seis de instalación bajo ese binario: smoke tests, mocking ESM TypeScript con el cableado deprecado `--loader` y con el moderno `module.register`, cobertura c8 e instalaciones `--engine-strict` de cada perfil de setup. `--print` muestra resultados frescos sin sobrescribir el artefacto de referencia; `npm run record:node20` lo refresca tras un cambio deliberado.

## Reproducción de la huella de instalación

```bash
npm run measure:footprint
```

Instala cada perfil de setup desde cero tres veces en directorios temporales y después recorre `node_modules` midiendo bytes, archivos y paquetes. `npm run record:footprint` refresca el artefacto de referencia.

## Reproducción del feedback de watch

```bash
npm run measure:watch
```

Genera una suite de 60 tests, arranca el watcher de cada runner, añade un comentario a un archivo de test y mide los milisegundos desde el guardado hasta el rerun completado en cinco rondas. Después invierte una aserción para que tenga que fallar y registra si el runner llega a reportarla — el probe de integridad que expone los reruns de cero tests de Mocha con ESM en serie. Mocha se mide dos veces: una exactamente como lo pinea el setup profile, y otra con el flag opt-in `--parallel`, cuyos workers en procesos frescos esquivan la caché de módulos ESM y sí reportan el fallo — a costa de reejecutar todos los archivos en cada rerun. El harness es no interactivo, así que Vitest corre con un flag `--watch` explícito y Jest con `--watchAll`; ambas desviaciones quedan registradas en el artefacto. `npm run record:watch` refresca la referencia.

## Caso discriminable para verificación

El sabotaje más simple está en `negative-control/jest.test.js`, `negative-control/vitest.test.ts` o `negative-control/mocha.test.js`: cada uno afirma que `2 + 2` es `5`. Si un runner o el script de verificación deja de reportar esos fallos, el harness ya no discrimina.

Un sabotaje de comportamiento está en `typescript/mocha/module-mock.test.ts`: al cambiar `td.replaceEsm('../fixtures/mocked-client.ts')` de vuelta al especificador `.js`, el probe falla con `ERR_MODULE_NOT_FOUND` en esta combinación de tsx/testdouble. Ese fallo es evidencia intencionada de lo estrecho que es el camino de Mocha con TypeScript ESM.
