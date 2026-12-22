# Soak Test Plan

## 1. Test Metadata

| Field | Value |
|---|---|
| Tool | [e.g. k6 v0.54, output to Grafana/Prometheus] |
| Environment | [e.g. Staging — replicas, DB, cache versions] |
| Build | [app version under test] |
| Owner | [name] |
| Window | [start → end] |

## 2. Load Profile

| Parameter | Value |
|---|---|
| Virtual users | [average production load, not peak] |
| Ramp-up | [minutes] |
| Hold duration | [hours — at least 1.5x production restart cycle] |
| Traffic mix | [e.g. 60% browse, 30% cart, 10% checkout] |

## 3. Metrics and Thresholds

| Metric | Baseline (min 15) | Max accepted drift | Checkpoint source |
|---|---|---|---|
| Heap usage | | | |
| p95 response time | | | |
| Error rate | | | |
| DB connections open | | | |
| Disk usage | | | |

## 4. Monitoring Checkpoints

| Checkpoint | Time | Owner | Capture |
|---|---|---|---|
| CP-1 | T+2h | | |
| CP-2 | T+8h | | |
| CP-3 | T+16h | | |
| CP-4 | T+24h | | |

## 5. Abort Conditions

- Error rate > [5]% for 10 consecutive minutes.
- Any pod OOM-killed or restarted by the orchestrator.
- Disk usage > [90]% on any node.
- Environment needed for an emergency fix (document and reschedule).

## 6. Findings and Verdict

| Metric | Result | Threshold | Status | Defect |
|---|---|---|---|---|
| Heap growth | | | | |
| p95 drift | | | | |
| Error rate | | | | |
| DB connections | | | | |
| Disk usage | | | | |

**Verdict: [PASS / FAIL]** — [one-paragraph justification, defects filed, follow-up run scheduled]
