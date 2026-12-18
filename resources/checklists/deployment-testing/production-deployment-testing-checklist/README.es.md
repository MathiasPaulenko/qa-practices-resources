# Checklist de Despliegue a Producción — Companion

Archivo companion del recurso [Checklist de Despliegue a Producción: 70 Checks](https://qapractices.com/es/checklists/production-deployment-testing-checklist).

Los 70 checks de despliegue vienen en un CSV importable para que un release manager los lleve a una planilla, una herramienta de gestión de tests o un ticket de runbook sin reescribir nada. El CSV espeja exactamente el checklist publicado — mismos ítems, mismo orden, mismos niveles de riesgo.

## Archivos

| Archivo | Contenido |
|---|---|
| `checklist-items.csv` | Los 70 ítems del checklist en 9 áreas (Verificación Pre-Despliegue, Readiness de Infraestructura y Configuración, Migraciones de Base de Datos, Health Checks y Apagado Prolijo, Readiness de Rollback, Readiness de Monitoring y Alertas, Verificación de Seguridad y Rendimiento, Smoke Tests del Cutover, Sign-off y Go/No-Go) con nivel de riesgo por ítem |

## Uso

- Importa `checklist-items.csv` como tareas (Jira, TestRail, una planilla) y ordena por `area` — corre las áreas en orden.
- Filtra por `risk` y trata cada `High` como gate duro: ningún ítem High sin marcar, ningún deploy.
- Escala la profundidad al radio de impacto: un release de solo configuración puede saltarse el load test, nunca la capacidad de rollback ni los smoke tests.

Recurso en el sitio: [qapractices.com/es/checklists/production-deployment-testing-checklist](https://qapractices.com/es/checklists/production-deployment-testing-checklist)
