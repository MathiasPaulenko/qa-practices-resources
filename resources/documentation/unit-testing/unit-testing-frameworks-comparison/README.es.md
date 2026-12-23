# Unit Testing Frameworks Comparison — Companion (ES)

Recurso companion para [Comparativa de Frameworks de Unit Testing](https://qapractices.com/es/documentation/unit-testing-frameworks-comparison).

## Contenido

- `src/math.js` — Módulo bajo test (ESM nativo)
- `src/api.js` — Dependencia async mockeada por los ejemplos de Jest y Vitest
- `src/math.test.js` — Test en Jest 30.5.x con ESM nativo y `jest.unstable_mockModule`
- `src/math.test.ts` — Test en Vitest 5.x con `vi.mock` para mockear módulos
- `src/math.test.mocha.js` — Test en Mocha 12.x + Chai 6.x + Sinon 22.x
- `package.json` — Dependencias de desarrollo pineadas y scripts de verificación

## Requisitos

- Node.js 22.12+ (requerido por Vitest 5.x)
- npm

Verificado con Jest 30.5.2, Vitest 5.1.2, Mocha 12.0.3, Chai 6.3.0 y Sinon 22.1.0.

## Uso

```bash
npm install
npm run verify
```

Ejecuta un framework cada vez:

```bash
npm run test:jest
npm run test:vitest
npm run test:mocha
```

El archivo de Jest usa `unstable_mockModule` porque el companion corre como ESM nativo; esa es la forma ejecutable del ejemplo conceptual `jest.mock` de la guía. Consulta la guía comparativa para los trade-offs entre frameworks.
