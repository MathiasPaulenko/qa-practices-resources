# QA Documentation Audit — Companion

Runnable companion for [QA Documentation Audit: What to Keep or Delete](https://qapractices.com/documentation/qa-documentation-guide).

This is a **controlled fixture**, not a real client repository and not industry statistics. It exists so you can run the audit machinery, inspect the same signals shown in the guide and adapt the method to your own documentation folder.

## Contents

| File | Purpose |
|---|---|
| `audit_docs.py` | Python stdlib script that scans Markdown files and emits inventory signals as CSV. |
| `fixture-docs/` | Twelve controlled QA documents: current files, stale files, duplicates, orphan notes and compliance records. |
| `inventory.csv` | Deterministic scan output generated with the command below. |
| `decision-ledger.csv` | Human decision for each scanned document: keep, link, merge, archive or delete. |
| `test_audit_docs.py` | Unit tests, including a negative control portfolio with no hygiene signals. |

## Run it

Python 3.12 or newer. No third-party packages are required.

```bash
python audit_docs.py fixture-docs --out inventory.csv --as-of 2026-12-21
```

Then inspect the result:

```bash
python -m unittest test_audit_docs.py
```

The fixture uses `--as-of 2026-12-21` so the output remains stable. In a real repository you can omit that argument and the script uses the current date.

## What the script detects

The scan reports objective hygiene signals: missing owner, reader, decision, trigger or review date; stale living documents; orphan documents; and exact or near duplicates. It does **not** decide what to delete. `decision-ledger.csv` is the human step: signals are evidence, not a verdict.

Discriminable check for future verification: `test_fixture_detects_expected_signals` must fail if duplicate detection, orphan detection or stale-date logic is removed. `test_negative_control_clean_portfolio_has_no_signals` must fail if the scanner starts reporting noise on a clean two-document portfolio.
