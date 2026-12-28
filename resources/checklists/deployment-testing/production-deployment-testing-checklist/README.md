# Production Deployment Checklist — Companion

Companion file for the [Production Deployment Checklist: 70 Verified Checks](https://qapractices.com/checklists/production-deployment-testing-checklist) resource.

The 70 deployment checks ship as one importable CSV so a release manager can drop them into a spreadsheet, a test-management tool or a runbook ticket without retyping. The CSV mirrors the published checklist exactly — same items, same order, same risk levels. The repository also carries the measurement harnesses and raw data behind the two evidence charts embedded in the article: a production latency baseline and a real SIGTERM drain trace.

## Files

| File | Contents |
|---|---|
| `checklist-items.csv` | All 70 checklist items across 9 areas (Pre-Deployment Verification, Infrastructure and Configuration Readiness, Database Migration, Health Checks and Graceful Shutdown, Rollback Readiness, Monitoring and Alerting Readiness, Security and Performance Verification, Cutover Smoke Tests, Sign-off and Go/No-Go) with a risk level per item |
| `scripts/check-env-vars.sh` | Pre-deploy gate: every variable required by your `.env.example` (or an explicit list) exists in the target environment — the executable version of the environment-variables item |
| `scripts/post-deploy-smoke-test.py` | Cutover smoke test: the health endpoint answers 200 and reports the exact deployed version — catches the old artifact still serving |
| `scripts/capture-performance-baseline.py` | curl-based baseline capture: writes raw per-request timings to CSV and a fixed-methodology JSON summary |
| `scripts/graceful-shutdown-evidence.py` | SIGTERM drain harness: starts a threaded HTTP server, sends a real SIGTERM mid-request and validates the drain behavior |
| `scripts/generate-evidence-charts.py` | Deterministic SVG generator for both evidence charts; it only reads the versioned measurement files |
| `run_tests.py` | One-command runner for the regression suite |
| `tests/test_scripts_regression.py` | Pytest regression suite for the smoke-test and environment-variable gates, including their negative cases |
| `evidence/performance-baseline-qapractices.csv` | Raw 40-sample latency measurement against the published checklist page |
| `evidence/performance-baseline-qapractices.json` | Capture methodology and percentiles for the latency baseline |
| `evidence/production-performance-baseline.svg` | Generated desktop chart embedded in the article |
| `evidence/production-performance-baseline-mobile.svg` | Narrow-layout variant selected through the article's responsive `picture` embed |
| `evidence/graceful-shutdown-trace.json` | Timestamped client/server event trace captured inside a `python:3.13-slim` container |
| `evidence/graceful-shutdown-trace.svg` | Generated SIGTERM timeline embedded in the article |
| `evidence/graceful-shutdown-trace-mobile.svg` | Narrow-layout variant selected through the article's responsive `picture` embed |

## Usage

- Import `checklist-items.csv` as tasks (Jira, TestRail, a spreadsheet) and sort by `area` — run the areas in order.
- Filter by `risk` and treat every `High` as a hard gate: no High item unchecked, no deploy.
- Scale depth to blast radius: a config-only release can skip load testing, never rollback capability or smoke tests.

## Verification scripts

Both scripts take their target as a parameter — there is nothing hardcoded to a specific stack, so run them against your own hosts.

```bash
# Before the deploy: every variable the app expects is actually set.
# Reads .env.example by default, or pass explicit names.
./scripts/check-env-vars.sh path/to/.env.example
./scripts/check-env-vars.sh DATABASE_URL JWT_SECRET S3_BUCKET

# After the cutover: health is 200 AND the serving version is the one you deployed.
python scripts/post-deploy-smoke-test.py https://your-app.example.com 2.4.1 --environment production
```

Requirements: bash 5+ for the gate; Python 3.10+ for the Python scripts; curl for the baseline capture. The Python scripts use the standard library only, so no pip install is needed in the deploy container. The verification scripts exit non-zero on failure so they plug straight into a pipeline gate. The smoke test expects a `/health` endpoint answering JSON with a `version` field (and optionally `environment`) — if yours is shaped differently, treat the script as the pattern to adapt, which is what the checklist item actually asks for.

## Regression suite

`tests/test_scripts_regression.py` versions the negative cases behind the verification scripts: a green smoke-test control, a stale-version sabotage, an HTTP 500 sabotage, an invalid-JSON sabotage, a green environment-variable control and a missing-variable sabotage. Each smoke-test case starts its own `/health` stub on an ephemeral localhost port and shuts it down; the environment-variable cases execute the real bash gate in a controlled subprocess environment.

Run it from this directory:

```bash
python run_tests.py
```

Requirements: Python 3.10+, pytest 8+ and bash. There is no GitHub Actions workflow dedicated to this companion, so the convention is to run the suite locally before changing or re-verifying these scripts.

The discriminable case is the stale artifact: the green control passes only when `/health` reports exactly version `2.4.1`; when the stub reports `2.4.0`, the smoke script must exit 1. If the script ever accepts any version, the regression suite fails even though the green control still passes.

## Evidence capture

The performance script is a baseline capture, not a load test: 40 sequential compressed GETs with a 200 ms pause. Point it at your own pre-production or production host only when that rate is acceptable.

```bash
python scripts/capture-performance-baseline.py https://your-app.example.com --samples 40
```

The shutdown harness needs Linux/macOS signal semantics. Run it directly there, or from this directory in a Linux container:

```bash
python scripts/graceful-shutdown-evidence.py
# or, with Docker available:
docker run --rm -v "$PWD:/work" -w /work python:3.13-slim python scripts/graceful-shutdown-evidence.py
```

After capturing data, regenerate the charts with:

```bash
python scripts/generate-evidence-charts.py
```

The chart generator is deterministic for the same input files. The measured evidence committed here is a snapshot: the latency baseline includes the author's network path and is not a portable SLA; the shutdown server is a minimal reference implementation, not a substitute for testing your own service.

## Failure behavior

These harnesses discriminate instead of merely producing reassuring output:

- `capture-performance-baseline.py` exits non-zero if any measured sample returns non-200.
- `graceful-shutdown-evidence.py` exits non-zero if the in-flight request does not finish with 200, if a new health probe still succeeds after SIGTERM, if the process exits before draining, or if the exit code is not 0.
- `python scripts/graceful-shutdown-evidence.py --delay 0.1` is the quick sabotage check: the request finishes before SIGTERM, so the harness fails because the drain path was never exercised.

Site resource: [qapractices.com/checklists/production-deployment-testing-checklist](https://qapractices.com/checklists/production-deployment-testing-checklist)

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After writing, the script prints a comparison of the fresh run against the canonical evidence (byte equality where the artifact is deterministic, key fields where it is measurement data). Rewriting the canonical evidence is a maintenance operation and requires the explicit `--write-canonical` flag.
