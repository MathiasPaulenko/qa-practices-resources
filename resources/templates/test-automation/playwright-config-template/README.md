# Playwright Configuration Template — Companion

Standalone files for the [Playwright Configuration Template](https://qapractices.com/templates/playwright-config-template/) on QAPractices.

## Contents

- `playwright.config.ts` — commented `defineConfig` (Playwright 1.49+) organized by decision: parallelism, retries/timeouts, reporters, shared `use` block, projects, `webServer`.
- `.github/workflows/playwright.yml` — GitHub Actions workflow with 4-way sharding, `--with-deps` browser install, and artifact upload for the HTML report.
- `.env.example` — the env vars the config reads (`CI`, `BASE_URL`).

## How to use

1. Copy all three files; adjust `testDir`, `baseURL`, and the `webServer` command.
2. Start with Chromium + one extra project — grow the matrix deliberately.
3. Keep `retries: process.env.CI ? 2 : 0` — retrying locally hides real bugs.
