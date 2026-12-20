# ETL Testing Checklist — Runnable Companion

Executable verification kit for the [ETL testing checklist](https://qapractices.com/checklists/etl-testing-checklist/). Every number the checklist cites comes out of this repository, and the test suite re-runs the pipeline so the claims cannot silently drift.

## What is inside

- `fixtures/orders_source.csv` — a 50-row source extract with defects seeded on purpose: one row with a missing `order_id`, one with a negative total, one with a malformed email, two internal test rows the business rules exclude, and two re-extracted duplicates. UTF-8 cities (`São Paulo`, `München`) prove encoding survives the pipeline.
- `tools/etl_harness.py` — a batch pipeline simulator: extract, filter, validate, dedupe, load. Every source row lands in exactly one bucket (`loaded`, `rejected`, `filtered`, `deduplicated`) with an audit record, rejected rows go to quarantine carrying their rejection reason, and the load is idempotent (`INSERT OR IGNORE` keyed on `order_id`).
- `sql/reconciliation.sql` — the reconciliation pack: bucket census, the accounting identity, control totals per currency, the fact-vs-audit cross-check, and quarantine visibility.
- `tools/verify_reconciliation.py` — runs the pipeline and executes every query in the pack against the resulting warehouse.
- `tools/drill_silent_drop.py` — the silent-loss drill, runnable: sabotages an in-memory copy of the harness so deduplicated rows drop without an audit record, and the reconciliation identity breaks with exactly 2 unaccounted rows.
- `expectations/gx_orders_validation.py` — a Great Expectations 1.25 validation gate over the raw extract. Four expectations fail on the seeded defects; that failure is the correct behavior.
- `evidence/` — verbatim transcripts of real runs, including negative drills, with sha256 hashes in `manifest.json`.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
python tools/etl_harness.py
python tools/verify_reconciliation.py
python expectations/gx_orders_validation.py
python -m pytest tests -q
```

The harness prints the verification report the checklist cites:

```text
reconciliation: 50 = 43 loaded + 3 rejected + 2 filtered + 2 deduplicated [OK]
rerun proof: second run of the same batch inserted 0 new rows (fact_orders still 43) [OK]
```

## The two drills worth reading

Run `python tools/drill_silent_drop.py` (or read `evidence/drill-silent-drop-breaks-identity.txt`): it sabotages the pipeline so deduplicated rows are dropped without an audit record — the classic silent data loss. The load still produces 43 fact rows and everything looks fine, except the reconciliation identity breaks with exactly 2 unaccounted rows. That break is what you alert on in production.

`evidence/drill-gx-clean-fixture-green.txt` is the negative control: strip the seeded defects in memory and the same six expectations go fully green, proving the red run is caused by the defects and not by broken rules.

## Regenerating evidence

```bash
python tools/capture_evidence.py
```

The capture aborts without writing anything if a drill does not produce the expected outcome. pytest elapsed time and local venv paths are normalized and newlines are LF; nothing else is edited, so identical runs produce byte-identical transcripts.
