# Completed Sample — 24h k6 Soak on a Checkout API

## 1. Test Metadata

| Field | Value |
|---|---|
| Tool | k6 v0.54 with JSON output to Grafana/Prometheus |
| Environment | Staging — 2 app replicas, Postgres 16, Redis 7 |
| Build | checkout-api `3.8.0-rc2` |
| Owner | Performance QA — D. Vidal |
| Window | 2026-11-20 18:00 → 2026-11-21 18:00 |

## 2. Load Profile

| Parameter | Value |
|---|---|
| Virtual users | 120 (average observed production load) |
| Ramp-up | 10 minutes |
| Hold duration | 24 hours |
| Traffic mix | 60% browse catalog, 30% cart ops, 10% checkout |

## 3. Metrics and Thresholds

| Metric | Baseline (min 15) | Max accepted drift | Checkpoint source |
|---|---|---|---|
| Heap usage (per pod) | 412 MB | < 5%/hour growth | Prometheus |
| p95 response time | 340 ms | < 20% drift | k6 output |
| Error rate | 0.1% | < 1% sustained | k6 output |
| DB connections open | 38 | < 90% of pool (100) | pg_stat_activity |
| Disk usage | 41% | < 90% | Node exporter |

## 4. Monitoring Checkpoints

| Checkpoint | Time | Owner | Capture |
|---|---|---|---|
| CP-1 | T+2h | D. Vidal | Grafana dashboard snapshot |
| CP-2 | T+8h | On-call QA | Metrics table vs thresholds |
| CP-3 | T+16h | On-call QA | Metrics table vs thresholds |
| CP-4 | T+24h | D. Vidal | Final snapshot + verdict |

## 5. Abort Conditions

- Error rate > 5% for 10 consecutive minutes.
- Any pod OOM-killed or restarted by the orchestrator.
- Disk usage > 90% on any node.
- Staging needed for an emergency fix (document and reschedule).

## 6. Findings and Verdict

| Metric | Result | Threshold | Status | Defect |
|---|---|---|---|---|
| Heap growth | +9.2%/hour after hour 4 | < 5%/hour | Fail | PERF-233 |
| p95 drift | +14% at hour 24 | < 20% | Pass | — |
| Error rate | 0.2% max | < 1% | Pass | — |
| DB connections | 41 steady | < 90 | Pass | — |
| Disk usage | 44% at end | < 90% | Pass | — |

**Verdict: FAIL.** Heap grew steadily from hour 4 — the CP-3 heap dump showed session objects retained by a cache without TTL. Filed PERF-233; a repeat 24h run after the fix is scheduled.
