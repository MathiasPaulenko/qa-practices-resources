# AI Prompt: Testing AI Image Generation Bias

Companion resources for [AI Prompts for Testing AI Image Generation Bias](https://qapractices.com/prompts/ai-prompt-test-ai-image-bias/).

## Contents

- `prompt.txt` — the full bias test plan prompt, ready to paste into an LLM.
- `example-input.txt` — filled-in feature context for a recruitment avatar generator.
- `annotation-rubric.csv` — per-image annotation sheet; two reviewers should fill it independently.
- `distribution_check.py` — counts attribute distributions per scenario and flags any group above the 60% threshold.

## Usage

1. Paste `prompt.txt` into your LLM and replace the bracketed inputs (see `example-input.txt`).
2. Generate the samples the plan specifies and annotate them in `annotation-rubric.csv`.
3. Run `python distribution_check.py` to get PASS/FAIL per scenario.
