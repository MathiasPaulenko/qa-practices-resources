# Casos de prueba de regresión — Companion

Archivos companion de [Casos de prueba de regresión que puedes ejecutar en vivo](https://qapractices.com/es/test-cases/regression-testing-test-cases).

## Archivos

| Archivo | Contenido |
|---|---|
| `regression-test-cases.csv` | Matriz importable de 11 casos con nivel, prioridad, precondiciones, datos, pasos, oráculo esperado y URL del playground |
| `regression-test-cases.json` | Versión machine-readable de la misma matriz |
| `regression-test-cases-source.json` | Fuente canónica usada para generar el CSV y el JSON de forma estable |
| `scripts/generate_matrix.py` | Regenera el CSV y el JSON desde la fuente canónica |
| `scripts/measure_tier_economics.mjs` | Mide los carriles smoke, selective, full y especializados contra el playground vivo |
| `tests/regression-ecommerce.spec.ts` | Nueve comprobaciones ejecutables de regresión para catálogo, carrito, checkout, cupones, envío, pedidos, cancelación y reorder |
| `tests/regression-visual-config.spec.ts` | Comprobaciones de baseline/variant visual, control sin mutaciones, ruido de masking y configuración de stock |
| `tests/helpers.ts` | Carritos, pedidos y helpers de hidratación deterministas compartidos |
| `evidence/playwright-output.txt` | Salida capturada de la ejecución de verificación |
| `evidence/visual-config-evidence.json` | Evidencia estable de oráculos, hashes y comparaciones de bytes producida por los tests visuales y de configuración |
| `evidence/tier-economics.json` | Coste medido canónico, por wall-clock y por test, de los carriles de regresión |

## Uso

```bash
npm install
npx playwright install chromium
npm test
```

La suite se ejecuta contra el playground vivo de QAPractices. La ejecución de verificación guardada en `evidence/playwright-output.txt` pasó 11/11 tests con Playwright 1.61.1. Usa producción como sistema bajo prueba a propósito: cada caso de la matriz enlaza al mismo escenario determinista que el lector puede abrir manualmente.

Después de editar `regression-test-cases-source.json`, regenera la matriz así:

```bash
python scripts/generate_matrix.py
```

Mide la economía de los carriles sin tocar la evidencia canónica:

```bash
npm install
npx playwright install chromium
npx playwright test --grep "TC-REG-00[123]"
npx playwright test --grep "TC-REG-00[456]"
npx playwright test --grep "TC-REG-00[1-9]"
npx playwright test --grep "TC-REG-01[01]"
npx playwright test
node scripts/measure_tier_economics.mjs
```

El artefacto separa cinco carriles: PR smoke (`TC-REG-00[123]`), merge selective (`TC-REG-00[456]`), core full (`TC-REG-00[1-9]`), visual/entorno (`TC-REG-01[01]`) y la suite completa de referencia de 11 tests. En la corrida canónica todos los carriles pasaron. El detalle importante de implementación es el paralelismo por archivo: las nueve comprobaciones e-commerce viven en un mismo spec y corren en serie con `fullyParallel` desactivado, mientras las dos comprobaciones visuales y de configuración viven en otro archivo y pueden ocupar el segundo worker cuando corre la suite completa.

## Controles discriminantes

Este harness no está diseñado para pasar siempre en verde. TC-REG-010 incluye la seed `475`, el control visual del playground sin mutaciones: una ejecución correcta ve el oráculo vacío y cero mutaciones. Los puntos de sabotaje más estrictos son los oráculos exactos de dinero — cambiar el precio de producto de la seed 42, el coste de envío, la tasa de impuesto o el id de pedido hace fallar el test correspondiente en el contrato exacto — y los conjuntos del oráculo visual, donde quitar `hero-shift` del contrato baseline rompe TC-REG-010 en lugar de dejar pasar el diff como ruido sin explicar.

El JSON de evidencia contiene datos, no una captura de código. Registra los conjuntos de mutaciones baseline y variant, el control sin mutaciones, los hashes de las capturas usadas en las comparaciones de bytes, las cuatro regiones inestables y las mediciones de stock limited/unlimited.

Recurso del sitio: [qapractices.com/es/test-cases/regression-testing-test-cases](https://qapractices.com/es/test-cases/regression-testing-test-cases)

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica. Reescribir la evidencia canónica es una operación de mantenimiento: define `EVIDENCE_WRITE_CANONICAL=1` para los specs de Playwright, o pasa `--write-canonical` a los scripts independientes.

Cuando la comparación imprime `differs` en los campos crudos de screenshot de `visual-config-evidence.json` (`baselineSha256`, `variantSha256`, conteos de bytes), es lo esperado y no un fallo: los píxeles rasterizados dependen del renderizado de fuentes y la GPU de cada máquina, así que los hashes solo se reproducen byte a byte en la misma máquina. Lo que debe coincidir entre máquinas son los oráculos semánticos — los conjuntos de mutaciones, los conteos y el control de cero mutaciones —, que es para lo que está la comparación.
