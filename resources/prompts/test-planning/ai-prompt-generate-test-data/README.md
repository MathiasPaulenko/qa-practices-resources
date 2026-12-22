# Generate Test Data Strategies — Companion

Files for the [AI Prompt: Generate Test Data Strategies](https://qapractices.com/prompts/ai-prompt-generate-test-data/) resource on QAPractices.com. Paste `prompt.txt` into an LLM with `example-input.txt`, then compare the generated dataset against `sample-dataset.sql`.

## Files

| File | What it is |
| --- | --- |
| `prompt.txt` | The prompt as plain text, ready to copy into any LLM |
| `example-input.txt` | Realistic entity context: `orders` table, GDPR constraint, 4 environments, 50k-row load need |
| `sample-dataset.sql` | A 10-row labeled dataset (valid/boundary/invalid/edge) matching the expected output shape |

## Notes

- Correct output never invents the schema — it asks for the field list when it's missing.
- Watch for the compliance failure mode: models suggesting production copies without masking rules. The prompt's PII rules exist because that's the default failure.
- Boundary values must trace to a declared constraint (`varchar(255)` → 0/1/254/255/256 chars). If a boundary doesn't name its constraint, it's decoration.
