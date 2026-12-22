# SQL Queries for Testing Cheat Sheet — Companion

Every query block from the [SQL Queries for Testing Cheat Sheet](https://qapractices.com/documentation/sql-queries-for-testing-cheat-sheet/) on QAPractices.com, organized as runnable `.sql` files you can point at a test database or adapt into your suite's verification step.

## Files

| File | What it covers |
| --- | --- |
| `core-commands.sql` | SELECT basics, WHERE clauses, JOINs, aggregation, subqueries and CRUD — the everyday command reference. |
| `testing-patterns.sql` | The QA-specific blocks: verify data after API calls, referential integrity, data consistency checks, and test data cleanup. |
| `useful-functions.sql` | String, date and conditional functions, with MySQL/PostgreSQL dialect notes in the comments. |

## Requirements

- Any relational database. The examples assume a `users`/`orders`/`products`/`order_items` schema.
- Dialect notes are in the comments: `AUTO_INCREMENT` and `INSTR` are MySQL; `INTERVAL '24 hours'` and `EXPLAIN ANALYZE` are PostgreSQL. On SQL Server use `TOP` instead of `LIMIT` and `GETDATE()` instead of `NOW()`.

## Usage

```bash
# Run a whole file against a test database (PostgreSQL)
psql -d test_db -f testing-patterns.sql

# Or MySQL
mysql -D test_db < testing-patterns.sql
```

Run verification queries inside a transaction that rolls back, or against a read replica — never against production. Tag test rows with a recognizable pattern (e.g. `email LIKE '%+qa%@%'`) so teardown stays safe.
