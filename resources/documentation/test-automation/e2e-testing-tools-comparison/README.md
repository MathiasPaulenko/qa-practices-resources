# Selenium vs Cypress vs Playwright — reproducible CI benchmark

Runnable companion for the QA Practices guide
[Selenium vs Cypress vs Playwright: 2026 CI Benchmark](https://qapractices.com/documentation/e2e-testing-tools-comparison).

Instead of comparing feature tables, this repository runs the **same three seeded scenarios** against the
production [QA Practices playground](https://qapractices.com/playground) with all three tools and measures
wall-clock time, per-scenario duration, parallel speedup and debugging artifacts.

## Pinned versions

| Tool | Version | Binding |
|---|---|---|
| Playwright | 1.66.1 | `@playwright/test` (JavaScript) |
| Cypress | 16.7.0 | `cypress` (JavaScript) |
| Selenium | 4.55.0 | `selenium-webdriver` (JavaScript) |

JavaScript bindings in all three, zero retries, headless Chrome — the point is to compare runners, not languages.

## Scenarios under test

All scenarios hit the seeded production playground, so anyone can reproduce the numbers:

| Scenario | Playground area | What it exercises |
|---|---|---|
| `checkout` | ecommerce-flow / catalog-cart | Multi-step form, iframe payment fields, coupon `QAP-FFEC`, rejected card `4000 0000 0000 0002` then valid `4242 4242 4242 4242`, order `ORD-C9670970` |
| `flaky-timing` | flaky timing scenario | Delayed rendering, race-sensitive assertions, waiting strategy |
| `network` | rest-crud | Network interception / API-driven UI states |

Two extra specs are **capability checks**, not timed: `iframes` (nested iframe interaction) and
`network-interception` (response mocking). Their results land in `capability-matrix.json`.

## Running it

```bash
npm ci

# Smoke: one repetition, one worker (~4 minutes)
npm run bench:quick

# Full benchmark: 3 repetitions x 1 and 4 workers per tool
npm run bench

# Capability matrix only (fast)
npm run test:iframes

# Debug-artifact measurement (separate, because tracing/video changes runtime cost)
node bench/measure-artifacts.mjs

# Render the SVG charts from benchmark-summary.json
npm run charts

# Per-spec execution windows at 1 vs 4 workers (one instrumented pass per tool, ~6 minutes)
npm run timeline

# Render the timeline and per-scenario evidence charts
npm run charts:evidence
```

The canonical measured run is committed in `results/` (`benchmark-summary.json` and `.csv`,
`capability-matrix.json`, `artifact-summary.json`, plus raw stdout/stderr in `results/raw/`).
Reproductions write to `results/local/` (gitignored) so they never overwrite the evidence:

- `benchmark-summary.json` / `.csv` — per-run and aggregated medians, p95, speedup, environment.
- `capability-matrix.json` — pass/fail per capability per tool.
- `artifact-summary.json` — what each runner produces for debugging a passing run, in bytes.
- `spec-timeline.json` — per-spec start/end windows of one instrumented 1-worker and 4-worker pass
  per tool, the input of the overlap timeline chart.
- `raw/` — untouched stdout/stderr of every run, so the numbers can be audited.

## What the harness measures (and what it does not)

- `wallClockMs` — external process time, end to end. This is the number that matters for CI cost.
- `runnerDurationMs` — the tool-reported suite span.
- `medianRunnerOverheadMs` — wall-clock minus runner duration: runner startup, browser launch and teardown.
- `medianScenarioMs` — median of individual test durations per scenario.

It does **not** measure authoring experience, migration cost or flake rates over weeks — those need a real
project, and the guide says so explicitly.

## Reproduction notes

- The playground is a live production site. Scenarios use seeded, deterministic data, but network latency
  still varies; that is why the benchmark uses repetitions and medians rather than single runs.
- Cypress rewrites `window.parent` in same-origin iframes when `modifyObstructiveCode` is enabled (the
  default), which breaks the playground payment iframes. The config disables it — see
  `cypress.config.mjs`. This is exactly the kind of finding the benchmark exists to surface.
- Cypress 16.7 parallelizes with the `--workers` CLI flag; no Cloud account is required.
- Generated spec copies live in `tests/*/bench-generated/` during a run and are cleaned up afterwards.
