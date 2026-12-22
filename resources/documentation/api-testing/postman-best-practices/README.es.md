# Mejores prácticas de Postman — pack de evidencia de gobierno

Recursos complementarios de la [guía de mejores prácticas de Postman para equipos QA](https://qapractices.com/es/documentation/postman-best-practices/) en QAPractices.com.

Este pack no es un tutorial para enviar el primer request. Es un laboratorio pequeño de gobierno para una suite de Postman v12. Demuestra cuatro afirmaciones que los artículos de buenas prácticas suelen dar por sentadas:

- gana el scope de variable más estrecho, y `local` supera a `data`;
- una carpeta que solo pasa dentro de la corrida completa tiene una dependencia oculta;
- Newman 6.2.3 todavía ejecuta JSON v2.1, pero no puede cargar el directorio v3 generado para los flujos Native Git de Postman v12;
- la higiene de exports se puede auditar con checks pass/fail, no solo recomendar.

## Contenido

| Ruta | Descripción |
| --- | --- |
| `server.mjs` | API de práctica sin dependencias externas en `http://127.0.0.1:4010`. Implementa `/health`, `/reset`, `/auth/login`, `/echo` y `/items/:id`. |
| `collections/scope-precedence.postman_collection.json` | La misma clave `scopeProbe` resuelta desde scopes global, collection, environment, data y local. |
| `environments/staging.sanitized.json` | Entorno sanitizado con la URL base de práctica, credenciales de ejemplo y token runtime vacío. |
| `globals.sanitized.json` | Archivo de globals sanitizado usado por la sonda de precedencia. |
| `data/scope-probe.csv` | Archivo de datos de una fila que aporta `scopeProbe=data-value`. |
| `collections/hidden-dependency-broken.postman_collection.json` | Fixture negativa: la carpeta de items depende de un login ubicado en otra carpeta. |
| `collections/hidden-dependency-fixed.postman_collection.json` | Fixture corregida: la carpeta dependiente se autentica a sí misma y pasa sola. |
| `collections/legacy-v21.postman_collection.json` | Colección smoke mínima en v2.1 para comparar runners y migrar. |
| `collections/native-v3/` | Colección v3 YAML generada con `postman collection migrate`; no se edita a mano. |
| `fixtures/noncompliant-export.postman_collection.json` | Export intencionalmente malo usado para demostrar que la auditoría puede fallar. |
| `scripts/audit-collection.mjs` | Scorecard estático: URLs hardcodeadas, tests ausentes, strings con forma de secreto, ownership de carpetas y cobertura de `{{baseUrl}}`. |
| `scripts/check-exported-secrets.mjs` | Escáner de secretos de alta confianza para collections, environments y globals exportados. |
| `scripts/verify-pack.js` | Harness de verificación. Arranca la API, ejecuta la matriz de runners, comprueba fallos esperados y valida las salidas de auditoría. |
| `reports/` | Salidas capturadas, scorecards machine-readable, resumen de corridas y un resumen de evidencia determinista. La evidencia está en códigos de salida y conteos de assertions. |
| `.github/workflows/governance-audit.yml` | Workflow mínimo de GitHub Actions con los runners pineados. |

## Requisitos

- Node.js 20 o superior. El pack se verificó localmente con Node.js `v26.13.1` y npm `11.20.0`.
- Newman `6.2.3` y Postman CLI `1.102.0`, pineados en `npm-shrinkwrap.json`.
- Postman v12 si quieres inspeccionar la migración v3 en la GUI.

## Inicio rápido

```bash
npm ci
npm run verify
```

Una corrida verde termina con una salida parecida a esta:

```text
ok scope-no-data: exit=0, requests=2, assertions=4, failed=0
ok scope-with-data: exit=0, requests=2, assertions=4, failed=0
ok hidden-full: exit=0, requests=2, assertions=3, failed=0
ok hidden-folder: exit=1, requests=1, assertions=2, failed=2
ok hidden-fixed-folder: exit=0, requests=2, assertions=3, failed=0
ok newman-v21: exit=0, requests=1, assertions=2, failed=0
ok postman-cli-v21: exit=0, requests=1, assertions=2, failed=0
ok newman-v3: exit=1
ok postman-cli-v3: exit=0
ok audit-fixed-scorecard: exit=0
ok audit-noncompliant-scorecard: exit=1
ok secret-scan-clean: exit=0
ok secret-scan-noncompliant: exit=1
ok migration-v21-to-v3: exit=0
```

Los reportes versionados están normalizados para que dos corridas idénticas produzcan archivos byte-idénticos: los tiempos volátiles se redactan como `N ms`, las rutas de máquina se vuelven `<pack>` y las tablas de resumen de los runners se eliminan porque su ancho depende de milisegundos — los conteos que mostraban quedan versionados de forma determinista en `run-summary.json` y `evidence-summary.md`. Las líneas de escenarios se imprimen a medida que cada escenario termina, así que una corrida larga nunca parece colgada.

Para refrescar los reportes versionados después de cambiar una fixture:

```bash
npm run build:v3
npm run evidence
```

## Qué demuestran las sondas

### Precedencia de variables

Ejecuta la sonda de scopes sin archivo de datos:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/scope-precedence.postman_collection.json \
  -e environments/staging.sanitized.json \
  -g globals.sanitized.json \
  --no-report-events \
  --disable-unicode
```

El primer request resuelve `scopeProbe` como `environment-value`; el segundo define un valor local en su pre-request script y resuelve `local-value`. La salida capturada está en `reports/scope-no-data-output.txt`.

Ejecuta la misma colección con `data/scope-probe.csv`:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/scope-precedence.postman_collection.json \
  -e environments/staging.sanitized.json \
  -g globals.sanitized.json \
  -d data/scope-probe.csv \
  --no-report-events \
  --disable-unicode
```

Ahora el primer request resuelve `data-value`, mientras el override local sigue resolviendo `local-value`. Es la versión ejecutable del orden oficial: global, collection, environment, data, local — de más amplio a más estrecho.

### Dependencia oculta entre carpetas

La colección rota pasa como suite completa porque `01 Setup - acquires shared auth` hace login primero. La carpeta dependiente falla sola:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/hidden-dependency-broken.postman_collection.json \
  -e environments/staging.sanitized.json \
  -i "02 Items - dependent reads" \
  --no-report-events \
  --disable-unicode
```

El fallo capturado está en `reports/hidden-folder-output.txt`: la lectura del item devuelve 401 porque ningún request anterior pobló `authToken`. La colección corregida mueve la autenticación dentro de la carpeta dependiente, y `reports/hidden-fixed-folder-output.txt` pasa con la misma selección de carpeta.

### Newman v2.1 frente a Postman CLI v3

`collections/legacy-v21.postman_collection.json` pasa con ambos runners. La diferencia aparece después de migrar:

```bash
node node_modules/postman-cli/bin/postman.js collection migrate collections/legacy-v21.postman_collection.json -o collections/native-v3
```

Newman 6.2.3 no puede cargar el directorio resultante. `reports/newman-v3-output.txt` termina en el error real: `EISDIR: illegal operation on a directory`. Postman CLI 1.102.0 ejecuta ese mismo directorio correctamente en `reports/postman-cli-v3-output.txt`.

El directorio v3 está versionado para reproducir el fallo y la corrida exitosa sin cuenta de Postman. Si cambias la fuente v2.1, regenéralo con `npm run build:v3`; el verificador compara una migración nueva contra el directorio versionado.

### Scorecard de auditoría y escaneo de secretos

Ejecuta el scorecard contra la colección corregida:

```bash
node scripts/audit-collection.mjs collections/hidden-dependency-fixed.postman_collection.json \
  --out reports/audit-scorecard.json
```

Pasa 5/5 checks. La fixture negativa intencional falla los cinco en `reports/audit-scorecard-noncompliant.json`: URL hardcodeada, tests ausentes, strings con forma de secreto, carpeta sin owner y 0% de cobertura de `{{baseUrl}}`.

`scripts/check-exported-secrets.mjs` es más estrecho. Busca formas de token de alta confianza en JSON exportados y devuelve exit code 1 cuando encuentra una. Las fixtures limpias pasan; `fixtures/noncompliant-export.postman_collection.json` falla con hallazgos `jwt-like-token` y `long-bearer-token`.

## Casos discriminantes

El harness está diseñado para fallar cuando el comportamiento documentado deja de ser cierto:

- `hidden-folder` debe fallar aislada con 401 mientras `hidden-full` pasa.
- `newman-v3` debe fallar al cargar el directorio v3 mientras `postman-cli-v3` pasa.
- `audit-noncompliant-scorecard` debe salir con código 1 y producir un scorecard `fail`.
- `secret-scan-noncompliant` debe salir con código 1 y reportar las formas de token intencionales.

Esos casos negativos son la razón por la que el pack no es teatro verde.

## Credenciales y secretos

Las credenciales de login son valores de práctica inofensivos para un servidor que solo escucha en localhost. No son secretos reales. El objetivo de la fixture es mantener los exports revisables: los tokens reales pertenecen a valores locales, secure variables o valores shared respaldados por vault, no a un JSON commiteado en Git.

## CI

El workflow de GitHub Actions instala las dependencias pineadas y ejecuta `npm run verify`. No necesita una cuenta de Postman porque las colecciones y el directorio v3 son archivos locales.
