# Best Mobile Testing Tools Companion

Companion resource for [Best Mobile Testing Tools 2026: CI Cost & Failure Data](https://qapractices.com/documentation/best-mobile-testing-tools).

This companion has two layers:

1. **Executable decision tools**: a device-cloud/CI cost model, a repeated-run flake summarizer, and a classifier for mobile CI runs.
2. **A reproducible benchmark harness**: the same FrontRow native-demo flow implemented for Maestro, Appium, Detox, Espresso and XCUITest.

The public FrontRow CI dataset included here measures **workflow orchestration**, not framework reliability. In the sampled window the Maestro and Appium test commands never executed, so these data must not be read as “Maestro is flaky” or “Appium is stable”. That distinction is the point of the dataset.

## Quick start

```bash
cd harness/appium
npm ci
cd ../..

python -m unittest discover scripts -v

python scripts/cost_model.py \
  --android-minutes 300 \
  --ios-minutes 120 \
  --format text

python scripts/measure_flake.py \
  --command "python -c \"import sys; sys.exit(0)\"" \
  --runs 3 \
  --output data/example-flake-runs.csv
```

The two article-snippet tests also need a sibling `qa-practices-web` checkout. Without it, `unittest` reports those two tests as skipped; the executable companion tests still run.

## FrontRow CI evidence

`data/frontrow-ci-runs.csv` and `data/frontrow-ci-summary.json` classify the last 30 public runs of two workflows in [`majdukovic/frontrow`](https://github.com/majdukovic/frontrow):

- `Maestro (Android)` — 30 workflow failures, 30 skips of `Run Maestro suite`, 0 test-command executions.
- `BrowserStack — Appium suite` — 30 green workflows, 30 skips of `Run Appium suite via BrowserStack`, 0 test-command executions.

`data/frontrow-maestro-build-gate-raw.txt` preserves the timestamped lines from public run `37293895354`. `data/frontrow-maestro-build-gate-excerpt.txt` is verified as the same six messages with only the timestamps removed for readability.

Refresh the dataset with:

```bash
python scripts/frontrow_ci.py --runs 30
python scripts/render_ci_svg.py
python scripts/render_breakeven_svg.py
```

The script uses the public GitHub API. Set `GH_TOKEN` or `GITHUB_TOKEN` to avoid the lower unauthenticated rate limit. The output files are deterministic for the same sampled history: they contain no generation timestamp and use LF line endings so hashes stay stable across Windows, macOS and Linux.

## Fixture

The mobile fixture is the MIT-licensed [FrontRow](https://github.com/majdukovic/frontrow) repository, pinned in `FIXTURE.md` to commit `7c8e827c099803525ccc25bab9cab8fba0bbdddd`. The repository license is preserved in `FRONTROW-LICENSE.txt`.

Clone and build it next to this companion as `.frontrow`, or pass explicit binary paths to the framework runners:

```bash
git clone https://github.com/majdukovic/frontrow.git .frontrow
cd .frontrow
git checkout 7c8e827c099803525ccc25bab9cab8fba0bbdddd
npm ci
cd android && ./gradlew assembleDebug
```

## Benchmark harness

| Path | Framework | Status |
|---|---|---|
| `harness/maestro/native-demo.yaml` | Maestro CLI 2.x | Copied byte-verbatim from the pinned FrontRow commit |
| `harness/appium/` | Appium 4.1.0 + WebdriverIO 10.2.0 | TypeScript typecheck passes |
| `harness/detox/` | Detox 20.51.4 | Same test-ID contract; includes a minimal Android emulator config, but still needs fixture checkout and Jest/build wiring |
| `harness/espresso/NativeDemoEspressoTest.kt` | Espresso 3.7.0 | Copy into the app's `androidTest` source set |
| `harness/xcuitest/NativeDemoUITests.swift` | XCTest / XCUIAutomation | Copy into an Xcode UI-test target on macOS |

The shared flow is deliberately small enough to isolate framework and harness behavior: open the React Native shell, navigate to the debug screen, open the native demo screen, increment a counter twice, close it and verify the host screen again. The native screen exposes the same identifiers through Android `contentDescription` and iOS `accessibilityIdentifier`.

Run one implementation repeatedly with:

```bash
python scripts/measure_flake.py \
  --command "maestro test harness/maestro/native-demo.yaml" \
  --runs 30 \
  --output data/maestro-android-flake-runs.csv
```

No cross-framework flake matrix is published in this iteration. Publishing one without executing every implementation on the same pinned build would be misleading.

## Discriminable tests for verification

The suite is designed to fail when its core logic is sabotaged:

- `test_frontrow_ci.py` proves that a green BrowserStack workflow with the test step skipped is **not** counted as a test execution.
- `test_frontrow_ci.py` proves that a failed build gate is **not** counted as framework flakiness.
- `test_cost_model.py` rejects negative device-minutes and checks hand-calculated prices.
- `test_measure_flake.py` rejects empty/malformed matrices and identifies mixed outcomes as flaky.
- `test_article_snippets.py` compares the article's Markdown-normalized TypeScript and transcript blocks with LF-clean companion artifacts, then runs the Appium TypeScript typecheck when dependencies are installed.

Run all tests:

```bash
python -m unittest discover scripts -v
```

## Pricing model caveats

`data/device-cloud-pricing.json` uses public entry prices checked on 2026-12-23. It excludes enterprise discounts, taxes, queueing time, engineer maintenance time and failure retries. Inputs are device-minutes: a five-minute suite against ten devices consumes fifty device-minutes.

Firebase Test Lab remains in the model only because its published prices are still relevant to migration planning. It is deprecated and shuts down on 2027-09-30; do not start a new long-term setup on it.
