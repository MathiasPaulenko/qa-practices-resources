# Selenium Best Practices — Companion

Companion resource for [Selenium Best Practices: Stable Suites You Can Test](https://qapractices.com/documentation/selenium-best-practices/).

This is the executable evidence behind the guide. The pytest suite runs Selenium against the live QA Practices playground and checks the four failure families the article uses: mutable locators, asynchronous rendering, stale DOM references and timing windows. The benchmark artifact measures what a fixed sleep costs when the page is already ready.

## What the evidence shows

- In the versioned benchmark, `time.sleep(3.0)` had a median elapsed time of **3025ms**; `WebDriverWait` had a median of **1033ms** for content whose seeded render delay was **700ms**. The fixed sleep passed, but paid about **2325ms** of dead time per run.
- A shorter fixed sleep does not solve it: after **500ms**, the same content is still absent in the probe.
- On `locator-rot` with seed 42, the button id changes from `flaky-morph-0002` to `flaky-morph-6837`; locating the first id again raises `NoSuchElementException`, while `[data-testid="flaky-morph"]` completes the exercise.
- On `stale-dom`, reusing the cached `WebElement` raises `StaleElementReferenceException`; finding the element again completes the exercise.
- On `timing`, clicking during the entrance animation is ignored, while waiting for `data-settled="true"` completes the exercise.

## Requirements

- Python 3.10+
- Google Chrome installed; Selenium Manager resolves the driver
- Network access to `https://qapractices.com`

Canonical measurement environment: Windows 11 build 26300, Python 3.15.2, Selenium 4.53.0, pytest 8.3.5, Chrome 159.0.8154.112 headless. The timings are a measurement in that environment, not a universal constant.

## Run the suite

```bash
cd python
pip install -r requirements.txt
python -m pytest -q
```

The tests hit the production playground by default. To run them against a local build, set `QAP_BASE_URL` first:

```bash
export QAP_BASE_URL=http://localhost:4200
python -m pytest -q
```

## Regenerate the artifacts

From `python/`:

```bash
python run_wait_strategy_benchmark.py
python capture_playground_evidence.py
```

The benchmark performs 40 live page loads (20 per strategy) and takes a few minutes. Regenerate it only when you intend to update the published evidence; network and browser differences can move the raw timings even when the seeded page delay stays at 700ms.

From the companion root:

```bash
python generate_wait_strategy_svg.py
```

The SVGs are deterministic renderings of `artifacts/wait-strategy-runs.csv`; they do not include wall-clock data.

## Files

| Path | Purpose |
|---|---|
| `python/test_wait_strategy_benchmark.py` | Checks the cited medians in the CSV and runs the short-sleep negative control live |
| `python/test_locator_contracts.py` | Proves mutable ids, labels and positions fail while stable test contracts survive |
| `python/test_stale_dom_contracts.py` | Proves cached references die after re-render and re-finding recovers |
| `python/test_timing_contracts.py` | Proves animation state and race outcomes need terminal-state synchronization |
| `python/run_wait_strategy_benchmark.py` | Regenerates the raw wait measurements |
| `python/capture_playground_evidence.py` | Regenerates the text transcripts |
| `artifacts/wait-strategy-runs.csv` | Raw measurement rows used by the article chart |
| `artifacts/locator-contract-transcript.txt` | Deterministic locator-rot transcript |
| `artifacts/failure-mode-probes.txt` | Probe output for the four failure families |
| `artifacts/selenium-wait-strategy-distribution*.svg` | Desktop and mobile charts generated from the CSV |

## Discriminable cases

The harness is meant to fail when the playground contract changes. The negative controls are:

- `test_short_fixed_sleep_misses_state_that_explicit_wait_waits_for` fails if the content is already visible after 500ms or if explicit visibility never arrives.
- `test_mutable_id_dies_while_testid_contract_completes` fails if the mutated id remains valid or if the stable `data-testid` contract disappears.
- `test_cached_reference_dies_but_refinding_completes` fails if the re-rendered node is no longer stale.
- `test_animation_click_requires_the_settled_state` fails if clicks during the animation are accepted or the settled contract never appears.

Those failures are the point: they show the tests are measuring the behavior claimed in the guide rather than passing vacuously.
