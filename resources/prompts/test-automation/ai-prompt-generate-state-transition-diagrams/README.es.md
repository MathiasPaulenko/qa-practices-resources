# Generar Diagramas de Transición de Estados — Companion

Archivos del recurso [Prompt de IA: Generar Diagramas de Transición de Estados](https://qapractices.com/es/prompts/ai-prompt-generate-state-transition-diagrams/) en QAPractices.com. Pegá el prompt en un LLM con el input de ejemplo y compará el diagrama Mermaid que genera contra `order-lifecycle.mmd`.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `prompt.txt` | El prompt en texto plano, listo para copiar en cualquier LLM |
| `example-input.txt` | La descripción de la feature del ciclo de orden usada como Ejemplo de Input — 9 estados, restricción de cancelación antes del envío, retry desde PaymentFailed |
| `order-lifecycle.mmd` | El output `stateDiagram-v2` esperado; compilalo en el Mermaid Live Editor para verificar la sintaxis del modelo |

## Notas

- Un buen output tiene que incluir tanto `PaymentFailed` (estado de error) como la arista `Paid → Refunded` de cancelación antes del envío — los modelos que saltan estados de error son justo el fallo que este prompt busca marcar.
- El análisis de cobertura esperado reporta 0% de N-switch para la tabla de transiciones individuales; las secuencias (ej. `Paid → Shipped → ReturnRequested → Refunded`) necesitan cobertura más profunda.
