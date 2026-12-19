# Preguntas de entrevista Postman — pack ejecutable FinFlow

Recursos complementarios de [Preguntas de entrevista Postman: 20 respuestas + pack CI](https://qapractices.com/es/documentation/postman-interview-questions/) en QAPractices.com.

FinFlow es un escenario ficticio de API de pagos. El pack sí es real: la colección corre contra el mock Express local de esta carpeta, los archivos de datos alimentan iteraciones de Newman y el caso de retry de refunds tiene un modo regression que falla y un modo corregido que pasa.

## Contenido

| Archivo | Descripción |
| --- | --- |
| `server/finflow-mock.js` | Mock local con Express 4 para auth, payments, refunds y webhooks del processor. Solo escucha en `127.0.0.1` y usa credenciales de demostración. |
| `collections/FinFlow-Payments-v3.json` | Colección Postman v2.1: 5 carpetas, 6 peticiones, 16 aserciones smoke, cadena `login → createPayment → getPayment`, una petición data-driven de payments, checks de retry de refunds y un webhook firmado. |
| `environments/local.json` | Environment para el mock local en `http://127.0.0.1:4010`. |
| `environments/staging.json` | Plantilla para una API real de staging. La URL `finflow.example` es un placeholder deliberado, no un servicio ejecutable. |
| `data/payments-test-data.csv` | 120 filas de payments: compras válidas, monedas inválidas, tokens expirados y claves de idempotencia duplicadas. |
| `data/refunds-edge-cases.json` | 6 filas de refunds con reintentos duplicados, reembolso parcial mínimo, montos inválidos y correlation IDs expirados. |
| `scripts/run-pack.js` | Arranca el mock en el modo necesario, ejecuta Newman, comprueba los resultados esperados y escribe la evidencia. |
| `reports/` | Salidas versionadas de la corrida local verificada, incluido `pack-coverage.json`. |
| `.github/workflows/api-tests.yml` | Plantilla copiable de GitHub Actions para ejecutar el pack en CI. |
| `package.json` / `npm-shrinkwrap.json` | Dependencias locales fijadas: Express 4.22.3 y Newman 6.2.3. |

## Requisitos

- Node.js 22 recomendado (Node.js 20+ también funciona)
- Newman 6.2.3 queda instalado localmente con `npm ci`; no hace falta instalación global
- Postman v11 o v12 si quieres inspeccionar la colección en la GUI

Nota de seguridad: Newman 6.2.3 está en maintenance mode y su árbol de dependencias tiene hallazgos transitivos en `npm audit`. Ejecuta este pack solo con los archivos confiables de este repositorio, mantén el mock en `127.0.0.1` y usa Postman CLI para automatización nueva.

## Inicio rápido

```bash
npm ci
npm run test:pack
```

`test:pack` ejecuta cuatro escenarios:

| Escenario | Resultado esperado | Salida verificada |
| --- | --- | --- |
| smoke | pasa | 6 peticiones, 16 aserciones, 0 fallidas |
| payments-data | pasa | 120 peticiones, 360 aserciones, 0 fallidas |
| refunds-regression | falla | 2 peticiones, 8 aserciones, 2 fallidas |
| refunds-fixed | pasa | 6 peticiones, 24 aserciones, 0 fallidas |

El fallo de regression es intencional. En modo regression, el retry que reutiliza el correlation ID del duplicate charge devuelve `422` con `RFN-2025-RETRY`; en modo corregido, el mismo retry devuelve `201` con `RFN-2025-OK`. Es el control negativo del pack: si el mock deja de reproducir el bug, `npm run test:pack` falla.

Para regenerar los archivos de evidencia versionados:

```bash
npm run evidence
```

Esto reescribe las salidas de texto y `reports/pack-coverage.json`.

## Ejecutar escenarios individuales de Newman

Arranca el mock en una terminal:

```bash
npm run mock
```

El mock arranca por defecto en modo corregido (fixed). Para reproducir la regresión manualmente, arráncalo con la variable de modo:

```bash
# Linux / macOS
FINFLOW_MODE=regression npm run mock

# Windows (cmd)
set FINFLOW_MODE=regression&& npm run mock

# Windows (PowerShell)
$env:FINFLOW_MODE="regression"; npm run mock
```

Después ejecuta una carpeta en otra terminal:

```bash
# Archivo de datos de payments con 120 filas
npx newman run collections/FinFlow-Payments-v3.json \
  -e environments/local.json \
  --folder "Payment Cases" \
  --iteration-data data/payments-test-data.csv \
  --color off --bail

# Edge cases de refunds
npx newman run collections/FinFlow-Payments-v3.json \
  -e environments/local.json \
  --folder Refunds \
  --iteration-data data/refunds-edge-cases.json \
  --color off --bail
```

Los archivos de datos están acotados por carpeta a propósito. Ejecutar toda la colección con `-d` repetiría auth, lifecycle y webhook una vez por fila. Es una buena respuesta de entrevista porque demuestra que el diseño data-driven no depende solo del formato del archivo: también depende de la estructura de la colección.

## Integración CI

En este repositorio, `.github/workflows/postman-interview-pack.yml` ejecuta `npm ci` y `npm run evidence` para este recurso y sube `reports/` como artifact.

El workflow dentro de esta carpeta, `.github/workflows/api-tests.yml`, es la plantilla copiable. Muévelo al directorio `.github/workflows/` del repositorio donde copies este pack. Usa las dependencias fijadas en `npm-shrinkwrap.json`; no instala una versión global móvil de Newman.

## Importar en Postman

1. Importa `collections/FinFlow-Payments-v3.json`.
2. Importa `environments/local.json`.
3. Arranca el mock con `npm run mock`.
4. Selecciona **FinFlow Local Mock** en Postman.
5. Ejecuta la colección completa o carpetas individuales.

La petición de login guarda `auth_token` en el environment. `environments/local.json` también incluye el token determinista de demostración para que las corridas de carpetas aisladas puedan autenticarse sin ejecutar antes la carpeta Auth.

## Notas de seguridad

Este mock es para practicar entrevistas en local. No lo expongas como servicio productivo, no reutilices sus credenciales de demostración y no tomes las fechas o métricas del incidente FinFlow como datos empíricos de producción. Son un escenario compuesto para entrevistas.

## Recursos relacionados

- [Preguntas de entrevista Postman: 20 respuestas + pack CI](https://qapractices.com/es/documentation/postman-interview-questions/)
- [Cómo testear APIs REST con Postman](https://qapractices.com/es/documentation/how-to-test-rest-api-postman/)
- [Guía de API Testing](https://qapractices.com/es/documentation/api-testing-guide/)
