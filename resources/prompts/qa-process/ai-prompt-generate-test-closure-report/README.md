# Generate Test Closure Report — Companion

Files for the [AI Prompt: Generate Test Closure Report](https://qapractices.com/prompts/ai-prompt-generate-test-closure-report/) resource on QAPractices.com. Paste `prompt.txt` into an LLM with `example-input.txt`, then compare the output against `sample-output.md`.

## Files

| File | What it is |
| --- | --- |
| `prompt.txt` | The prompt as plain text, ready to copy into any LLM |
| `example-input.txt` | Realistic cycle data: 500 planned cases, defect counts by severity, one open high |
| `sample-output.md` | The expected report shape: executive summary with recommendation first, metric tables, named sign-off |

## Notes

- A correct output never invents metrics — sections without input data say "No data provided".
- Watch for the failure mode: a "Go" recommendation while critical defects are open. The prompt's contradiction rule exists because models do this when the rule is removed.
