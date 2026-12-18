# Checklist de Despliegue a Producción — Companion

Archivo companion del recurso [Checklist de Despliegue a Producción: 70 Checks](https://qapractices.com/es/checklists/production-deployment-testing-checklist).

Los 70 checks de despliegue vienen en un CSV importable para que un release manager los lleve a una planilla, una herramienta de gestión de tests o un ticket de runbook sin reescribir nada. El CSV espeja exactamente el checklist publicado — mismos ítems, mismo orden, mismos niveles de riesgo.

## Archivos

| Archivo | Contenido |
|---|---|
| `checklist-items.csv` | Los 70 ítems del checklist en 9 áreas (Verificación Pre-Despliegue, Readiness de Infraestructura y Configuración, Migraciones de Base de Datos, Health Checks y Apagado Prolijo, Readiness de Rollback, Readiness de Monitoring y Alertas, Verificación de Seguridad y Rendimiento, Smoke Tests del Cutover, Sign-off y Go/No-Go) con nivel de riesgo por ítem |
| `scripts/check-env-vars.sh` | Gate pre-deploy: cada variable exigida por tu `.env.example` (o una lista explícita) existe en el entorno destino — la versión ejecutable del ítem de variables de entorno |
| `scripts/post-deploy-smoke-test.py` | Smoke test del cutover: el endpoint de health responde 200 y reporta exactamente la versión desplegada — atrapa el artefacto viejo aún sirviendo |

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

Requisitos: bash 5+ para el gate; Python 3.10+ para el smoke test — solo biblioteca estándar, no hace falta pip install en el contenedor de deploy. Ambos salen con código distinto de cero al fallar, así que enchufan directo en un gate de pipeline. El smoke test espera un endpoint `/health` que responda JSON con campo `version` (y opcionalmente `environment`) — si el tuyo tiene otra forma, trata el script como el patrón a adaptar, que es lo que el ítem del checklist realmente pide.

Recurso en el sitio: [qapractices.com/es/checklists/production-deployment-testing-checklist](https://qapractices.com/es/checklists/production-deployment-testing-checklist)
