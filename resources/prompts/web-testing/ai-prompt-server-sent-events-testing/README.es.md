# Prompt de Testing de Server-Sent Events — Companion

Archivos del recurso [Prompts de IA para Testing de Server-Sent Events](https://qapractices.com/es/prompts/ai-prompt-server-sent-events-testing/) en QAPractices.com. Pega `prompt.txt` en un LLM junto con `example-input.txt` y compara los escenarios generados contra un stream real usando `sse-curl-tests.sh`.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `prompt.txt` | El prompt completo en texto plano, listo para copiar en cualquier LLM |
| `example-input.txt` | La configuración de ejemplo del recurso: Node.js 20 + Express 4 detrás de nginx 1.25 |
| `sse-curl-tests.sh` | Verificaciones manuales con curl para los escenarios de mayor valor: headers de respuesta, buffering del proxy, reanudación con `Last-Event-ID` y comentarios de heartbeat |

## Requisitos

- curl 8.x (se necesita `--no-buffer` para que el stream no se almacene en búfer localmente)
- Un endpoint SSE que emita eventos a un intervalo conocido
- Para la prueba de buffering: un proxy como nginx 1.25 delante del endpoint

## Notas

- Si `sse-curl-tests.sh` muestra todos los eventos llegando juntos tras varios segundos, un proxy está almacenando en búfer: configura `proxy_buffering off` y `X-Accel-Buffering: no` en la ubicación SSE.
- `Last-Event-ID` solo lo envía automáticamente la API `EventSource`; con curl se envía manualmente con `-H "Last-Event-ID: <id>"`.
