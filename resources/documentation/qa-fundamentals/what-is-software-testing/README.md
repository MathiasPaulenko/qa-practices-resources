# What Is Software Testing? — Runnable First Test

Runnable companion for [What Is Software Testing? Run Your First Test](https://qapractices.com/documentation/what-is-software-testing/) on QAPractices.

## Contents

| File | Purpose |
|---|---|
| `package.json` | Pins `@playwright/test` 1.61.1 and the test script |
| `playwright.config.ts` | Chromium-only config targeting the published playground |
| `tests/first-test.spec.ts` | Automates the malformed-email, weak-password, duplicate-registration and pending-to-active login checks from the guide |

## Usage

```bash
npm install
npx playwright install chromium
npm test
```

The spec runs against `https://qapractices.com/playground/auth/registration?seed=42`; no local server is needed. The seed makes the existing-usernames catalog and the first confirmation token deterministic.
