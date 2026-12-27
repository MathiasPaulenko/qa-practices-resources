# Playwright Testing Tutorial — Runnable Companion

Runnable companion for [Playwright Tutorial: Learn by Breaking Real Test Scenarios](https://qapractices.com/documentation/playwright-testing-tutorial/) on QAPractices. Every spec here is byte-verbatim the code in the tutorial — copy a block from the page and it runs.

## Contents

| File | Matches tutorial section |
|---|---|
| `playwright.config.ts` | Setup — three browser projects, `baseURL` pointing at the live playground, trace on first retry |
| `tests/sign-in-flow.spec.ts` | Your first test — wrong-password rejection and the full MFA journey against the seeded sign-in scenario |
| `tests/locators.spec.ts` | Locators — the mutating id, the dead cached id, the chameleon text, the shuffled zebra, and the strict-mode violation |
| `tests/auto-waiting.spec.ts` | Auto-waiting — the click that waits out the entrance animation on its own, plus the force-click negative proof |
| `tests/network.spec.ts` | Network — `waitForResponse` with the service-worker first-load dance, `page.route` mocking, and the `serviceWorkers: 'block'` fix |
| `.github/workflows/playwright.yml` | CI — browser install, sharding, report artifact |

## Usage

```bash
npm install
npx playwright install
npx playwright test
```

The specs run against the live practice scenarios at `https://qapractices.com/playground` — no local server, no seeding, no account. Every scenario URL carries `?seed=42`, so the OTP, the mutated ids and the list order are identical on every run, locally and in CI.

Verified green: 12/12 per browser — Chromium, Firefox and WebKit — against production.
