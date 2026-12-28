# Browser Back Button and History Test Cases — Runnable Companion

Executable companion for [Browser Back Button Test Cases With a Live BFCache Lab](https://qapractices.com/test-cases/browser-back-button-history-test-cases/).

The companion has three pieces:

1. `fixture/server.mjs` — a dependency-free TaskFlow-like SPA fixture with dashboard filters, board/task navigation, a query-string modal, hash tabs, a PRG settings form, login/logout, a 301 legacy route, a 404 document and an external-host link.
2. `tests/history-contract.spec.ts` — 13 Playwright 1.66.1 tests covering the functional Back/Forward contract.
3. `tests/capture-*.mjs` — evidence capture against the live QAPractices playground, including the unsupported BFCache probe.

## Run the contract tests

```bash
npm install
npm test
```

`playwright.config.ts` starts the fixture automatically on `http://localhost:4173`. The recorded run in `evidence/playwright-output.txt` passed 13/13 tests with Chromium 161.0.8219.4.

Useful fixture controls:

- `POST /__reset` resets the save counter.
- `GET /__state` exposes fixture-side counters such as `settingsSaves`.
- `/__mode/correct` and `/__mode/broken` switch the correct/broken router and login behaviors.
- `/__cache/no-store` and `/__cache/unsafe` switch the cache header mode for authenticated HTML.

## Matrix downloads

`matrix-source.json` is the single source. Regenerate the public artifacts with:

```bash
npm run matrix
```

It writes:

- `browser-back-button-history-test-cases.json`
- `browser-back-button-history-test-cases.csv`
- `generated/test-case-tables.en.md`

The English markdown tables in the QAPractices resource are generated from the same 20 rows; the Spanish resource translates them row by row without changing IDs, test data or expected outcomes.

## Playground evidence

```bash
npm run capture:playground
```

This probes the deterministic scenarios with seed `42` and writes `evidence/playground-spa-redirect-evidence.json`:

- `/playground/edge-cases/spa-navigation?seed=42` — client-side navigation keeps the boot id and memory counter behavior distinct from a full reload.
- `/playground/edge-cases/redirect-chain?seed=42` — a four-step `assign` chain goes back to `step=3`; the `replace` chain skips the chain and returns to the sentinel page.

Run-specific `spaJump` and `navboot` identifiers are normalized in the JSON so repeated seed-42 captures can be compared byte for byte; the counters and boot-comparison booleans carry the oracle.

## BFCache probe — unsupported by design

```bash
npm run capture:bfcache
```

This script runs three probes against `/playground/browser-state/history-restoration/`:

1. stock Playwright launch;
2. custom Chrome launch that removes Playwright's BFCache-disabling switches;
3. the same custom launch with the playground's real `unload` veto armed.

The measured Chrome 159 run is in `evidence/bfcache-probe-evidence.json`. Stock Playwright reloaded the document (`persisted=false`, second `load`, timer jump `0`). The custom probe restored it (`persisted=true`, form restored, no second `load`, timer jump about `1232 ms`). With the unload veto armed, Chrome 159 still reported `unloadFired=false` and restored the page.

This is deliberately called an **unsupported probe**, not a regression test. Playwright disables BFCache by default and documents BFCache restoration testing as unsupported because restoration does not emit the navigation lifecycle its `Page` object relies on. Use the probe to learn browser physics; do not copy it into CI as a stability contract.

The optimized capture is `evidence/bfcache-restoration-chrome-159.mp4` (h264, 1214×720, about 7.3 seconds). It needs `ffmpeg` on `PATH` when the capture script is re-run.

## Discriminable negative controls

```bash
npm run measure:negative-controls
npm run validate:negative-controls
```

The measurement copies the companion into a fresh temporary directory, runs the full 13-test suite there and inverts one guard at a time without touching the working tree. It writes `evidence/negative-control-matrix.json` and `.csv` only when the measured failures match the oracle.

Measured with Chromium 161.0.8219.4:

- baseline: 13/13 passed;
- `popstate` guard inverted: 10/13 passed, with TC-001, TC-002 and TC-006 failing;
- login redirect guard inverted: 11/13 passed, with TC-010 and TC-011 failing.

The TC-002 failure is real full-suite behavior: the inversion removes correct-mode `popstate` rendering as well as fixing the broken-mode negative control. That is why the matrix measures the whole suite instead of only the two control cases.

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After writing, the script prints a comparison of the fresh run against the canonical evidence. Rewriting the canonical evidence is a maintenance operation: set `EVIDENCE_WRITE_CANONICAL=1` for Playwright specs, or pass `--write-canonical` to the standalone scripts.
