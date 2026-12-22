# Crear una Estimación de Testing Defendible — Companion

Archivos para el recurso [Prompt de IA: Crear una Estimación de Testing Defendible](https://qapractices.com/es/prompts/ai-prompt-generate-test-estimate-from-requirements/) en QAPractices.com. Pegá `prompt.txt` en un LLM junto con `example-input.txt` y compará la estimación contra `sample-estimate.md`.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `prompt.txt` | El prompt en texto plano, listo para copiar en cualquier LLM |
| `example-input.txt` | El escenario de sprint planning: 8 historias de checkout, 3 testers, historia de promociones inestable |
| `sample-estimate.md` | La forma de salida esperada: tabla por fases que suma a un total base, contingencia justificada, supuestos explícitos |

## Notas

- Una buena salida declara la confianza y los supuestos de los que depende — una estimación sin tabla de supuestos no se puede defender en planificación.
- Vigilá el modo de fallo: una cifra plana única sin WBS. Los entregables del prompt existen porque las estimaciones planas colapsan cuando se mueve un requisito.
