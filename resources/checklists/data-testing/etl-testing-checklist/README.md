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

## Requirements

Python 3.10 or newer. What you get depends on your interpreter, because Great Expectations 1.x does not support Python 3.15 yet (`requires_python < 3.15` on PyPI, verified against 1.25.0 — the latest release):

| Your Python | What pip installs | What you get |
|---|---|---|
| 3.10 – 3.14 | pytest, pandas, Great Expectations | The full suite: **18 passed**, plus the GX validation gate |
| 3.15+ | pytest only | **17 passed + 1 skipped** — the GX gate test skips itself declaratively; the harness, the reconciliation pack and the drill all run, they never depended on GX |

The environment markers in `requirements.txt` make this automatic: on 3.15 pip cleanly omits Great Expectations and pandas instead of failing the whole install atomically. pandas carries the same marker because every consumer of it is GX-dependent — installing it on 3.15 would be dead weight. `python expectations/gx_orders_validation.py` and `python tools/capture_evidence.py` need the full environment, so they run on Python 3.10 – 3.14 only.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
python tools/etl_harness.py
python tools/verify_reconciliation.py
python tools/drill_silent_drop.py
python expectations/gx_orders_validation.py   # Python 3.10 – 3.14 only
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

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After writing, the script prints a comparison of the fresh run against the canonical evidence (byte equality where the artifact is deterministic, key fields where it is measurement data). Rewriting the canonical evidence is a maintenance operation and requires the explicit `--write-canonical` flag.

```bash
python tools/capture_evidence.py
```

The capture aborts without writing anything if a drill does not produce the expected outcome. pytest elapsed time and local venv paths are normalized and newlines are LF; nothing else is edited, so identical runs produce byte-identical transcripts.
