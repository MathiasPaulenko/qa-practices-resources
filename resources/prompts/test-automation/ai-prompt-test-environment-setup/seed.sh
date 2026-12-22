#!/usr/bin/env bash
# Seed the test database: migrations + anonymized fixtures.
set -euo pipefail
docker compose exec -T postgres psql -U qa -d orders_test -f /migrations/001_init.sql
docker compose exec -T postgres psql -U qa -d orders_test -f /fixtures/customers_500.sql
docker compose exec -T postgres psql -U qa -d orders_test -f /fixtures/orders_2000.sql
echo "Expect: 500 customers, 2000 orders"
docker compose exec -T postgres psql -U qa -d orders_test -c "SELECT count(*) FROM customers; SELECT count(*) FROM orders;"
