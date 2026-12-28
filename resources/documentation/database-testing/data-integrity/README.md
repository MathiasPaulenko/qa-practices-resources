# Data Integrity Testing — Reproducible PostgreSQL Lab

Companion to the [Data Integrity Testing guide](https://qapractices.com/documentation/data-integrity/) on QAPractices. This is not a set of snippets that assume your warehouse exists: it is a self-contained PostgreSQL lab with a deterministic seed, a controlled source-to-target copy, seven seeded defects and versioned outputs showing exactly which control catches which corruption.

## What the lab proves

The healthy baseline passes every targeted SQL check, reconciles source and target, matches the golden fixture and passes the Great Expectations suite. The seeded mutations then show the boundary of each layer:

- duplicate emails, orphan orders, null totals, total mismatches and temporal inversions are caught by targeted SQL;
- a consistent rounding drift keeps row counts identical and the target internally consistent, so targeted SQL and the GX suite pass while aggregate reconciliation, checksums and the golden diff fail;
- missing rows are invisible to the order-total invariant but row-count reconciliation catches them;
- the static golden diff catches every mutation in this fixture, which is useful for a known baseline but not a complete control for continuously changing production data.

The measured results live in `results/mutation-matrix.json`, `results/reconciliation-output.txt` and `results/gx-output.txt`. The matrix JSON also carries row-level golden-diff details for every mutation. Both SVG evidence panels are generated from that JSON, not drawn by hand.

## Requirements

- Docker with the Compose plugin (tested with Docker Engine 29.10.1 and Compose v5.8.1)
- Node 20+ only for the optional UI/API fixture

No local PostgreSQL, Python or Great Expectations installation is needed for the core lab.

## Run the core lab

```bash
docker compose up --build --abort-on-container-exit --exit-code-from runner runner
docker compose run --rm --no-deps runner python generate_mutation_matrix_svg.py
```

The first command rebuilds the database from `schema.sql` + `seed.sql`, copies source to target with `etl_copy.sql`, then applies each file in `mutations/` to a fresh baseline. It exits 0 when the harness itself runs correctly; mutation failures are data in the matrix, not process failures.

Outputs:

| File | Contents |
|---|---|
| `results/mutation-matrix.json` | Stable machine-readable defect × control matrix; no volatile timestamps |
| `results/reconciliation-output.txt` | Human-readable transcript with counts, sums, checksums and escaped layers |
| `results/gx-output.txt` | Concise Great Expectations baseline and mutation outcomes |
| `results/mutation-matrix.svg` | Desktop defect × control visualization generated from the JSON |
| `results/mutation-matrix-mobile.svg` | Mobile defect × control visualization generated from the JSON |
| `results/rounding-drift-diff.svg` | Desktop row-level diff for the consistent rounding mutation |
| `results/rounding-drift-diff-mobile.svg` | Mobile row-level diff for the consistent rounding mutation |

## Files

| Path | What it does |
|---|---|
| `schema.sql` | Creates constrained `source` tables and deliberately unconstrained `target` tables |
| `seed.sql` | Deterministic customers, orders, line items and address validity windows |
| `etl_copy.sql` | Minimal controlled source-to-target transition |
| `integrity_checks.sql` | Targeted SQL checks plus the source/target reconciliation query |
| `mutations/*.sql` | Seven negative controls, one defect at a time |
| `golden/*.csv` | Versioned golden fixture for the healthy target |
| `run_integrity_lab.py` | Harness that resets, mutates, evaluates and writes stable evidence |
| `gx_expectations.py` | Correct Great Expectations 1.25 suite using a query asset and `batch.validate(suite)` |
| `generate_mutation_matrix_svg.py` | Generates the matrix and rounding-diff SVG variants from the measured JSON |
| `mock-order-server.js` + `order-total.spec.ts` | Optional UI/API layer for the “no database access” case, with the API probe visible for inspection |

## Optional UI/API fixture

Use this when the question is not “is the stored row correct?” but “does the user see the same value the backend returned?”

```bash
npm install
npm run serve:mock
# in another terminal
npx playwright test order-total.spec.ts
```

The mock serves `GET /orders/42` and `GET /api/orders/42` on `127.0.0.1:4317`. The healthy fixture passes with `@playwright/test` 1.66.1. For the negative control, corrupt only the rendered value and run it again:

```bash
DISPLAY_TOTAL=140.37 npm run serve:mock
npx playwright test order-total.spec.ts   # expected: fails with unexpected value "$140.37"
```

## Discriminable by construction

The harness is not green-only theater. Each mutation is a sabotage case with an exact expected detector pattern, and the UI/API fixture has its own negative control through `DISPLAY_TOTAL`. If the harness stops detecting a seeded defect, the mutation matrix changes immediately.

Pinned versions: PostgreSQL 16.16, Python 3.12.12, psycopg 3.2.13, psycopg2-binary 2.9.11, SQLAlchemy 2.0.45, Great Expectations 1.25.0.
