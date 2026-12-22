# Build a Defensible Test Estimate — Companion

Files for the [AI Prompt: Build a Defensible Test Estimate](https://qapractices.com/prompts/ai-prompt-generate-test-estimate-from-requirements/) resource on QAPractices.com. Paste `prompt.txt` into an LLM with `example-input.txt`, then compare the estimate against `sample-estimate.md`.

## Files

| File | What it is |
| --- | --- |
| `prompt.txt` | The prompt as plain text, ready to copy into any LLM |
| `example-input.txt` | The sprint-planning scenario: 8 checkout stories, 3 testers, unstable promo story |
| `sample-estimate.md` | The expected output shape: phase table summing to a base total, justified contingency, explicit assumptions |

## Notes

- A good output states confidence and the assumptions it depends on — an estimate without an assumptions table can't be defended in planning.
- Watch the failure mode: a single flat hour figure with no WBS. The prompt's deliverables exist because flat estimates collapse when one requirement moves.
