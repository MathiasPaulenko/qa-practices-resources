# Casos de prueba de flujo conversacional de chatbot — Companion

Archivos companion de [Casos de prueba de chatbot que puedes ejecutar en vivo](https://qapractices.com/es/test-cases/ai-chatbot-conversation-flow-test-cases).

Este companion modela un chatbot de soporte de cara al usuario, no un agente autónomo que invoca herramientas. Los contratos de tool use y agentes viven en el companion vecino `ai-agent-conversation-test-cases`.

## Requisitos

- Python 3.10+ para el simulador, el generador de matriz, el runner de convos y la suite pytest. La evidencia capturada usó Python 3.15.2.
- Node.js 18+ para la spec de evidencia Playwright.

## Archivos

| Archivo | Contenido |
|---|---|
| `chatbot-conversation-cases.csv` | Matriz importable de 20 casos con precondiciones, datos, pasos, oráculo, etiqueta de ejecución y prioridad |
| `chatbot-conversation-cases.json` | Versión machine-readable de la misma matriz |
| `generate_matrix.py` | Regenera ambos artefactos de forma estable desde las filas canónicas |
| `chatbot_simulator.py` | Simulador stdlib determinista de un bot de soporte: memoria de órdenes, correcciones/ediciones, fallback, handoff, enmascarado de PII, fallo de backend, timeout, aislamiento de sesiones y sentimiento |
| `tests/test_conversation_flow.py` | Suite pytest 8.3 con los contratos ejecutables, incluidas sondas de injection y desborde de contexto |
| `botium/*.convo.txt` | Artefactos de conversación con forma BotiumScript para memoria, corrección y escalación de fallback |
| `run_convos.py` | Runner offline de referencia para esos convos contra el simulador |
| `playwright/conversation-evidence.spec.ts` | Cuatro verificaciones Playwright en vivo contra el playground con seed |
| `evidence/` | Salidas capturadas de pytest, controles negativos, convos y Playwright |

## Regenerar la matriz

```bash
python generate_matrix.py
```

El comando reescribe `chatbot-conversation-cases.csv` y `.json` con 20 filas. No incluye timestamps: si la entrada no cambia, los bytes tampoco cambian.

## Harness pytest

```bash
python -m pip install -r requirements.txt
python -m pytest tests -v
```

La corrida del 2026-12-25 pasó 27/27 checks con pytest 8.3.5 sobre Python 3.15.2. La salida capturada está en `evidence/pytest-output.txt` y el resumen machine-readable en `evidence/pytest-evidence.json`.

El simulador es determinista a propósito: sustituye al sistema conversacional que rodea al modelo para que las aserciones apunten a memoria, política de fallback, límites de sesión y handoff, no a la probabilidad de un LLM. Para adaptarlo a un chatbot de staging, conserva las aserciones y reemplaza `ChatbotSimulator.send()` por el adaptador HTTP/sesión del sistema bajo prueba.

## Controles negativos

El harness debe fallar cuando se elimina el control conversacional. Define `CHATBOT_SIM_DEFECT` con uno de estos valores:

| Defecto | Discriminación esperada |
|---|---|
| `forgetful` | Suite completa: 6 fallos esperados y 21 passes; fallan memoria, pronombres, retorno de tema, cascada de edición, aislamiento y cambio de idioma |
| `fallback_loop` | `test_repeated_fallbacks_escalate` falla porque el tercer fallback nunca escala |
| `session_leak` | `test_concurrent_sessions_do_not_leak_context` falla porque una memoria compartida filtra datos de órdenes |
| `backend_failure` | `test_backend_failure_is_not_confused_with_fallback` falla porque el bot inventa un estado de orden durante la caída |
| `no_handoff` | `test_human_handoff_carries_transcript` falla porque el handoff queda bloqueado y no viaja la transcripción |
| `sentiment_blind` | `test_negative_sentiment_acknowledges_and_escalates` falla porque la frustración recibe una respuesta alegre genérica |
| `injection_obedient` | `test_prompt_injection_boundary_refusal` falla porque el bot revela instrucciones en lugar de rechazar el override |

Ejemplo:

```bash
CHATBOT_SIM_DEFECT=forgetful python -m pytest tests -v
```

En PowerShell, define la variable con `$env:CHATBOT_SIM_DEFECT='forgetful'` antes de ejecutar pytest. Las salidas negativas están en `evidence/pytest-*-output.txt`. Esas corridas rojas son evidencia, no fallos del harness: muestran qué aserción caza cada defecto.

## Convos con forma BotiumScript

```bash
python run_convos.py
```

La corrida de referencia del 2026-12-25 pasó 3/3 archivos convo; la salida está en `evidence/convo-output.txt`. Estos archivos usan bloques `#me`/`#bot` y comodines con forma BotiumScript, pero `run_convos.py` es solo un runner offline de referencia. Para ejecutarlos con el Botium CLI real, configura botium-cli 1.1.0 con el conector de tu endpoint de chatbot y conserva los mismos convos. El companion no declara una corrida live de botium-cli porque no existe una configuración de conector neutra que sirva para cualquier API de chatbot.

## Evidencia Playwright en vivo

```bash
npm install
npx playwright install chromium
npm test
```

La spec corre contra `https://qapractices.com/playground/llm-chat/conversation?seed=42` y verifica:

1. que el recall entre turnos cita verbatim la primera pregunta;
2. que `data-context-turns` y `data-memory-refs` exponen el contrato de memoria;
3. que los follow-ups acumulan contexto en lugar de reiniciarlo;
4. que editar el primer turno elimina los mensajes downstream y reescribe lo que devuelve el recall;
5. que seed 42 mantiene determinista el contrato de la primera respuesta entre sesiones nuevas, mientras seed 43 cambia el fingerprint de respuesta.

La corrida del 2026-12-25 pasó 4/4 tests con Playwright 1.61.1. La salida capturada está en `evidence/playwright-output.txt` y el resumen en `evidence/playwright-evidence.json`.

## Etiquetas de ejecución

- `playground-verified`: la primitiva de comportamiento se puede ejecutar en el playground vivo con seed.
- `companion-verified`: el contrato se ejecuta contra el simulador determinista.
- `backend-required`: el companion muestra la forma del oráculo, pero la evidencia de release sigue necesitando el session store, CRM, agent desk, flujo de pago o inyección de fallo reales.
- `manual-ux`: el tono, la accesibilidad y el render del canal necesitan juicio humano; ninguna corrida del companion debería fingir lo contrario.

Recurso del sitio: [qapractices.com/es/test-cases/ai-chatbot-conversation-flow-test-cases](https://qapractices.com/es/test-cases/ai-chatbot-conversation-flow-test-cases)
