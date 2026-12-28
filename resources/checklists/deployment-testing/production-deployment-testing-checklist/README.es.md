# Checklist de Despliegue a Producción — Companion

Archivo companion del recurso [Checklist de Despliegue a Producción: 70 Checks Verificados](https://qapractices.com/es/checklists/production-deployment-testing-checklist).

Los 70 checks de despliegue vienen en un CSV importable para que un release manager los lleve a una planilla, una herramienta de gestión de tests o un ticket de runbook sin reescribir nada. El CSV espeja exactamente el checklist publicado — mismos ítems, mismo orden, mismos niveles de riesgo. El repositorio también trae los harnesses de medición y los datos crudos detrás de los dos gráficos de evidencia embebidos en el artículo: un baseline de latencia en producción y una traza real de drenaje ante SIGTERM.

## Archivos

| Archivo | Contenido |
|---|---|
| `checklist-items.csv` | Los 70 ítems del checklist en 9 áreas (Verificación Pre-Despliegue, Readiness de Infraestructura y Configuración, Migraciones de Base de Datos, Health Checks y Apagado Prolijo, Readiness de Rollback, Readiness de Monitoring y Alertas, Verificación de Seguridad y Rendimiento, Smoke Tests del Cutover, Sign-off y Go/No-Go) con nivel de riesgo por ítem |
| `scripts/check-env-vars.sh` | Gate pre-deploy: cada variable exigida por tu `.env.example` (o una lista explícita) existe en el entorno destino — la versión ejecutable del ítem de variables de entorno |
| `scripts/post-deploy-smoke-test.py` | Smoke test del cutover: el endpoint de health responde 200 y reporta exactamente la versión desplegada — atrapa el artefacto viejo aún sirviendo |
| `scripts/capture-performance-baseline.py` | Captura de baseline con curl: escribe timings crudos por request en CSV y un resumen JSON con metodología fija |
| `scripts/graceful-shutdown-evidence.py` | Harness de drenaje ante SIGTERM: levanta un servidor HTTP threaded, manda un SIGTERM real a mitad de request y valida el comportamiento |
| `scripts/generate-evidence-charts.py` | Generador determinista de los SVG de evidencia; solo lee los archivos de medición versionados |
| `run_tests.py` | Runner de un comando para la suite de regresión |
| `tests/test_scripts_regression.py` | Suite pytest de regresión para los gates de smoke test y variables de entorno, incluidos sus casos negativos |
| `evidence/performance-baseline-qapractices.csv` | Medición cruda de latencia, 40 muestras contra la página publicada del checklist |
| `evidence/performance-baseline-qapractices.json` | Metodología de captura y percentiles del baseline de latencia |
| `evidence/production-performance-baseline.svg` | Gráfico desktop generado embebido en el artículo |
| `evidence/production-performance-baseline-mobile.svg` | Variante para layout angosto seleccionada por el embed responsive `picture` del artículo |
| `evidence/graceful-shutdown-trace.json` | Traza timestamped de eventos cliente/servidor capturada dentro de un contenedor `python:3.13-slim` |
| `evidence/graceful-shutdown-trace.svg` | Timeline SIGTERM generado embebido en el artículo |
| `evidence/graceful-shutdown-trace-mobile.svg` | Variante para layout angosto seleccionada por el embed responsive `picture` del artículo |

## Uso

- Importa `checklist-items.csv` como tareas (Jira, TestRail, una planilla) y ordena por `area` — corre las áreas en orden.
- Filtra por `risk` y trata cada `High` como gate duro: ningún ítem High sin marcar, ningún deploy.
- Escala la profundidad al radio de impacto: un release de solo configuración puede saltarse el load test, nunca la capacidad de rollback ni los smoke tests.

## Scripts de verificación

Ambos scripts reciben su objetivo como parámetro — no hay nada hardcodeado a ningún stack concreto, ejecútalos contra tus propios hosts.

```bash
# Antes del deploy: cada variable que la app espera está realmente definida.
# Lee .env.example por defecto, o pasa nombres explícitos.
./scripts/check-env-vars.sh ruta/a/.env.example
./scripts/check-env-vars.sh DATABASE_URL JWT_SECRET S3_BUCKET

# Después del cutover: health da 200 Y la versión sirviendo es la que desplegaste.
python scripts/post-deploy-smoke-test.py https://tu-app.example.com 2.4.1 --environment production
```

Requisitos: bash 5+ para el gate; Python 3.10+ para los scripts de Python; curl para la captura del baseline. Los scripts de Python usan solo biblioteca estándar, así que no hace falta pip install en el contenedor de deploy. Los scripts de verificación salen con código distinto de cero al fallar, así que enchufan directo en un gate de pipeline. El smoke test espera un endpoint `/health` que responda JSON con campo `version` (y opcionalmente `environment`) — si el tuyo tiene otra forma, trata el script como el patrón a adaptar, que es lo que el ítem del checklist realmente pide.

## Suite de regresión

`tests/test_scripts_regression.py` versiona los casos negativos detrás de los scripts de verificación: un control verde del smoke test, un sabotaje de versión vieja, un sabotaje HTTP 500, un sabotaje de JSON inválido, un control verde de variables de entorno y un sabotaje de variable ausente. Cada caso del smoke test levanta su propio stub `/health` en un puerto localhost efímero y lo apaga al terminar; los casos de variables ejecutan el gate bash real en un entorno controlado del subproceso.

Ejecuta la suite desde este directorio:

```bash
python run_tests.py
```

Requisitos: Python 3.10+, pytest 8+ y bash. No hay un workflow de GitHub Actions dedicado a este companion, así que la convención es correr la suite localmente antes de cambiar o reverificar estos scripts.

El caso discriminable es el artefacto viejo: el control verde solo pasa cuando `/health` reporta exactamente la versión `2.4.1`; cuando el stub reporta `2.4.0`, el smoke script debe salir con 1. Si el script alguna vez acepta cualquier versión, la suite de regresión falla aunque el control verde siga pasando.

## Captura de evidencia

El script de rendimiento es una captura de baseline, no un load test: 40 GET comprimidos secuenciales con una pausa de 200 ms. Apúntalo a tu propio host de pre-producción o producción solo cuando esa tasa sea aceptable.

```bash
python scripts/capture-performance-baseline.py https://tu-app.example.com --samples 40
```

El harness de apagado necesita semántica de señales de Linux/macOS. Ejecútalo directo ahí, o desde este directorio en un contenedor Linux:

```bash
python scripts/graceful-shutdown-evidence.py
# o, con Docker disponible:
docker run --rm -v "$PWD:/work" -w /work python:3.13-slim python scripts/graceful-shutdown-evidence.py
```

Después de capturar datos, regenera los gráficos con:

```bash
python scripts/generate-evidence-charts.py
```

El generador de gráficos es determinista para los mismos archivos de entrada. La evidencia medida commiteada aquí es una foto: el baseline de latencia incluye el camino de red del autor y no es un SLA portable; el servidor de apagado es una implementación de referencia mínima, no un sustituto de probar tu propio servicio.

## Comportamiento ante fallos

Estos harnesses discriminan en vez de limitarse a producir una salida tranquilizadora:

- `capture-performance-baseline.py` sale con código distinto de cero si cualquier muestra medida devuelve no-200.
- `graceful-shutdown-evidence.py` sale con código distinto de cero si el request en curso no termina con 200, si un health probe nuevo sigue teniendo éxito después de SIGTERM, si el proceso sale antes de drenar o si el código de salida no es 0.
- `python scripts/graceful-shutdown-evidence.py --delay 0.1` es el sabotaje rápido: el request termina antes de SIGTERM, así que el harness falla porque el camino de drenaje nunca se ejercitó.

Recurso en el sitio: [qapractices.com/es/checklists/production-deployment-testing-checklist](https://qapractices.com/es/checklists/production-deployment-testing-checklist)

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica (igualdad byte a byte cuando el artefacto es determinista, campos clave cuando son datos de medición). Reescribir la evidencia canónica es una operación de mantenimiento y requiere el flag explícito `--write-canonical`.
