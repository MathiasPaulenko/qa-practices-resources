# AI Prompt: GDPR-Aligned Data Masking Rules

Companion resources for [AI Prompt: Build GDPR-Aligned Data Masking Rules](https://qapractices.com/prompts/ai-prompt-test-data-privacy-gdpr-masking/).

## Contents

- `masking-rules.sql` — deterministic masking for `customers`, `orders`, `payments` on PostgreSQL 16, safe to run in an Airflow DAG or dbt post-hook.
- `verify-integrity.sql` — referential-integrity and re-identification checks; every query must return 0 before testers touch the copy.

## Usage

1. Run `masking-rules.sql` inside a transaction on the QA copy.
2. Run `verify-integrity.sql` — all three checks must return 0.
3. Keep any token/mapping vault outside the test environment.
