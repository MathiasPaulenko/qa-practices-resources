# Manual Testing vs Automated Testing: Cost Experiment Companion

Runnable companion for [Manual Testing vs Automated Testing: When Automation Pays](https://qapractices.com/documentation/manual-testing-vs-automated-testing/) on QAPractices.

The examples run against the published seeded registration playground. No local server or test account is needed.

## Contents

| File | Purpose |
|---|---|
| `tests/registration.spec.js` | Three passing Playwright checks: stable success, deterministic server-error hardening and the layout-broken oracle limit |
| `shared/registration.mjs` | Shared seeded input, form filler, submit reader and retry helper |
| `scripts/measure-execution.mjs` | Repeats five manual-paced and ten automated executions, then writes `evidence/execution-measurement.json` |
| `scripts/measure-hardening.mjs` | Compares a naive one-submit path with a bounded server-error retry path |
| `scripts/capture-layout-evidence.mjs` | Proves that the functional check passes in `problem=layout-broken` and captures the visual evidence |
| `scripts/capture-video-evidence.mjs` | Records the moving evidence embedded in the guide: the manual-paced vs automated race and the server-error retry sequence, as mp4 clips plus keyframe composites |
| `data/break-even-inputs.json` | Transparent inputs for the cost curves; measured execution values and clearly labeled assumptions are separated |
| `scripts/render-break-even.mjs` | Regenerates the desktop and mobile break-even SVGs plus `evidence/break-even-scenarios.json` from the JSON inputs |
| `evidence/` | Versioned measurement manifests with seed, viewport, versions, hashes and raw runs |
| `assets/` | Generated visual evidence: the break-even chart, the layout-broken WebP capture, the race and retry mp4 clips with their keyframe composites |

## Usage

```bash
npm install
npx playwright install chromium
npm test
```

Reproduce the measurements:

```bash
npm run measure
npm run measure:hardening
npm run capture:layout
npm run capture:video
npm run render:break-even
```

Every measurement and capture script writes into `runs/<timestamp>/` by default and leaves the versioned canonical evidence untouched. When a script finishes it prints a comparison of the fresh run against the canonical files — medians and key fields for the JSON manifests, byte identity for deterministic artifacts like the SVGs. That comparison is the reproducibility contract: the numbers in the guide are not sacred, they are re-measurable, and drift shows up in the diff. Overwriting the canonical evidence is a maintenance operation that requires the explicit flag `--write-canonical` (for example `node scripts/render-break-even.mjs --write-canonical`) and should only happen when the rerun is meant to become the new published truth.

The capture scripts convert screenshots and recorded video with `ffmpeg`, so they need an `ffmpeg` binary on the system PATH. The measurement and test scripts only need Node.js and the Playwright Chromium browser. The layout capture aborts without writing anything if the layout-broken phenomenon does not manifest: no `.problem-layout-broken` class or zero horizontal overflow means there is nothing worth evidencing. The video capture applies the same rule to moving evidence: if the race runs do not pass with the expected reference, or the retry sequence stops being `server-error`, `server-error`, `success`, the script aborts before any mp4 is written. The retry clip is captured with 1,000 ms of simulated server latency and a fixed viewing pause after each response so a human viewer can perceive the states — without the pause the error banner lives only a few milliseconds because the retry loop resubmits immediately. Both deviations are recorded in `evidence/video-capture-manifest.json`, and the timing claims in the guide come from the measurement scripts at latency zero, never from the clips.


## Discriminable checks

The suite is not green-only theater. The hardening test fails if the seeded sequence stops being `server-error`, `server-error`, `success`; the layout test fails if the layout-broken class or the functional success oracle disappears. Those are the two behaviors a verification pass can sabotage to prove that the suite detects the change.

## What the current evidence shows

Measured on 2026-12-27 with Playwright 1.66.1, Chromium 161.0.8219.4 and Node.js 26.13.1:

- Stable flow, interaction-only median: **15,545 ms** for the manual-paced lower-bound reference across 5 error-free repetitions; **2,178 ms** for direct Playwright execution across 10 repetitions.
- With `errorRate=50`, the first three seeded submit attempts are `server-error`, `server-error`, `success`. The naive path stops red after 2,202 ms; the bounded-retry path reaches success in 3,178 ms.
- With `problem=layout-broken`, the functional oracle still passes with reference `REG-7568A6E1` while the capture shows 129 px of horizontal overflow and visibly clipped form content.

The manual-paced number is not a human time study. It is a repeatable lower bound that types without mistakes and excludes page load, environment reset, exploratory judgment and result reporting. Use it to understand the shape of the cost curve, then replace the inputs in `data/break-even-inputs.json` with timings from your own suite.
