# Prompt de IA: Testing de Sesgo en Imágenes con IA

Recursos complementarios para [Prompts de IA para Testing de Sesgo en Imágenes con IA](https://qapractices.com/es/prompts/ai-prompt-test-ai-image-bias/).

## Contenido

- `prompt.txt` — el prompt completo del plan de testing de sesgo, listo para pegar en un LLM.
- `example-input.txt` — contexto de funcionalidad rellenado para un generador de avatares.
- `annotation-rubric.csv` — hoja de anotación por imagen; dos revisores deberían rellenarla por separado.
- `distribution_check.py` — cuenta las distribuciones de atributos por escenario y marca cualquier grupo por encima del 60%.

## Uso

1. Pega `prompt.txt` en tu LLM y reemplaza los valores entre corchetes (ver `example-input.txt`).
2. Genera las muestras que indica el plan y anótalas en `annotation-rubric.csv`.
3. Ejecuta `python distribution_check.py` para obtener el PASS/FAIL por escenario.
