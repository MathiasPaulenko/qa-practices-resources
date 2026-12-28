# Prompts de IA para QA Engineers — Companion

Evidencia companion del recurso [Prompts de IA para QA](https://qapractices.com/es/prompts/ai-testing-prompts-for-qa-engineers).

Esta carpeta contiene el meta-prompt, las dos entradas deterministas del playground, las salidas crudas de los modelos y la validación ejecutable en navegador detrás de los ejemplos. Las salidas son evidencia, no archivos dorados retocados: `outputs/coverage-review.json` registra dónde pasó cada artefacto y dónde todavía necesitó revisión.

## Archivos

| Archivo | Propósito |
| --- | --- |
| `meta-prompt.txt` | Meta-prompt copiable usado para generar un prompt de QA específico. |
| `run_ollama_experiment.py` | Runner de librería estándar que completa el meta-prompt, llama modelos locales de Ollama y guarda salidas crudas. |
| `validate_playground.py` | Validación con Playwright de los comportamientos deterministas usados como oráculos. |
| `capture_evidence.py` | Graba esos mismos oráculos en vídeo h264 con composites de fotogramas, para la evidencia visual incrustada en el recurso. |
| `inputs/llm-streaming-input.txt` | Entrada completa para el escenario del chat LLM con streaming. |
| `inputs/registration-input.txt` | Entrada completa para el escenario del formulario de registro. |
| `outputs/generated-prompt-qwen3-5-9b-llm-streaming.txt` | Prompt generado por el meta-prompt para el escenario de streaming. |
| `outputs/strong-output-qwen3-5-9b-llm-streaming.md` | Artefacto QA producido desde ese prompt generado. |
| `outputs/weak-output-qwen3-5-9b-llm-streaming.md` | Artefacto base desde un prompt vago para el mismo escenario. |
| `outputs/strong-output-llama3-1-8b-llm-streaming.md` | Artefacto de un segundo modelo, incluido para mostrar varianza entre modelos. |
| `outputs/strong-output-qwen3-5-9b-registration.md` | Artefacto QA para el escenario de registro. |
| `outputs/playground-validation.json` | Evidencia ejecutable de los comportamientos sembrados del playground. |
| `outputs/coverage-review.json` | Revisión manual de cobertura, oráculos exactos y defectos restantes. |
| `evidence/llm-streaming-oracles-seed-42.mp4` | Validación de streaming grabada: checksum de finalización, error a mitad de stream con reintento, stop, regeneración y stream colgado. |
| `evidence/llm-streaming-keyframes-seed-42.webp` | Tres fotogramas reales de esa captura como respaldo estático. |
| `evidence/registration-error-retry-seed-42.mp4` | Validación de registro grabada: doble clic contado una vez, secuencia error-error-success y referencia sembrada. |
| `evidence/registration-keyframes-seed-42.webp` | Tres fotogramas reales de esa captura como respaldo estático. |
| `evidence/capture-manifest.json` | Hechos DOM observados en cada punto grabado. |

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

Regenera la evidencia visual (requiere ffmpeg en el PATH):

```bash
python capture_evidence.py
```

La captura escribe los clips mp4, los composites webp y `evidence/capture-manifest.json`. Los vídeos son h264 baseline, `yuv420p`, dimensiones pares, `+faststart`, crf 28. Los mismos archivos se copian byte-idénticos al repositorio web en `src/assets/images/evidence/ai-testing-prompts-for-qa-engineers/`.

Las salidas de modelos son artefactos capturados. Volver a ejecutar el experimento puede producir texto distinto incluso con el mismo modelo, configuración y prompt.

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica (igualdad byte a byte cuando el artefacto es determinista, campos clave cuando son datos de medición). Reescribir la evidencia canónica es una operación de mantenimiento y requiere el flag explícito `--write-canonical`.
