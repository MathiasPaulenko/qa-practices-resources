# Pack de evidencia de load testing con k6

Pack ejecutable de evidencia para la guía de QAPractices [Load testing con k6: qué demuestra cada escenario](https://qapractices.com/es/documentation/load-testing-with-k6/). Usa k6 v2.4.0 contra una API localhost determinista para mostrar qué demuestran realmente las corridas smoke, load, stress, spike y soak.

**No apuntes estos scripts a producción ni a un staging compartido.** Cada iteración escribe una orden. Ejecuta la API incluida en local y después adapta la forma de carga a un entorno de performance dedicado.

## Contenido

| Ruta | Propósito |
| --- | --- |
| `mock-api.mjs` | API de práctica Node sin dependencias en el puerto 4010, con órdenes sembradas, auth por token, errores de validación, perfiles de degradación e inspección de estado. |
| `lib/common.js` | Autenticación compartida, carga de usuarios con `SharedArray`, journey de órdenes de tres pasos, checks y métricas de negocio. |
| `scenarios/smoke-test.js` | Canario de dos VUs para verificar harness y forma de respuestas. |
| `scenarios/load-test.js` | Rampa orientada a SLA hasta 50 VUs con thresholds por endpoint, journey y rechazo de escritura. |
| `scenarios/stress-test.js` | Rampa diagnóstica de concurrencia de 50 a 100 VUs. |
| `scenarios/spike-test.js` | Salto repentino de 5 a 100 VUs, sostenimiento y descenso. |
| `scenarios/soak-test.js` | Canario de leak de noventa segundos a 15 iteraciones/s; no reemplaza un soak de horas. |
| `scenarios/closed-workload.js` | Sonda de comparación closed con tres VUs fijos. |
| `scenarios/open-workload.js` | Sonda de comparación open a 30 iteraciones/s con guarda de dropped iterations. |
| `scenarios/threshold-fail-smoke.js` | Threshold imposible `p(95)<1` usado para demostrar el exit code 99. |
| `scenarios/auth-per-iteration-probe.js` | Mide el costo de autenticar dentro de cada iteración. |
| `scripts/capture-evidence.mjs` | Ejecuta la suite, compacta los streams JSON crudos de k6 en CSV por segundo, muestrea el estado del soak y refresca los gráficos de evidencia. |
| `scripts/build-evidence-charts.mjs` | Regenera los SVG de evidencia desktop y mobile desde los artefactos CSV/JSON versionados. |
| `reports/` | Salidas de terminal versionadas, resúmenes crudos de k6, series CSV por segundo para closed/open/soak, muestras de estado del servidor, gráficos de evidencia generados y resumen agregado. |
| `.github/workflows/k6-load.yml` | Gate de CI para pull request/manual con Docker, artifact real de summary y sonda negativa de exit code. |

## Requisitos

- Node.js 20 o superior. La evidencia se capturó localmente con Node v26.13.1.
- Docker. La evidencia se capturó con Docker 29.10.1 y la imagen `grafana/k6:2.4.0`.
- No hacen falta dependencias npm.

Las credenciales de práctica son `load@qapractices.dev` y `load2@qapractices.dev`, ambas con password `correct-horse`. Solo existen en la API localhost.

## Inicio rápido

Levanta la API en una terminal:

```bash
node mock-api.mjs
```

Ejecuta un smoke test en otra terminal. En Windows y macOS:

```bash
docker run --rm -i -v "${PWD}:/work" -w /work grafana/k6:2.4.0 run --quiet -e BASE_URL=http://host.docker.internal:4010 --summary-export reports/smoke-summary.json scenarios/smoke-test.js
```

En Linux usa la red del host:

```bash
docker run --rm -i --network host -v "${PWD}:/work" -w /work grafana/k6:2.4.0 run --quiet -e BASE_URL=http://127.0.0.1:4010 --summary-export reports/smoke-summary.json scenarios/smoke-test.js
```

Ejecuta las comprobaciones estructurales sin Docker:

```bash
npm run verify
```

## Evidencia medida

La evidencia versionada se capturó el 2026-12-23 con `npm run capture:evidence`, que resetea la API antes de cada escenario y guarda tanto la salida de terminal como el JSON de `--summary-export`. Los números son mediciones, no promesas universales de performance; pequeñas variaciones son esperables en otra máquina.

| Sonda | Exit | Resultado medido |
| --- | ---: | --- |
| Smoke | 0 | 260 iteraciones, 782 requests, p95 HTTP de 31,4 ms, 100% checks. |
| Auth por iteración | 0 | 216 iteraciones y 865 requests en la misma forma de 10 segundos donde smoke hizo 260 iteraciones y 782 requests. |
| Load | 0 | 3.933 iteraciones; p95 de orders 32,4 ms; p95 de create-order 31,7 ms; todos los thresholds de SLA pasaron. |
| Stress | 0 | 10.311 iteraciones, p95 HTTP de 32,3 ms, sin requests HTTP fallidos; la corrida no alcanzó un punto de ruptura del servidor. |
| Spike | 0 | 7.386 iteraciones, p95 HTTP de 32,5 ms después de saltar de 5 a 100 VUs. |
| Soak canary | 0 | 1.350 iteraciones; p95 del journey de 250 ms; el servidor retuvo 4.050 payloads / 4.147.200 bytes. |
| Workload closed | 0 | 399 iteraciones a 11,4 iteraciones/s cuando el perfil degradado enlenteció el pool fijo de tres VUs. |
| Workload open | 0 | 1.051 iteraciones a 29,6 iteraciones/s con 0 dropped iterations. |
| Fallo de threshold | 99 | El threshold imposible `p(95)<1` se cruzó y k6 salió con 99 como se esperaba. |

La observación importante de closed vs open es la forma del throughput, no que una latencia sea universalmente mejor. El gráfico del workload hace visible el mecanismo: el throughput closed cae de unas 39 iteraciones/s a un dígito después de la degradación mientras el pool queda fijo en tres VUs; el throughput open se mantiene cerca de 30 porque el pool ocupado sube a la decena de VUs. El modelo open también expone fallos del generador mediante `dropped_iterations`.

## Refrescar la evidencia

Con la API corriendo en el puerto 4010:

```bash
npm run capture:evidence
```

El script ejecuta todos los escenarios, espera que la sonda de threshold salga con 99, escribe `reports/evidence-summary.json` y guarda el estado del soak antes, durante y después del canario de leak. Para closed/open/soak captura streams temporales de `--out json`, los compacta en `reports/timeseries/*.csv`, borra el NDJSON pesado y regenera `reports/charts/*.svg`. Ejecuta `npm run build:charts` si editas el renderizador de gráficos sin repetir k6. Los JSON no tienen un campo volátil `generatedAt`, así que los diffs se concentran en datos medidos y no en timestamps de captura.

## Comprobaciones discriminables

`npm run verify` está diseñado para fallar cuando se sabotea el oracle de práctica. Los casos negativos son los 401 por autenticación inválida o ausente, el error exacto `ORDER_ITEMS_INVALID` y la comprobación temporal de degradación. También comprueba que las series por segundo, las muestras de estado del soak y los SVG de evidencia existan y conserven las formas medidas. Si uno de esos comportamientos o artefactos se elimina o se debilita, la verificación debería ponerse en rojo; una corrida verde con un oracle roto no es evidencia válida.

## Comportamiento en CI

`.github/workflows/k6-load.yml` corre solo en pull requests y ejecución manual. Levanta la API de práctica, ejecuta el gate de load de SLA, demuestra que la sonda negativa sale con 99 y sube únicamente artifacts generados en el mismo job. No hay schedule habilitado, así que copiar el companion no genera uso inesperado de GitHub Actions.
