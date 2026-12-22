# Generate State Transition Diagrams — Companion

Files for the [AI Prompt: Generate State Transition Diagrams](https://qapractices.com/prompts/ai-prompt-generate-state-transition-diagrams/) resource on QAPractices.com. Paste the prompt into an LLM with the example input, then diff the generated Mermaid diagram against `order-lifecycle.mmd`.

## Files

| File | What it is |
| --- | --- |
| `prompt.txt` | The prompt as plain text, ready to copy into any LLM |
| `example-input.txt` | The order lifecycle feature description used as Example Input — 9 states, cancel-before-ship constraint, retry from PaymentFailed |
| `order-lifecycle.mmd` | The expected `stateDiagram-v2` output; compile it in the Mermaid Live Editor to verify the model's syntax |

## Notes

- A good output must include both `PaymentFailed` (error state) and the `Paid → Refunded` cancel-before-ship edge — models that skip error states are the failure mode this prompt is built to flag.
- The expected coverage analysis reports 0% N-switch coverage for the single-transition test table; sequences (e.g. `Paid → Shipped → ReturnRequested → Refunded`) need deeper coverage.
