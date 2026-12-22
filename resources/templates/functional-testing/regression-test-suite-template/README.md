# Regression Test Suite Template — Companion

Standalone files for the [Regression Test Suite Template](https://qapractices.com/templates/regression-test-suite-template/) on QAPractices.

## Contents

- `regression-test-suite-template.md` — blank suite document: tier definitions, test inventory, entry/exit rules, maintenance cadence, pruning log.
- `sample-regression-suite.md` — the same document completed: the ShopLane e-commerce suite reorganized into T0–T3.

## How to use

1. Inventory every existing test before assigning tiers.
2. Define tiers by gate duration and failure policy — not by test count.
3. Track which tests actually catch defects; prune quarterly with a logged reason.
