# Generar Reporte de Cierre de Pruebas — Companion

Archivos para el recurso [Prompt de IA: Generar Reporte de Cierre de Pruebas](https://qapractices.com/es/prompts/ai-prompt-generate-test-closure-report/) en QAPractices.com. Pegá `prompt.txt` en un LLM junto con `example-input.txt` y compará la salida contra `sample-output.md`.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `prompt.txt` | El prompt en texto plano, listo para copiar en cualquier LLM |
| `example-input.txt` | Datos realistas del ciclo: 500 casos planificados, defectos por severidad, un alto abierto |
| `sample-output.md` | La forma esperada del reporte: resumen con recomendación primero, tablas de métricas, sign-off nombrado |

## Notas

- Una salida correcta nunca inventa métricas — las secciones sin datos de entrada dicen "Sin datos provistos".
- Vigilá el modo de fallo: una recomendación "Go" con defectos críticos abiertos. La regla de contradicción del prompt existe porque los modelos hacen esto cuando se la quita.
