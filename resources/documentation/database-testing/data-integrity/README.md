# Data Integrity Testing — Runnable Examples

Companion to the [Data Integrity Testing: Best Practices Guide](https://qapractices.com/documentation/data-integrity/) on QAPractices. Three runnable examples covering the guide's core patterns: SQL integrity checks, a Great Expectations 1.x validation script and a Playwright spec that compares rendered UI totals against the API response.

## Files

| File | What it does |
|---|---|
| `integrity_checks.sql` | Six Postgres checks — uniqueness, referential integrity, nullability, order-total invariant, source/target reconciliation and temporal validity. Each returns zero rows on healthy data. |
| `gx_expectations.py` | Great Expectations 1.x script (tested on 1.25.0) that validates a Postgres `orders` table using `context.data_sources` and `batch.validate`. |
| `order-total.spec.ts` | Playwright spec asserting the `[data-testid="order-total"]` element matches `order.total` from the API response. |

## Requirements

- PostgreSQL 15+ (the SQL checks and the GX script assume an `orders`/`order_items`/`customers`/`customer_addresses` schema)
- Python 3.11+ with `great-expectations>=1.0`
- Node 20+ with `@playwright/test` for the spec

## Usage

```bash
# SQL: run against your Postgres instance
psql "$DATABASE_URL" -f integrity_checks.sql

# Python: point GX at the warehouse and validate the orders table
export GX_CONNECTION_STRING="postgresql+psycopg2://user:password@localhost:5432/warehouse"
python gx_expectations.py   # exits 0 on success, 1 on failed expectations

# Playwright: serve the app under test, then
npx playwright test order-total.spec.ts
```

The GX script exits non-zero when any expectation fails, so it can gate a pipeline step directly.
