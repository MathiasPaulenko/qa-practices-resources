# Soak Test Plan Template — Companion

Standalone files for the [Soak Test Plan Template](https://qapractices.com/templates/soak-test-plan-template/) on QAPractices.

## Contents

- `soak-test-plan-template.md` — blank plan: metadata, load profile, metrics/thresholds, checkpoints, abort conditions, findings.
- `sample-soak-test-plan.md` — the same plan completed: a 24h k6 soak on a checkout API that caught a memory leak.

## How to use

1. Pin tool version and build in the metadata.
2. Set hold duration ≥ 1.5× your production restart cycle.
3. Write thresholds before the run — drift measured against the minute-15 baseline.
