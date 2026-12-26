# Test Coverage Guide — Companion

Companion resource for the [Test Coverage Guide](https://qapractices.com/documentation/test-coverage-guide).

This project runs the same payment pricing module under four test-suite shapes and keeps the measured evidence in versioned artifacts. It shows why statement coverage, branch coverage, diff coverage, and mutation score answer different questions.

## Measured snapshot

| Suite | Tests | Statement coverage | Branch coverage | Mutation score |
|---|---:|---:|---:|---:|
| `happy_path` | 1 | 70.7% | 33.3% | not meaningful |
| `no_assertions` | 3 | 100.0% | 100.0% | 31.6% |
| `branch_complete` | 11 | 100.0% | 100.0% | 83.5% |
| `risk_based` | 13 | 100.0% | 100.0% | 93.7% |

The mutation denominator is 79 mutants for each measured suite. The central example is `payments.pricing.x_member_discount_cents__mutmut_3`: changing `>=` to `>` at the member-discount threshold survives `branch_complete` but is killed by `risk_based`.

The diff-gate demo adds an untested `FLASH15` coupon branch on top of the measured `risk_based` suite:

| diff-cover mode | Changed lines covered | Missing lines | Gate at 80% |
|---|---:|---|---|
| default line mode | 50% | 29 | fails |
| `--branch-coverage` | 0% | 28-29 | fails |

The first report hides the untested `subtotal_cents >= 2_000` branch because the `if` line executes. The branch-aware report is the safer PR gate. `artifacts/diff-cover-line.html` and `artifacts/diff-cover-branch.html` preserve the same contrast as standalone HTML reports.

## Contents

- `src/payments/pricing.py` — payment pricing module with member discounts, coupons, shipping, and VAT
- `suites/happy_path/` — one broad happy-path test
- `suites/no_assertions/` — calls that execute every branch but verify nothing
- `suites/branch_complete/` — branch-complete suite without threshold probes
- `suites/risk_based/` — branch-complete suite plus boundary and integration checks
- `scripts/measure_coverage.py` — writes normalized coverage reports and `coverage-metrics.csv`
- `scripts/measure_mutation.py` — runs mutmut against the three full-coverage suites in isolated temporary copies
- `scripts/run_diff_gate_demo.py` — recreates the untested coupon diff in a temporary git repository
- `scripts/generate_coverage_svg.py` — regenerates both SVG charts from the CSV and diff-cover artifacts
- `artifacts/` — stable, reviewable evidence used by the guide
- `tests/test_artifact_contracts.py` — guards the measured claims against accidental drift
- `.github/workflows/coverage-gate.yml` — minimal pull-request gate using branch-aware diff coverage

## Requirements

- Python 3.13+ (the canonical measurement used Python 3.15.2)
- Git 2.56 or a compatible recent version
- The pinned packages in `requirements.txt`: pytest 9.2.0, coverage.py 7.18.0, pytest-cov 7.1.0, mutmut 3.10.0, and diff-cover 12.0.0

Create an isolated environment:

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt  # Windows
# .venv/bin/python -m pip install -r requirements.txt    # Linux/macOS
```

## Reproduce the evidence

Run the scripts from this directory, in this order:

```bash
.venv/Scripts/python scripts/measure_coverage.py
.venv/Scripts/python scripts/run_diff_gate_demo.py
.venv/Scripts/python scripts/measure_mutation.py
.venv/Scripts/python scripts/generate_coverage_svg.py
```

On Linux or macOS, replace `.venv/Scripts/python` with `.venv/bin/python`. The mutation step takes a few minutes because it evaluates 79 mutants for each of the three suites. Each suite runs in its own temporary copy; no mutant cache is written into the repository.

`measure_mutation.py` resolves the `mutmut` executable next to the active Python interpreter before falling back to `PATH`. That matters on Windows, where invoking the installed console script avoids multiprocessing spawn problems seen when the module is launched indirectly from some shells.

## Verify the artifact contract

```bash
.venv/Scripts/python -m pytest tests -q
```

The artifact tests fail if the measured numbers drift, if the threshold mutant stops separating `branch_complete` from `risk_based`, if the branch-aware diff report loses the `28-29` miss, if the HTML reports lose the line-versus-branch contrast, or if the SVGs stop citing the CSV sources.

Useful mutations of the experiment:

- Delete the exact-threshold assertions from `suites/risk_based/test_pricing_risk_based.py`; the boundary mutant should survive again.
- Remove `--branch-coverage` from the diff gate; the untested coupon predicate becomes only partially visible.
- Add real assertions to `no_assertions`; its mutation score rises even though its coverage was already 100%.

## Reading the surviving mutants

Do not treat 100% mutation score as the target. Some survivors are low-value or effectively equivalent, such as a changed exception message or a mutation that only affects behavior unreachable through the public contract. In the canonical run, `risk_based` still has five survivors; `artifacts/mutation-survivors-risk_based.txt` lists them so they can be reviewed instead of hidden.

## Canonical measurement environment

The checked-in artifacts were generated on Windows build 10.0.26300.10251 with Python 3.15.2, Git 2.56.0.windows.4, pytest 9.2.0, coverage.py 7.18.0, pytest-cov 7.1.0, mutmut 3.10.0, and diff-cover 12.0.0. Small differences in terminal formatting can appear on other platforms; the numeric contract should not change.
