#!/usr/bin/env bash
# Smoke check the whole environment; exits non-zero on any failure.
set -euo pipefail
docker compose ps --format json | grep -q '"State":"running"' || { echo "services down"; exit 1; }
docker compose exec -T postgres pg_isready -U qa -d orders_test || { echo "postgres not ready"; exit 1; }
docker compose exec -T redis redis-cli ping | grep -q PONG || { echo "redis not ready"; exit 1; }
curl -sf http://localhost:8025/api/v1/messages?limit=1 > /dev/null || { echo "mailhog unreachable"; exit 1; }
curl -sf http://localhost:4000/health > /dev/null || { echo "api unreachable"; exit 1; }
echo "environment ready"
