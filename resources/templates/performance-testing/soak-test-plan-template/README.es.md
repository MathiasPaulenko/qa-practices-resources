# Plantilla de Plan de Prueba de Soak — Companion

Archivos independientes para la [Plantilla de Plan de Prueba de Soak](https://qapractices.com/es/templates/soak-test-plan-template/) de QAPractices.

## Contenido

- `soak-test-plan-template.md` — plan en blanco: metadata, perfil de carga, métricas/umbrales, checkpoints, condiciones de abort, hallazgos.
- `sample-soak-test-plan.md` — el mismo plan completado: un soak de 24h con k6 en una API de checkout que cazó una fuga de memoria.

## Cómo usarla

1. Fija la versión de herramienta y build en la metadata.
2. Define la duración de meseta ≥ 1,5× tu ciclo de reinicio en producción.
3. Escribe los umbrales antes de la ejecución — la deriva se mide contra el baseline del minuto 15.
