# Regression Testing Test Cases — Companion

Companion files for [Regression Testing Test Cases You Can Run Live](https://qapractices.com/test-cases/regression-testing-test-cases).

## Files

| File | Contents |
|---|---|
| `regression-test-cases.csv` | Importable 11-case matrix with tier, priority, preconditions, data, steps, expected oracle and playground URL |
| `regression-test-cases.json` | Machine-readable version of the same matrix |
| `regression-test-cases-source.json` | Canonical source used to generate the CSV and JSON byte-stably |
| `scripts/generate_matrix.py` | Regenerates the CSV and JSON from the canonical source |
| `scripts/measure_tier_economics.mjs` | Measures the smoke, selective, full and specialized lanes against the live playground |
| `tests/regression-ecommerce.spec.ts` | Nine executable regression checks for catalog, cart, checkout, coupons, shipping, orders, cancellation and reorder |
| `tests/regression-visual-config.spec.ts` | Visual baseline/variant, zero-mutation control, masking noise and stock-configuration checks |
| `tests/helpers.ts` | Shared deterministic carts, orders and playground hydration helpers |
| `evidence/playwright-output.txt` | Captured output from the verification run |
| `evidence/visual-config-evidence.json` | Stable oracle, hash and byte-comparison evidence produced by the visual/config tests |
| `evidence/tier-economics.json` | Canonical measured wall-clock and per-test cost for the regression lanes |

## Usage

```bash
npm install
npx playwright install chromium
npm test
```

The suite runs against the live QAPractices playground. The verification run captured in `evidence/playwright-output.txt` passed 11/11 tests with Playwright 1.61.1. It uses production as the system under test on purpose: every case in the matrix links to the same deterministic scenario a reader can open manually.

Regenerate the matrix after editing `regression-test-cases-source.json`:

```bash
python scripts/generate_matrix.py
```

Measure the lane economics without touching canonical evidence:

```bash
npm install
npx playwright install chromium
npx playwright test --grep "TC-REG-00[123]"
npx playwright test --grep "TC-REG-00[456]"
npx playwright test --grep "TC-REG-00[1-9]"
npx playwright test --grep "TC-REG-01[01]"
npx playwright test
node scripts/measure_tier_economics.mjs
```

The measurement artifact separates five lanes: PR smoke (`TC-REG-00[123]`), merge selective (`TC-REG-00[456]`), core full (`TC-REG-00[1-9]`), visual/environment (`TC-REG-01[01]`) and the whole 11-test reference suite. In the canonical run every lane passed. The important implementation detail is file-level parallelism: the nine e-commerce checks live in one spec file and run serially with `fullyParallel` disabled, while the two visual/config checks live in another file and can occupy the second worker when the whole suite runs.

## Discriminating controls

This harness is not designed to be green no matter what. TC-REG-010 includes seed `475`, the playground's zero-mutation visual control: a correct run sees an empty oracle and zero mutations. The strictest sabotage points are the exact money oracles — changing the seed-42 product price, shipping cost, tax rate or order id makes the corresponding test fail at the exact contract — and the visual oracle sets, where removing `hero-shift` from the baseline contract breaks TC-REG-010 instead of letting the diff pass as unexplained noise.

The evidence JSON is data, not a screenshot of code. It records the baseline and variant mutation sets, the zero-mutation control, screenshot hashes for the byte comparisons, the four unstable regions and the limited/unlimited stock measurements.

Site resource: [qapractices.com/test-cases/regression-testing-test-cases](https://qapractices.com/test-cases/regression-testing-test-cases)

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After writing, the script prints a comparison of the fresh run against the canonical evidence. Rewriting the canonical evidence is a maintenance operation: set `EVIDENCE_WRITE_CANONICAL=1` for Playwright specs, or pass `--write-canonical` to the standalone scripts.

When the comparison prints `differs` on the raw screenshot fields of `visual-config-evidence.json` (`baselineSha256`, `variantSha256`, byte counts), that is expected, not a failure: rasterized pixels depend on the machine's font rendering and GPU, so hashes only reproduce byte-identically on the same machine. What must match across machines are the semantic oracles — the mutation sets, mutation counts and the zero-mutation control — and those are what the comparison is for.
