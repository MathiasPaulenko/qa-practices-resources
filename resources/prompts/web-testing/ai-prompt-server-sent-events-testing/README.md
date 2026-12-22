# Server-Sent Events Testing Prompt — Companion

Files for the [AI Prompts for Server-Sent Events Testing Scenarios](https://qapractices.com/prompts/ai-prompt-server-sent-events-testing/) resource on QAPractices.com. Paste `prompt.txt` into an LLM together with `example-input.txt`, then compare the generated scenarios against a real stream using `sse-curl-tests.sh`.

## Files

| File | What it is |
| --- | --- |
| `prompt.txt` | The full prompt as plain text, ready to copy into any LLM |
| `example-input.txt` | The example configuration from the resource: Node.js 20 + Express 4 behind nginx 1.25 |
| `sse-curl-tests.sh` | Manual curl checks for the highest-value scenarios: response headers, proxy buffering, `Last-Event-ID` resume and heartbeat comments |

## Requirements

- curl 8.x (`--no-buffer` is required so the stream is not buffered locally)
- An SSE endpoint that emits events at a known interval
- For the buffering test: a proxy such as nginx 1.25 in front of the endpoint

## Notes

- If `sse-curl-tests.sh` shows all events arriving at once after several seconds, a proxy is buffering: set `proxy_buffering off` and `X-Accel-Buffering: no` on the SSE location.
- `Last-Event-ID` is only sent automatically by the `EventSource` API; curl sends it manually with `-H "Last-Event-ID: <id>"`.
