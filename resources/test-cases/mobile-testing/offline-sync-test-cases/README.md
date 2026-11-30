# Offline Sync Test Cases

Companion lab for [Offline Sync Test Cases: Queue and Conflicts](https://qapractices.com/test-cases/offline-sync-test-cases/).

This fixture models an offline-first client mutation queue in SQLite. It is intentionally small: the point is to make replay order, idempotency, conflict detection and partial sync behavior deterministic enough to test without a device farm or a network emulator.

## What it covers

- offline writes surviving an app restart
- FIFO replay after reconnection
- idempotent handling of duplicate retries
- conflict detection when the server version advances offline
- transient failure and retry without reordering
- partial-batch behavior after the first failed mutation
- payload-size rejection before queueing
- expired-token behavior that preserves queued mutations
- clock skew not deciding write order
- two-device conflicts never overwriting silently

## Requirements

- Python 3.12+ (verified locally with Python 3.15.2)
- pytest 9.2.0

Install dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run the executable cases:

```bash
pytest tests/ -q
```

The test names map directly to the `TC-SYNC-*` cases in the article. The fixture uses only the Python standard library at runtime; pytest is the only test dependency.

## Contract used by the tests

| Item | Value |
|---|---|
| Durable queue | SQLite table, FIFO order |
| Idempotency | unique client-generated operation key |
| Conflict rule | server version must match the client base version |
| Transient failure | stops the batch to preserve ordering |
| Token expiry | leaves pending mutations in the queue |
| Payload budget | 2,048 bytes by default |

This lab does not replace device-level testing. Use it to pin the sync contract, then validate radio state, app kill and platform background execution on real Android and iOS devices.
