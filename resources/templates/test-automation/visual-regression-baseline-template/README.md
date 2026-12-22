# Visual Regression Baseline Template — Companion

Blank worksheet, production-ready `backstop.json`, and a completed sample for defining and approving visual regression baselines.

## Files

| File | Description |
|---|---|
| `visual-regression-baseline-template.md` | Blank worksheet: tool config, baseline matrix, viewports, thresholds, ignore regions, approval workflow, maintenance |
| `backstop.json` | Ready-to-adapt BackstopJS config with 3 viewports, ignore selectors, and `readyEvent` |
| `sample-visual-regression-baseline.md` | Completed example for a docs site, including a decision log and sign-off |

## Usage

1. Copy `visual-regression-baseline-template.md` into your team's doc tool and fill in every table.
2. Drop `backstop.json` into your repo root and adjust `url`, `selectors`, and `ignoreSelectors` per page.
3. Wire the approval workflow into CI so diffs block merges until reviewed.
4. Keep ignore regions narrow — a selector per element, never a whole container.

## Source page

<https://qapractices.com/templates/visual-regression-baseline-template/>
