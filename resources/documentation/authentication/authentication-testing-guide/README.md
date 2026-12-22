# Authentication Testing Guide — Companion Scripts

Companion scripts for the [Authentication Testing Guide](https://qapractices.com/documentation/authentication-testing-guide/) on QAPractices.com.

## Scripts

| Script | Language | What it does |
| --- | --- | --- |
| `scripts/login-flow.spec.ts` | TypeScript | Playwright spec covering the happy path, the user-enumeration check (same error for wrong password vs. unknown user), and server-side logout invalidation. |
| `scripts/session-timing-probe.py` | Python 3.10+ | Measures median login response times for a valid user with a wrong password vs. an unknown user. Flags timing differences above 50 ms. |
| `scripts/test-data.json` | JSON | Shared test users used by the Playwright spec. |

## Requirements

- Python 3.10+ with `pip install requests==2.32.3`
- Node 20+, `@playwright/test` 1.55

## Usage

```bash
# 1. Run the Playwright login spec (staging only, seeded test users)
export BASE_URL=https://staging.example.com
npx playwright test scripts/login-flow.spec.ts

# 2. Probe the login endpoint for timing leaks
python scripts/session-timing-probe.py https://staging.example.com/api/login
```

Only run these scripts against environments you own or are authorized to test.
