# Companion de Validación de Carga de Archivos

Harness ejecutable para [Validación de Carga de Archivos: Casos y Límites](https://qapractices.com/es/test-cases/file-upload-validation-test-cases/).

El harness implementa el contrato de validación usado en el artículo: archivos JPEG, PNG y PDF de hasta 10 MiB, máximo cinco archivos por lote, comprobación de nombres seguros, coincidencia entre MIME y extensión, inspección de magic bytes y validación estructural básica. Es pequeño y no tiene dependencias para que los casos de borde sean fáciles de revisar.

## Requisitos

- Node.js 22 o superior. Los tests usan el runner integrado `node:test`; no hay dependencias npm.

## Ejecutar el harness

```bash
npm test
```

El comando crea los fixtures y ejecuta los tests de validación. Resultado esperado: todos los tests pasan.

## Validar un fixture manualmente

```bash
node validate-upload.js fixtures/photo.jpg --max-bytes 10485760
```

Un archivo válido imprime un JSON con `accepted: true`. Un archivo rechazado imprime la misma estructura con errores legibles por máquina en `errors` y termina con código de salida 1.

## Archivos

| Archivo | Propósito |
|---|---|
| `create-fixtures.js` | Genera fixtures válidos, vacíos, oversized, disfrazados y truncados. |
| `validate-upload.js` | Implementa el contrato de validación de referencia y una CLI pequeña. |
| `validate-upload.test.js` | Tests de Node.js para escenarios positivos, negativos y de borde. |
| `fixtures/` | Fixtures binarios generados; solo datos de prueba seguros. |

Los fixtures son sintéticos. No incluyen malware real. `evil.jpg` solo empieza con bytes MZ para demostrar que la inspección de contenido no confía en la extensión.
