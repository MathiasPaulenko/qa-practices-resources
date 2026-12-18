# Prompts de IA para QA Engineers — Companion

Evidencia companion del recurso [Prompts de IA para QA](https://qapractices.com/es/prompts/ai-testing-prompts-for-qa-engineers).

Esta carpeta contiene el meta-prompt, las dos entradas deterministas del playground, las salidas crudas de los modelos y la validación ejecutable en navegador detrás de los ejemplos. Las salidas son evidencia, no archivos dorados retocados: `outputs/coverage-review.json` registra dónde pasó cada artefacto y dónde todavía necesitó revisión.

## Archivos

| Archivo | Propósito |
| --- | --- |
| `meta-prompt.txt` | Meta-prompt copiable usado para generar un prompt de QA específico. |
| `run_ollama_experiment.py` | Runner de librería estándar que completa el meta-prompt, llama modelos locales de Ollama y guarda salidas crudas. |
| `validate_playground.py` | Validación con Playwright de los comportamientos deterministas usados como oráculos. |
| `inputs/llm-streaming-input.txt` | Entrada completa para el escenario del chat LLM con streaming. |
| `inputs/registration-input.txt` | Entrada completa para el escenario del formulario de registro. |
| `outputs/generated-prompt-qwen3-5-9b-llm-streaming.txt` | Prompt generado por el meta-prompt para el escenario de streaming. |
| `outputs/strong-output-qwen3-5-9b-llm-streaming.md` | Artefacto QA producido desde ese prompt generado. |
| `outputs/weak-output-qwen3-5-9b-llm-streaming.md` | Artefacto base desde un prompt vago para el mismo escenario. |
| `outputs/strong-output-llama3-1-8b-llm-streaming.md` | Artefacto de un segundo modelo, incluido para mostrar varianza entre modelos. |
| `outputs/strong-output-qwen3-5-9b-registration.md` | Artefacto QA para el escenario de registro. |
| `outputs/playground-validation.json` | Evidencia ejecutable de los comportamientos sembrados del playground. |
| `outputs/coverage-review.json` | Revisión manual de cobertura, oráculos exactos y defectos restantes. |

Las carpetas `outputs/iteration*` conservan iteraciones anteriores fallidas o imperfectas. Son parte de la evidencia: los primeros borradores confundieron checksums con contadores, inventaron un estado `hung` y leyeron mal la secuencia de reintentos del registro.

## Reproducir el experimento

Requisitos:

- Python 3.11+
- Ollama ejecutándose en `http://localhost:11434`
- Los modelos locales `Qwen3.5:9b` y `llama3.1:8b`
- Playwright para Python 1.65.3 con Chromium instalado

Ejecuta el experimento con modelos:

```bash
python run_ollama_experiment.py --model Qwen3.5:9b --scenario all --force
python run_ollama_experiment.py --model llama3.1:8b --scenario llm-streaming --force
```

Valida los hechos deterministas del playground contra producción:

```bash
python validate_playground.py
```

La validación escribe `outputs/playground-validation.json`. Comprueba los checksums de streaming `0c9c6580`, `1a1bd392` y `e358fbd6`, el stream colgado no terminal, la secuencia error-error-success del registro, la protección contra doble submit y el formato de referencia de éxito sembrado.

Las salidas de modelos son artefactos capturados. Volver a ejecutar el experimento puede producir texto distinto incluso con el mismo modelo, configuración y prompt.
