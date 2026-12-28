# Login Test Cases — Companion

Companion files for [25 Login Page Test Cases You Can Actually Verify](https://qapractices.com/test-cases/login-test-cases).

## Files

| File | Contents |
|---|---|
| `login-test-cases.csv` | 25-case importable matrix with preconditions, steps, pass/fail evidence, execution environment and priority |
| `login-test-cases.json` | Machine-readable version of the same 25-case matrix |
| `test-data.json` | Playground users, edge inputs and SQLi/XSS payloads |
| `tests/remember-me-evidence.spec.ts` | Principal Playwright spec for valid login, remember-me storage, logout and visible error parity |
| `tests/login-session-evidence.spec.ts` | Playwright evidence for Enter submission, normalization, expiry recovery and revocation |
| `backend/test_login_contract.py` | pytest + httpx contract checks for enumeration parity, throttling, session rotation and external redirects |
| `backend/mock_auth_server.py` | Secure/vulnerable local fixture used to exercise the backend contract without a real application |
| `evidence/playwright-output.txt` | Captured output from the 7/7 Playwright verification run |
| `evidence/backend-evidence-output.txt` | Captured output from the 4/4 backend contract run |
| `evidence/backend-evidence.json` | Stable pass/fail oracle summary for the backend contract run |
| `backend/capture_timing_evidence.py` | One-time measurement capture for the timing charts: per-attempt enumeration samples and throttling status sequences in both fixture modes |
| `backend/generate_timing_charts.py` | Rebuilds the evidence SVGs byte-identically from the versioned measurements — regenerate, never re-measure, when verifying |
| `evidence/backend-timing-data.json` | Versioned raw measurements behind the timing charts |
| `evidence/enumeration-timing.svg` | Strip plot of per-attempt authentication timing in secure versus vulnerable mode |
| `evidence/throttling-ramp.svg` | Status sequence for 15 consecutive wrong passwords plus a correct-password probe in both modes |

## Usage

### Playwright evidence

```bash
npm install
npx playwright install chromium
npm test
```

The suite runs against the live QAPractices playground. The 2026-12-17 verification run passed 7/7 tests with Playwright 1.61.1. Backend-only cases in the CSV are intentionally marked `backend-required`; the static playground does not prove lockout, CSRF, SQL injection, cookie flags or redirect validation for your application.

### Backend contract harness

```bash
cd backend
python -m pip install -r requirements.txt
python -m pytest -q
```

The default run starts the embedded secure mock and passes 4/4 checks with pytest 8.3 + httpx 0.28. To adapt the contract to a real staging login, set `LOGIN_BASE_URL` and, when needed, `LOGIN_PATH`, `PROTECTED_PATH`, `LOGIN_USERNAME_FIELD`, `LOGIN_PASSWORD_FIELD`, `LOGIN_RETURN_TO_FIELD`, `LOGIN_SESSION_COOKIE`, `LOGIN_VALID_USERNAME` and `LOGIN_VALID_PASSWORD`. The harness assumes a JSON login payload; adjust `post_login` if the application uses form encoding.

The negative control is deliberate: run the same tests with `AUTH_MOCK_MODE=vulnerable` and all four checks fail where they should — enumeration differs, throttling never engages, the session identifier is reused and the external `returnTo` is honored. That gives the verifier something real to sabotage instead of a suite that can only pass.

The timing charts are evidence, not live instrumentation: `capture_timing_evidence.py` was run once against the embedded mock and its output is versioned in `evidence/backend-timing-data.json`. `generate_timing_charts.py` turns that JSON into `enumeration-timing.svg` and `throttling-ramp.svg` deterministically — the same input always produces the same bytes, so a verifier can rebuild the charts and compare hashes instead of trusting images. The same SVGs are published byte-identical on the resource page.

Site resource: [qapractices.com/test-cases/login-test-cases](https://qapractices.com/test-cases/login-test-cases)

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After the run, the output includes a comparison of the fresh capture against the canonical evidence (key fields for measurement data, byte equality for deterministic artifacts). Rewriting the canonical evidence is a maintenance operation: pass `--write-canonical` to pytest (scripts accept the same flag directly).
