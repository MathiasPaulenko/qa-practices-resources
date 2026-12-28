# Failover Testing Guide — Companion

Companion resource for the [Failover Testing Guide](https://qapractices.com/documentation/failover-testing-guide/).

This companion is a small failover laboratory. It runs two disposable Docker drills and keeps the raw evidence in versioned JSON/CSV files: a PostgreSQL primary/replica failover with write and read probes, and an HAProxy active/passive failover with HTTP probes. The point is not to prove that failover is fast. It is to show exactly where recovery time and data loss appear.

## Measured snapshot — 2026-12-26

### PostgreSQL 15.20 failover

| Measurement | Result |
|---|---:|
| Failure to first degraded write probe | 4,235 ms |
| Failure to promotion completed | 2,142 ms |
| Failure to first correct write | 13,042 ms |
| Promotion to first correct write | 10,900 ms |
| Failback start to first correct write | 1,468 ms |
| Replication lag at cutover | 1,936 bytes |
| Stale read window | 4,747 ms |
| Committed probe writes lost | 11 |
| User-visible write errors before recovery | 3 |

The first degraded write is constrained by the probe's 4-second timeout. The promotion itself finished in about two seconds, but the first correct write arrived eleven seconds later. That gap is the important lesson: a database promotion event is not the same thing as application recovery.

The drill deliberately disconnects the standby before cutover. Writes 13-23 committed on the old primary but never reached the replica, so promoting the replica sacrificed those probe rows. The read probe also observed stale replica reads for about 4.7 seconds while the old primary was still accepting writes.

### HAProxy 3.0.33 active/passive failover

| Measurement | Result |
|---|---:|
| Backend stop to first HTTP 503 | 919 ms |
| Backend stop to first backup success | 2,263 ms |
| Restart to first primary success | 599 ms |
| User-visible HTTP errors | 3 |

The load balancer drill uses `inter 500ms fall 2 rise 1` and `retries 0`. With retries disabled, requests sent to the dead active backend surface as HTTP 503 until the health check marks it down. A retrying proxy can hide some of those errors; that is a different failover contract, not a free improvement.

A reproduction run on 2026-12-27 repeated the important shape rather than the exact milliseconds: PostgreSQL still lost 11 committed probe writes with 1,936 bytes of lag, promotion-to-first-correct-write was 11,986 ms, and HAProxy produced 3 visible errors before the backup took over in 2,255 ms. The terminal playback and capture manifest record that green rerun end to end.

## Contents

| Path | Purpose |
| --- | --- |
| `postgres/init-primary.sh` | Initializes the probe table, probe user, replication user and replication slot. |
| `postgres/basebackup-replica.sh` | Builds a standby or rejoined node with `pg_basebackup` inside a disposable container. |
| `postgres/write-probe.sh` | Writes timestamped probe rows through libpq `target_session_attrs=read-write` failover. |
| `postgres/read-probe.sh` | Reads the replica continuously and records recovery state plus the newest visible probe row. |
| `postgres/replication-lag.sql` | Compact `pg_stat_replication` lag query for a real primary. |
| `scripts/postgres_failover_drill.py` | Orchestrates the PostgreSQL drill and writes the JSON/CSV evidence. |
| `haproxy/haproxy.cfg` | HAProxy active/passive configuration used by the service drill. |
| `haproxy/backend-a/`, `haproxy/backend-b/` | Tiny nginx backends whose response body identifies the active node. |
| `scripts/lb_failover_drill.py` | Orchestrates the HAProxy drill and writes the JSON/CSV evidence. |
| `scripts/render_failover_timeline.py` | Regenerates the desktop and mobile SVG timelines from the measured CSV/JSON. |
| `scripts/render_failover_consistency.py` | Regenerates the consistency SVG that compares committed writes with replica visibility. |
| `scripts/render_lb_transition.py` | Regenerates the HAProxy backend-transition SVG from the HTTP probe rows. |
| `scripts/capture_failover_terminal_evidence.py` | Reruns the drills for a fresh date, captures timestamped stdout and renders the terminal mp4 plus manifest. |
| `scripts/failover-drill-runbook.sh` | Runs both drills, renders the SVG evidence and executes the artifact contract tests. |
| `scripts/lb-healthcheck-poll.sh` | Manual polling loop for a real staging/load-balancer endpoint. |
| `litmus/chaosengine-pod-delete.yaml` | Optional LitmusChaos pod-delete trigger for a Kubernetes deployment named `payments`. |
| `evidence/` | Canonical and reproduction JSON/CSV artifacts, plus the timestamped terminal capture manifest. |
| `artifacts/` | SVG visualizations and terminal mp4 generated from the evidence, not drawn or edited by hand. |
| `tests/test_artifact_contracts.py` | Guards the evidence contract and the claims made by the guide. |
| `scripts/dr-drill-runbook.sh` | Compatibility wrapper only; full backup-restore disaster recovery is outside this companion. |

## Requirements

- Docker 29.x or a compatible recent Docker Engine/Desktop installation
- Python 3.11+ (the canonical run used Python 3.15.2)
- pytest 8.x or newer if you want to run the artifact contract tests
- Bash for the optional runbook wrapper
- Pillow 10+ plus ffmpeg/ffprobe on PATH only if you want to recapture the terminal mp4

The scripts pull or reuse these images:

- `postgres:15-bookworm` — PostgreSQL 15.20 in the canonical run
- `haproxy:3.0-alpine` — HAProxy 3.0.33 in the canonical run
- `nginx:1.27-alpine` — nginx 1.27.5 in the canonical run

## Reproduce the evidence

Run the Python scripts from this directory:

```bash
python scripts/postgres_failover_drill.py --date 2026-12-26
python scripts/lb_failover_drill.py --date 2026-12-26
python scripts/render_failover_timeline.py --date 2026-12-26
python scripts/render_failover_consistency.py --date 2026-12-26
python scripts/render_lb_transition.py --date 2026-12-26
python -m pytest -q tests/test_artifact_contracts.py
```

Or run the whole suite through Bash:

```bash
DATE=2026-12-26 ./scripts/failover-drill-runbook.sh
```

Use a new date for a fresh evidence set. Add `--keep` to either Python drill, or `KEEP=1` to the runbook, if you want to inspect the containers before cleanup.

The drills create and remove disposable Docker objects with explicit `failover-` names. Do not reuse those names for anything you care about. The PostgreSQL drill removes its own volumes during cleanup.

To recapture the terminal playback with a fresh reproduction bundle, run:

```bash
python scripts/capture_failover_terminal_evidence.py --date 2026-12-27
```

## What to look for in the artifacts

- `evidence/postgres-failover-probes-2026-12-26.csv` — one row per write attempt: status, latency, chosen host, probe sequence, write LSN and error.
- `evidence/postgres-read-probes-2026-12-26.csv` — one row per replica read: recovery state, newest visible write and whether it was stale compared with the write log.
- `evidence/postgres-failover-drill-2026-12-26.json` — event timeline, configuration, measurement model, metrics and lost write sequences.
- `evidence/lb-failover-probes-2026-12-26.csv` — one row per HTTP probe: status, latency, backend body and error.
- `evidence/lb-failover-drill-2026-12-26.json` — HAProxy/nginx versions, health-check settings, events and derived metrics.
- `artifacts/postgres-failover-timeline-2026-12-26.svg` — desktop visualization generated from the PostgreSQL probe data.
- `artifacts/postgres-failover-timeline-mobile-2026-12-26.svg` — narrow-layout variant of the same visualization.
- `artifacts/postgres-consistency-evidence-2026-12-26.svg` — committed writes versus replica visibility, with the lost probe sequences ringed.
- `artifacts/lb-backend-transition-2026-12-26.svg` — lane view of every HTTP probe row across active, backup, error and failback states.
- `artifacts/failover-terminal-run-2026-12-27.mp4` — terminal playback of the reproduction drills and contract tests, rendered from timestamped stdout.
- `evidence/failover-terminal-capture-2026-12-27.json` — exact command timings, exit codes, output hash and ffprobe metadata behind the terminal playback.
- `evidence/*2026-12-27*` — independent reproduction bundle referenced by the terminal capture.

## Built-in negative checks

The harness is designed to fail when the interesting behavior disappears. The replication partition must produce at least one lost committed probe row; the read probe must observe a stale row before promotion; and the load-balancer probe must see both backends plus at least one user-visible error. The suite also executes the copied `postgres/replication-lag.sql` example against PostgreSQL 15 so a broken SQL drift cannot pass silently. To discriminate the artifact tests, remove the error rows from a copy of the write CSV, mark every read as non-stale, delete the `backend-b` rows from the HTTP CSV, or rename a column in the SQL example — each mutation should fail a different contract test.

## Limits of the laboratory

This is a portable failure laboratory, not a production benchmark. Docker Desktop networking, the controlled promotion delay, the 4-second probe timeout and the small write volume all shape the measurements. Rerun it in your own environment before using the numbers as a release gate.

The PostgreSQL rejoin is rebuilt with `pg_basebackup` because it is simple and portable. A production runbook may use `pg_rewind`, a replication manager, or a full provisioning flow instead. Test that real path; do not assume this drill proves it.

LitmusChaos is included only as an optional fault-injection trigger. Chaos engineering is a broader discipline; the executable contract here is failover evidence.

## Canonical measurement environment

The checked-in artifacts were generated on Windows with Docker 29.10.1, Python 3.15.2, PostgreSQL 15.20, HAProxy 3.0.33 and nginx 1.27.5. Timings will vary. The artifact contract checks the shape of the evidence, not exact millisecond values.

## Related

- Guide: <https://qapractices.com/documentation/failover-testing-guide/>
- Guía en español: <https://qapractices.com/es/documentation/failover-testing-guide/>

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After writing, the script prints a comparison of the fresh run against the canonical evidence (byte equality where the artifact is deterministic, key fields where it is measurement data). Rewriting the canonical evidence is a maintenance operation and requires the explicit `--write-canonical` flag.
