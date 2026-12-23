# Post-Deployment Verification Checklist — Companion

Runnable companion for the [Post-Deployment Verification Checklist](https://qapractices.com/checklists/post-deployment-verification-checklist) resource.

The executable files cover the parts of the first two hours that can be verified honestly from a terminal: release health, a release-specific smoke endpoint, a minimal Playwright pass and the importable checklist itself. Everything is driven by environment variables, so nothing points at a hardcoded production host.

## Files

| File | Contents |
|---|---|
| `checklist-items.csv` | The 68 checklist items with area and risk, ready to import into a ticket or spreadsheet |
| `health-check.sh` | curl + Node check that `/health` returns 200, `status` is `healthy` and required components report `up` |
| `smoke-test.js` | k6 smoke test (5 VUs, 30s) against one release-critical path, with p95 latency and error-rate thresholds |
| `post-deployment-verification.spec.ts` | Playwright starter spec for release identity and one critical route |
| `package.json` | Local `@playwright/test` dependency and npm script for the starter spec |
| `mock-health-server.mjs` | Deterministic local health server used to test `health-check.sh` |
| `verify-health-check.sh` | Runs the healthy and cache-down cases and diffs their output against the versioned transcripts |
| `evidence/health-check-pass.txt` | Expected PASS output for the healthy mock response |
| `evidence/health-check-fail.txt` | Expected FAIL output when `cache` reports `down` |
| `evidence/health-check-transcript.txt` | Combined PASS/FAIL transcript shown in the site resource |

## Usage

- `BASE_URL=https://api.yourdomain.com ./health-check.sh` — run right after deploy; exits non-zero on a non-200 response, missing `healthy` status or any required component not `up`.
- `k6 run -e BASE_URL=https://api.yourdomain.com -e SMOKE_PATH=/health smoke-test.js` — short load pass against the path the release touched; fails if p95 exceeds 500 ms or errors exceed 1%.
- `npm install` — installs the local `@playwright/test` dependency once, before running the spec.
- `npx playwright install chromium` — downloads the browser once on a machine that does not already have it.
- `BASE_URL=https://app.yourdomain.com EXPECTED_VERSION=2026.12.23 CRITICAL_PATH=/checkout npx playwright test post-deployment-verification.spec.ts --reporter=list` — checks release identity and the critical route.
- On Windows git-bash/MSYS, prefix the spec and k6 commands with `MSYS_NO_PATHCONV=1` — the shell rewrites values like `CRITICAL_PATH=/checkout` or `SMOKE_PATH=/health` into Windows paths; the spec then fails with a cryptic `ERR_FILE_NOT_FOUND` and k6 exits 99 after a wall of invalid-URL warnings that never mention the real cause.
- `./verify-health-check.sh` — replays the local healthy and cache-down cases and compares the output byte for byte with the versioned evidence.
- Import `checklist-items.csv` into the release ticket before the deploy, then mark items off during the window instead of rebuilding the list by hand.

The k6 thresholds are starting points, not universal rollback criteria. Write the release-specific rollback table before deploy, as section 9 of the checklist requires.

Site resource: [qapractices.com/checklists/post-deployment-verification-checklist](https://qapractices.com/checklists/post-deployment-verification-checklist)
