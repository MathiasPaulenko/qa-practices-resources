# Login Test Cases — Companion

Companion files for [Login Page Test Cases You Can Actually Verify](https://qapractices.com/test-cases/login-test-cases).

## Files

| File | Contents |
|---|---|
| `login-test-cases.csv` | 25-case matrix with pass/fail evidence, execution environment and priority |
| `test-data.json` | Playground users, edge inputs and SQLi/XSS payloads |
| `tests/remember-me-evidence.spec.ts` | Principal Playwright spec for valid login, remember-me storage, logout and visible error parity |
| `tests/login-session-evidence.spec.ts` | Playwright evidence for Enter submission, normalization, expiry recovery and revocation |
| `evidence/playwright-output.txt` | Captured output from the 7/7 verification run |

## Usage

```bash
npm install
npx playwright install chromium
npm test
```

The suite runs against the live QAPractices playground. The 2026-12-17 verification run passed 7/7 tests with Playwright 1.61.1. Backend-only cases in the CSV are intentionally marked `backend-required`; the static playground does not prove lockout, CSRF, SQL injection, cookie flags or redirect validation for your application.

Site resource: [qapractices.com/test-cases/login-test-cases](https://qapractices.com/test-cases/login-test-cases)
