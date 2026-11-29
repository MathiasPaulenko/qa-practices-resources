# Casos de prueba de asociación de etiquetas

Ejemplos ejecutables de Playwright para el recurso de QAPractices [Casos de prueba de asociación de etiquetas](https://qapractices.com/es/test-cases/form-label-association-test-cases/).

Las pruebas usan `page.setContent()` en lugar de una demo alojada. Cubren etiquetas explícitas, etiquetas envolventes, `aria-label`, `aria-labelledby`, IDs duplicados, referencias rotas, inputs solo con placeholder y discrepancias entre texto visible y nombre accesible.

## Requisitos

- Node.js 20 o superior
- npm
- Binario Chromium de Playwright

## Ejecutar

```bash
npm install
npx playwright install chromium
npm test
```

Resultado esperado: 8 pruebas aprobadas.

Si Chromium ya está instalado en una ubicación no estándar, define `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH` antes de ejecutar las pruebas.
