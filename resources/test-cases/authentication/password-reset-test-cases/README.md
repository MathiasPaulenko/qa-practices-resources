# Password Reset Test Cases — Companion

Companion files for [Password Reset Test Cases You Can Actually Run](https://qapractices.com/test-cases/password-reset-test-cases).

## Files

| File | Contents |
|---|---|
| `password-reset-test-cases.csv` | Importable 24-case matrix with preconditions, data, steps, expected oracle, execution label and priority |
| `password-reset-test-cases.json` | Machine-readable version of the same matrix |
| `generate_matrix.py` | Rebuilds both matrix artifacts from the canonical row data |
| `playwright/password-reset-evidence.spec.ts` | Nine Playwright checks against the live seeded password-reset playground |
| `tests/mock_reset_server.py` | Deterministic secure/vulnerable local backend fixture |
| `tests/test_reset_request.py` | Enumeration parity, malformed input, host header, returnTo, delivery failure, SSO and email-content contracts |
| `tests/test_reset_confirm.py` | Valid completion, confirmation mismatch, old/new password, session/API-token invalidation and MFA contracts |
| `tests/test_token_security.py` | Replay, superseded tokens, tampering/binding, guessing throttle, Referrer-Policy, portability and entropy contracts |
| `tests/test_password_policy.py` | Weak-password and current/recent-password reuse contracts |
| `tests/test_rate_limiting.py` | Reset-request rate-limit contract |
| `tests/test_audit_log.py` | Audit lifecycle and secret-redaction contracts |
| `tests/capture_reset_evidence.py` | One-time capture for timing measurements and hostile-host evidence |
| `tests/capture_reset_browser_evidence.py` | Records the seeded browser lifecycle as mp4 plus keyframe composite and writes a timestamped capture manifest |
| `tests/generate_reset_timing_chart.py` | Rebuilds the timing SVG byte-identically from the versioned JSON measurements |
| `tests/generate_negative_control_matrix.py` | Rebuilds the secure/vulnerable matrix JSON and SVG byte-identically from versioned pytest evidence |
| `tests/capture_reset_session_invalidation_evidence.py` | Captures frame-level evidence that an existing session survives completion briefly and is invalidated on the next interaction |
| `postman/password-reset-test-cases.postman_collection.json` | Runnable 12-request contract collection for the local mock |
| `evidence/reset-lifecycle-seed-42.mp4` | Recorded seeded browser lifecycle: weak-password rejection, valid completion, replay rejection and credential transition |
| `evidence/reset-lifecycle-keyframes-seed-42.webp` | Six real frames of that capture as a static fallback |
| `evidence/reset-session-invalidation-keyframes-seed-42.webp` | Three real frames of reset-driven session invalidation |
| `evidence/negative-control-matrix.svg` / `.json` | Visual and machine-readable secure/vulnerable control matrix |
| `evidence/` | Captured Playwright, pytest, Newman, timing, hostile-host, browser-lifecycle and session-invalidation outputs |

## Playwright evidence

```bash
npm install
npx playwright install chromium
npm test
```

The suite runs against `https://qapractices.com/playground/auth/password-reset?seed=42`. The 2026-12-24 verification run passed 9/9 tests with Playwright 1.61.1; the captured output is in `evidence/playwright-output.txt` and the small run summary is in `evidence/playwright-evidence.json`.

The playground proves the browser-visible lifecycle: seeded token issuance, valid completion, single-use consumption, expiry after aging, superseded tokens, weak/current-password rejection, old-password death, no auto-login and session invalidation on interaction. It does not prove your backend's email delivery, Host-header handling, audit pipeline or rate limiting.

## Recorded browser lifecycle

```bash
python tests/capture_reset_browser_evidence.py
```

The capture script records the real seeded flow against production with Python Playwright and encodes it with ffmpeg. The canonical mp4, keyframe composite and manifest land in `evidence/`; when a `qa-practices-web` checkout is beside this repository, the script also copies them byte-identically into the site assets. Set `QAP_WEB_ROOT` to use a different web checkout. Without any web checkout, the companion capture still completes. Install the optional browser dependency with `python -m pip install playwright` and `python -m playwright install chromium` before running it.

The 2026-12-24 capture used Python Playwright 1.65.3 and ffmpeg 9.1. It produced a 10.13-second mp4 (680x748, h264 baseline, 152 frames), a six-frame WebP composite and `evidence/reset-lifecycle-seed-42.json`. The manifest stores the DOM state after each action, output hashes and the raw recording digest. It covers TC-005, TC-007, TC-012 and TC-016: weak-password rejection without token consumption, valid completion without auto-login, replay rejection and the old/new credential transition.

## Recorded session invalidation

```bash
python tests/capture_reset_session_invalidation_evidence.py
```

The script captures three real browser frames against production instead of recording a second video: an existing session before reset, the same session still active immediately after completion, and `invalidated` after the next workspace sync. That discrete transition is the TC-017 oracle. The canonical WebP composite and manifest land in `evidence/` and are copied byte-identically into a sibling or configured `qa-practices-web` checkout when one exists.

The 2026-12-24 capture produced a 1020x388 WebP composite and `evidence/reset-session-invalidation-seed-42.json`. The manifest stores timestamps, DOM state after each action, frame hashes and the exact crop/label transformation.

## Backend contract harness

```bash
cd tests
python -m pip install -r requirements.txt
python -m pytest -q
```

The default run starts the embedded secure mock. The 2026-12-24 run passed 24/24 checks with pytest 8.3 + httpx 0.28; output and oracle summaries are versioned in `evidence/backend-evidence-output.txt` and `evidence/backend-evidence.json`.

The negative control matters as much as the pass run:

```bash
cd tests
AUTH_MOCK_MODE=vulnerable python -m pytest -q
```

In vulnerable mode the 2026-12-24 run produced 13 expected failures and 11 passes. The failures discriminate real controls: enumeration timing splits, hostile host headers poison links, replay succeeds, token guessing is not throttled, old backend artifacts survive, Referrer-Policy disappears and audit entries leak secrets. The passing rows are either policy-independent behavior or fixture paths that are not part of the negative-control oracle.

`tests/generate_negative_control_matrix.py` rebuilds `evidence/negative-control-matrix.json` and `evidence/negative-control-matrix.svg` byte-identically from the two versioned pytest evidence files plus the vulnerable terminal output. The JSON preserves every oracle, secure observation, vulnerable result and first assertion signal; the SVG turns that into a 24-row visual matrix.

To adapt the harness to a staging service, set `RESET_BASE_URL` and review the constants at the top of `tests/conftest.py` for account emails and passwords. The harness assumes JSON endpoints shaped like `/auth/reset-request`, `/auth/reset-confirm`, `/auth/login` plus a test-only mailbox/audit adapter. If your service uses different names, change the helper functions rather than weakening the assertions.

## Postman/Newman evidence

Start the local mock in one terminal:

```bash
python tests/mock_reset_server.py
```

Then run the collection:

```bash
npx newman run postman/password-reset-test-cases.postman_collection.json --color off
```

The 2026-12-24 run executed 12 requests and 12 assertions with Newman 6.2.3, all passing. The output is versioned in `evidence/postman-output.txt` and summarized in `evidence/postman-evidence.json`.

## Evidence regeneration

`tests/capture_reset_evidence.py` was run once against the embedded mock and its measurements are versioned in:

- `evidence/reset-timing-data.json` — 20 alternating registered/unknown reset-request timings in secure and vulnerable modes.
- `evidence/host-header-evidence.json` — the hostile Host/X-Forwarded-Host request and the reset link generated in each mode.

`tests/generate_reset_timing_chart.py` rebuilds `evidence/enumeration-timing.svg` byte-identically from the versioned timing JSON. Do not re-measure just to verify the chart; regeneration is the reproducibility check. In the captured run the secure medians were 26.01 ms registered versus 25.93 ms unknown, while the vulnerable medians split to 41.16 ms versus 1.90 ms.

## Execution labels

The matrix does not pretend that every row is browser-automatable:

- `playground-verified`: core behavior is executable in the live seeded playground.
- `backend-contract`: server-owned oracle, demonstrated against the included mock contract.
- `manual-interception`: browser proxy/tag inspection is needed for complete verification.
- `manual-ux`: human browser, password-manager or assistive-technology verification is required.

Site resource: [qapractices.com/test-cases/password-reset-test-cases](https://qapractices.com/test-cases/password-reset-test-cases)

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After the run, the output includes a comparison of the fresh capture against the canonical evidence (key fields for measurement data, byte equality for deterministic artifacts). Rewriting the canonical evidence is a maintenance operation: pass `--write-canonical` to pytest (scripts accept the same flag directly).
