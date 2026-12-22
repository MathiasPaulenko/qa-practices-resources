# Generar Estrategias de Datos de Prueba — Companion

Archivos para el recurso [Prompt de IA: Generar Estrategias de Datos de Prueba](https://qapractices.com/es/prompts/ai-prompt-generate-test-data/) en QAPractices.com. Pegá `prompt.txt` en un LLM junto con `example-input.txt` y compará el dataset generado contra `sample-dataset.sql`.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `prompt.txt` | El prompt en texto plano, listo para copiar en cualquier LLM |
| `example-input.txt` | Contexto de entidad realista: tabla `orders`, restricción GDPR, 4 entornos, necesidad de 50k filas |
| `sample-dataset.sql` | Dataset etiquetado de 10 filas (válidos/límite/inválidos/edge) con la forma de salida esperada |

## Notas

- Una salida correcta nunca inventa el schema — pide la lista de campos cuando falta.
- Vigilá el modo de fallo de cumplimiento: modelos que sugieren copias de producción sin reglas de masking. Las reglas PII del prompt existen porque ese es el fallo por defecto.
- Los valores límite deben remitir a una restricción declarada (`varchar(255)` → 0/1/254/255/256 caracteres). Si un límite no nombra su restricción, es decoración.
