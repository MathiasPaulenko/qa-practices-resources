# Pack de evidencia de migración de clientes API

Recursos companion de la [prueba de migración Postman vs Insomnia vs Bruno](https://qapractices.com/es/documentation/api-testing-tools-comparison/) en QAPractices.com.

Este pack compara formatos de colección ejecutándolos y midiéndolos, no repitiendo tablas de características de los proveedores. Parte de un contrato de checkout Postman v2.1 y comprueba cuatro afirmaciones:

- Postman CLI 1.102.0 puede ejecutar el directorio migrado Collection v3 YAML.
- Bruno CLI 4.4.0 puede ejecutar la colección OpenCollection YAML importada.
- Inso 13.5.0 puede ejecutar el archivo canónico Insomnia collection v5 YAML.
- Newman 6.2.3 no puede cargar el directorio Postman v3 y falla antes de la primera petición con `EISDIR`.

También mide la fidelidad de migración y el diff noise en Git para un cambio semántico controlado.

## Contenido

| Ruta | Descripción |
| --- | --- |
| `server.mjs` | API de práctica PayFuse sin dependencias en `http://127.0.0.1:4021`. Implementa health, reset, carts, checkout y refunds. |
| `legacy/postman-v2.1/checkout-contract.postman_collection.json` | Fixture fuente: un export Postman v2.1 encadenado de cuatro peticiones. |
| `postman/checkout-v3/` | Collection v3 YAML generado con `postman collection migrate` y commiteado para revisión. |
| `bruno/checkout/` | OpenCollection YAML importado con `bru import postman`, más el entorno local usado por este pack. |
| `insomnia/payfuse-checkout.collection.yaml` | Artefacto canónico Insomnia `collection.insomnia.rest/5.0` YAML para la misma cadena. |
| `environments/local.postman_environment.json` | Entorno localhost para las ejecuciones de Postman y Newman. |
| `scripts/build-postman-v3.mjs` | Reconstruye la salida commiteada de migración Postman v3 desde el export v2.1. |
| `scripts/measure-migration.mjs` | Reejecuta las conversiones de Postman y Bruno en un directorio temporal y las compara con los artefactos commiteados. |
| `scripts/measure-diff-noise.mjs` | Aplica la misma adición de cabecera dentro de repositorios Git temporales y registra `git diff --numstat`. |
| `scripts/setup-inso.mjs` | Descarga el asset correcto de Inso 13.5.0, verifica digests SHA-256 pineados e instala el binario local. |
| `scripts/verify-pack.js` | Arranca la API, resetea el estado antes de cada runner, ejecuta la matriz y valida resultados esperados. |
| `results/` | Salidas medidas commiteadas: resumen de ejecución, stdout normalizado, salida JUnit, mediciones de migración y filas de diff noise. |
| `.github/workflows/api-client-matrix.yml` | Workflow de GitHub Actions que reproduce migración, medición de diff y matriz de runners. |

## Requisitos

- Node.js 20 o superior. Este pack se verificó localmente con Node.js `v26.13.1` en Windows.
- Postman CLI `1.102.0`, Newman `6.2.3` y Bruno CLI `4.4.0`, pineados en `npm-shrinkwrap.json`.
- Inso `13.5.0`. El binario no está commiteado. `npm run setup:inso` descarga el asset oficial correcto, verifica los digests SHA-256 pineados del archivo y del binario extraído, y lo instala bajo `tools/inso-13.5.0/`.
- Git, usado por la medición de diff noise en repositorios temporales.

Los assets oficiales de Inso están publicados en la [release `core@13.5.0` de Kong Insomnia](https://github.com/Kong/insomnia/releases/tag/core%4013.5.0). El workflow de CI descarga `inso-linux-x64-13.5.0.tar.xz` y verifica su digest SHA-256 antes de ejecutarlo.

## Arranque rápido

```bash
npm ci
npm run setup:inso
npm run verify
```

El paso de setup soporta los assets x64 oficiales para Windows, Linux y macOS. Es idempotente: cuando el binario instalado ya coincide con el digest pineado no vuelve a descargar el asset.

Alternativa manual: descarga el asset de tu plataforma desde la página de la release, verifica tú mismo su digest SHA-256, extráelo bajo `tools/inso-13.5.0/` como `inso` en Linux/macOS o `inso.exe` en Windows, o define `INSO_BIN` apuntando al ejecutable:

```bash
INSO_BIN=/path/to/inso npm run verify
```

En Windows PowerShell, define la variable para la invocación así:

```powershell
$env:INSO_BIN = "C:\path\to\inso.exe"
npm run verify
```

Una ejecución verde termina con este resumen:

```text
verification summary: 3/3 current-format runners passed; Newman v3 negative control failed with the expected EISDIR signature
```

La ejecución exacta commiteada está en `results/run-summary.json`. Registra comandos, duraciones, hashes de salida, exit codes esperados, conteos de peticiones y assertions: los tres runners de formato actual ejecutan 4/4 peticiones y 12/12 assertions, mientras el control de Newman sale con código 1 antes de ejecutar peticiones. Las duraciones son metadata de auditoría de ejecuciones CLI frías y únicas, no resultados de benchmark.

## Qué demuestran las mediciones

### Matriz de runners

`npm run verify` arranca `server.mjs` y espera por `/health`. Antes de cada runner resetea la API, así la cadena no puede pasar porque un runner anterior haya dejado un carrito o una transacción.

Los comandos positivos son:

```bash
postman collection run postman/checkout-v3 \
  -e environments/local.postman_environment.json

bru run -r --env local --reporter-junit results/bruno-junit.raw.xml

inso run collection wrk_payfuse_checkout_contract_tests \
  -w insomnia/payfuse-checkout.collection.yaml \
  --env env_payfuse_base \
  --output results/inso-run.raw.json \
  --includeFullData redact \
  --acceptRisk
```

El control de Newman apunta deliberadamente al directorio v3:

```bash
newman run postman/checkout-v3 \
  -e environments/local.postman_environment.json
```

Newman sale con código 1 y `EISDIR` antes de ejecutar una petición. El control no existe para hacer quedar mal a Newman; demuestra que un job legacy rojo después de migrar puede ser un fallo de carga de formato y no una regresión de API.

### Fidelidad de migración

Ejecuta la medición de migración directamente:

```bash
npm run measure:migration
```

El script realiza dos conversiones nuevas en un directorio temporal:

```bash
postman collection migrate legacy/postman-v2.1/checkout-contract.postman_collection.json -o <temp>/postman-v3
bru import postman -s legacy/postman-v2.1/checkout-contract.postman_collection.json -o <temp>/bruno-import
```

Para Postman, los cinco archivos v3 generados deben coincidir con los archivos commiteados tras normalizar finales de línea. Para Bruno, las cuatro peticiones generadas deben coincidir. El `opencollection.yml` raíz solo puede diferir por la adaptación intencional de `baseUrl` local de `https://staging.payfuse.internal/api/v1` a `http://127.0.0.1:4021`.

El artefacto medido es `results/migration-measurements.json`. Guarda conteos de archivos, bytes, líneas y hashes cortos. Inso 13.5.0 queda documentado en el mismo artefacto como no provisto de un comando equivalente de import CLI de Postman a Insomnia; por eso el archivo Insomnia v5 YAML se trata como artefacto canónico commiteado y se verifica mediante ejecución.

### Diff noise en Git

Ejecuta la medición directamente:

```bash
npm run measure:diff
```

El script copia cada artefacto canónico a un repositorio Git temporal, lo commitea, agrega `X-Client-Version: 2026.1` a las cuatro peticiones y parsea `git diff --numstat`.

Filas medidas:

| Formato | Archivos cambiados | Líneas añadidas | Líneas borradas |
| --- | ---: | ---: | ---: |
| Postman Collection v3 YAML | 4 | 4 | 0 |
| Bruno OpenCollection YAML | 4 | 8 | 0 |
| Insomnia collection v5 YAML | 1 | 8 | 0 |
| Legacy Postman v2.1 JSON | 1 | 16 | 0 |

Las filas machine-readable están en `results/diff-noise.json` y `results/diff-noise.csv`. El script falla si esos conteos exactos se desvían. La medición es estrecha a propósito: compara el coste de una forma realista de edición, no todos los workflows posibles de merge.

## Casos discriminantes

Este pack no es evidencia solo verde. Está diseñado para fallar cuando cambia el comportamiento que documenta:

- `newman-v3-negative-control` debe salir con código 1 y contener la firma `EISDIR`.
- La salida nueva de Postman v3 debe coincidir con el directorio v3 commiteado.
- Las peticiones nuevas de Bruno deben coincidir con los archivos de petición commiteados.
- El archivo raíz de colección de Bruno solo puede diferir por la adaptación documentada de `baseUrl` local.
- Los conteos de diff noise deben seguir siendo exactamente 4, 8, 8 y 16 líneas añadidas para los cuatro formatos medidos.

Si uno de estos controles falla, no asumas que la API se rompió. Inspecciona si una versión de herramienta cambió el comportamiento de conversión, carga o serialización.

## CI

El workflow de `.github/workflows/api-client-matrix.yml` ejecuta la misma secuencia en Ubuntu:

1. Instala dependencias Node pineadas con `npm ci`.
2. Descarga Inso 13.5.0 y verifica su digest SHA-256.
3. Reconstruye el artefacto Postman v3.
4. Comprueba drift de migración.
5. Mide diff noise en Git.
6. Ejecuta la matriz completa de verificación.

El workflow asume que este pack es la raíz del repositorio. En un repositorio de producto, copia los artefactos y scripts a tu propio layout y define `working-directory` explícitamente.

## Credenciales y límites

El bearer token y el payment method de los fixtures son valores de práctica inofensivos para un servidor que solo escucha en localhost. No son credenciales reales. No uses ese patrón como excusa para commitear tokens de producción.

El pack no compara colaboración cloud de proveedores, precios, monitors, mock servers, publicación de documentación ni rendimiento a escala. Esos son criterios reales de selección, pero quedan fuera de la evidencia ejecutable controlada medida aquí.
