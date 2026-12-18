# Production Deployment Checklist — Companion

Companion file for the [Production Deployment Checklist: 70 Verified Checks](https://qapractices.com/checklists/production-deployment-testing-checklist) resource.

The 70 deployment checks ship as one importable CSV so a release manager can drop them into a spreadsheet, a test-management tool or a runbook ticket without retyping. The CSV mirrors the published checklist exactly — same items, same order, same risk levels.

## Files

| File | Contents |
|---|---|
| `checklist-items.csv` | All 70 checklist items across 9 areas (Pre-Deployment Verification, Infrastructure and Configuration Readiness, Database Migration, Health Checks and Graceful Shutdown, Rollback Readiness, Monitoring and Alerting Readiness, Security and Performance Verification, Cutover Smoke Tests, Sign-off and Go/No-Go) with a risk level per item |
| `scripts/check-env-vars.sh` | Pre-deploy gate: every variable required by your `.env.example` (or an explicit list) exists in the target environment — the executable version of the environment-variables item |
| `scripts/post-deploy-smoke-test.py` | Cutover smoke test: the health endpoint answers 200 and reports the exact deployed version — catches the old artifact still serving |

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

Requirements: bash 5+ for the gate; Python 3.10+ for the smoke test — standard library only, no pip install needed in the deploy container. Both exit non-zero on failure so they plug straight into a pipeline gate. The smoke test expects a `/health` endpoint answering JSON with a `version` field (and optionally `environment`) — if yours is shaped differently, treat the script as the pattern to adapt, which is what the checklist item actually asks for.

Site resource: [qapractices.com/checklists/production-deployment-testing-checklist](https://qapractices.com/checklists/production-deployment-testing-checklist)
