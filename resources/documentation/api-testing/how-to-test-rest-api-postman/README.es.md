# Cómo Probar APIs REST con Postman — Recursos Complementarios

Recursos complementarios para la guía [Cómo Probar APIs REST con Postman](https://qapractices.com/es/documentation/how-to-test-rest-api-postman/) en QAPractices.com.

El pack está separado en dos piezas a propósito:

- `jsonplaceholder-smoke.postman_collection.json` demuestra qué puede y qué no puede decirte JSONPlaceholder. La colección pasa porque sus assertions incorporan esas limitaciones, no porque finja que no existen.
- `local-api-workflow.postman_collection.json` ejercita autenticación real, persistencia, validación, respuestas negativas y casos data-driven contra la API determinista de `practice-api/server.mjs`.

## Contenido

| Ruta | Descripción |
| --- | --- |
| `practice-api/server.mjs` | API de práctica en Node.js sin dependencias, disponible en `http://127.0.0.1:4020`. Implementa login, CRUD, reset, validación 400/422, errores 401 de autenticación, 404 y datos semilla deterministas. |
| `collections/jsonplaceholder-smoke.postman_collection.json` | Colección smoke de cinco requests contra JSONPlaceholder. Incluye prueba ejecutable de que las escrituras no persisten y de que los payloads inválidos se aceptan. |
| `collections/local-api-workflow.postman_collection.json` | Flujo principal: reset, login, CRUD autenticado, checks negativos y validación data-driven. |
| `environments/local.postman_environment.json` | Entorno para la API local de práctica. |
| `environments/jsonplaceholder.postman_environment.json` | Entorno para la colección smoke pública. |
| `data/user-update-cases.json` | Archivo JSON de cinco filas para validar `PUT /users/2` con data-driven testing. |
| `examples/*.js` | Snippets de enseñanza. `scripts/build-collections.mjs` los incrusta en las colecciones, así la página y el asset ejecutable no se desincronizan sin que se note. |
| `scripts/verify-pack.js` | Harness de verificación. Arranca la API, ejecuta ambos runners, corre el archivo de datos y comprueba dos modos de sabotaje intencionales. |
| `scripts/generate-evidence-matrix.mjs` | Regenera los SVG de la matriz de verificación desde `reports/pack-coverage.json`; ningún valor del gráfico se escribe a mano. |
| `.github/workflows/api-tests.yml` | Workflow mínimo de GitHub Actions con runners pineados. |
| `reports/` | Salidas capturadas de los runners, matriz de cobertura machine-readable y su render SVG. Los tiempos cambian según la máquina; los status y los conteos de assertions son la evidencia importante. |

## Requisitos

- Node.js 20 o superior. Este pack se verificó localmente con Node.js `v26.13.1` y npm `11.20.0`; el workflow de CI pinea Node.js 20.
- Newman `6.2.3` y Postman CLI `1.97.2`, pineados en `npm-shrinkwrap.json`.
- Postman v12 si querés importar y correr las colecciones en la interfaz gráfica.

## Inicio rápido

```bash
npm ci
npm run verify
```

`npm run verify` reconstruye las colecciones desde `examples/`, arranca la API de práctica en el puerto `4020`, ejecuta el flujo con Newman y con Postman CLI, corre el archivo de cinco filas y comprueba que las assertions fallen en los modos de sabotaje previstos. Una corrida verde termina con una salida parecida a esta:

```text
ok newman-fixed: exit=0, requests=11, assertions=17, failed=0
ok postman-cli-fixed: exit=0, requests=11, assertions=17, failed=0
ok newman-data-driven: exit=0, requests=10, assertions=15, failed=0
ok postman-cli-data-driven: exit=0, requests=10, assertions=15, failed=0
ok newman-broken-validation: exit=1, requests=8, assertions=12, failed=2
ok newman-broken-persistence: exit=1, requests=5, assertions=8, failed=1
```

Para regenerar los reportes de texto y la matriz visual de verificación en `reports/`:

```bash
npm run evidence
```

## Ejecutar la API y las colecciones manualmente

Arrancá la API en una terminal:

```bash
npm run api
```

Ejecutá el flujo principal en otra terminal con el runner actual:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/local-api-workflow.postman_collection.json \
  -e environments/local.postman_environment.json \
  --no-report-events \
  --disable-unicode
```

El equivalente legado con Newman es:

```bash
node node_modules/newman/bin/newman.js run collections/local-api-workflow.postman_collection.json \
  -e environments/local.postman_environment.json \
  --reporters cli \
  --color off
```

Para correr solo la carpeta data-driven con el archivo JSON:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/local-api-workflow.postman_collection.json \
  -e environments/local.postman_environment.json \
  -i "03 Data-Driven Validation" \
  -d data/user-update-cases.json \
  --no-report-events
```

Con Newman, reemplazá `-i "03 Data-Driven Validation"` por `--folder "03 Data-Driven Validation"`.

## Evidencia smoke de JSONPlaceholder

La colección pública depende de la red y de un servicio que no controlás, así que no forma parte de la verificación de CI. Corréla cuando quieras reproducir la evidencia del tutorial:

```bash
node node_modules/newman/bin/newman.js run collections/jsonplaceholder-smoke.postman_collection.json \
  -e environments/jsonplaceholder.postman_environment.json \
  --reporters cli \
  --color off
```

La corrida capturada en `reports/jsonplaceholder-smoke-output.txt` ejecutó 5 requests y 7 assertions con 0 fallos. Las líneas importantes no son los checks verdes en sí: `POST /users` devolvió 201, `GET /users/11` devolvió 404, un email inválido también devolvió 201, `POST /login` devolvió 404 y el primer GET tardó 1434 ms. Ese es el límite de JSONPlaceholder como oráculo de testing.

## Casos discriminables

El harness no es teatro que solo puede salir verde. `practice-api/server.mjs` acepta dos modos de sabotaje mediante `PRACTICE_API_MODE`:

- `broken-validation` hace que `POST /users` acepte `invalid-email` con 201. El test negativo tiene que fallar con `expected response to have status code 422 but got 201`.
- `broken-persistence` acepta la creación pero no guarda el usuario. El test de read-after-write tiene que fallar con `expected response to have status code 200 but got 404`.

`scripts/verify-pack.js` espera esos fallos y falla a su vez si las assertions dejan de detectarlos.

## Notas sobre los runners

Newman 6.2.3 está incluido solo como comparación legada. La documentación oficial de Postman v12 dice que Newman no recibirá más updates ni fixes. Su árbol de dependencias transitivas también produce hallazgos en npm audit; no lo trates como una dependencia fresca para un pipeline nuevo de producción. El camino actual es Postman CLI y es el runner que aparece primero en el workflow.

El dominio `.test` de los emails está reservado para testing. Esos datos son payloads JSON dentro de una API local o de un servicio público tipo echo; no se envía ningún correo.

## Recursos relacionados

- [Cómo Probar APIs REST con Postman](https://qapractices.com/es/documentation/how-to-test-rest-api-postman/)
- [Cheat Sheet de Postman Test Scripts](https://qapractices.com/es/documentation/postman-test-scripts-cheat-sheet/)
- [Plantilla de Testing con Colecciones Postman](https://qapractices.com/es/templates/postman-collection-testing-template/)
- [Casos de Prueba para APIs REST](https://qapractices.com/es/test-cases/rest-api-test-cases/)
