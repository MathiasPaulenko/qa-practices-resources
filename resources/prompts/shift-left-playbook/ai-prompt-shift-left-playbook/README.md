# Shift-Left Testing Playbook Prompt — Companion

Files for the [AI Prompt: Shift-Left Testing Playbook](https://qapractices.com/prompts/ai-prompt-shift-left-playbook/) resource on QAPractices.com. Paste `prompt.txt` into an LLM together with `example-input.txt` and compare the generated playbook against `playbook-sample.md`.

## Files

| File | What it is |
| --- | --- |
| `prompt.txt` | The prompt as plain text, ready to copy into any LLM |
| `example-input.txt` | The example feature context: tiered loyalty discount on Node.js 20 + Java 17 with GitHub Actions |
| `playbook-sample.md` | Expected output excerpt — measurable gates and named owners per stage |

## Notes

- A good output assigns every check to a role and every gate to a number; "tests pass" is not a gate.
- If the model runs test cases during Requirements or Design, it missed the point — early stages prevent defects, they do not execute tests.
