# Prompt de Playbook de Shift-Left Testing — Companion

Archivos del recurso [Prompt de IA: Playbook de Shift-Left Testing](https://qapractices.com/es/prompts/ai-prompt-shift-left-playbook/) en QAPractices.com. Pega `prompt.txt` en un LLM junto con `example-input.txt` y compara el playbook generado contra `playbook-sample.md`.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `prompt.txt` | El prompt en texto plano, listo para copiar en cualquier LLM |
| `example-input.txt` | El contexto de funcionalidad de ejemplo: descuento por niveles en Node.js 20 + Java 17 con GitHub Actions |
| `playbook-sample.md` | Extracto del output esperado — gates medibles y responsables por etapa |

## Notas

- Un buen output asigna cada check a un rol y cada gate a un número; "los tests pasan" no es un gate.
- Si el modelo ejecuta casos de prueba en Requirements o Design, no entendió el punto — las etapas tempranas previenen defectos, no ejecutan tests.
