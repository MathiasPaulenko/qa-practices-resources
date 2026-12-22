# Completed Sample — ShopLane E-commerce Checkout Suite

Context: ~340 regression tests grown organically over two years; CI red 40% of the time in Q3. Reorganization into tiers.

## Tier Definitions (as adopted)

| Tier | Purpose | Runs when | Max duration | Failure policy |
|---|---|---|---|---|
| T0 Smoke | Guest checkout + login + catalog load | Every build | < 10 min | Block build |
| T1 Core | Cart, checkout, payment, order history | Every merge to main | < 30 min | Block merge |
| T2 Extended | Pricing rules, promo codes, refunds, search filters | Per release candidate | < 2 h | Block release |
| T3 Full | Legacy browsers, rare locales, admin edge cases | Weekly nightly | No limit | Triage 48 h |

## Suite Inventory (excerpt)

| Test ID | Name | Feature area | Tier | Type | Automated | Owner | Last updated | Catches bugs? |
|---|---|---|---|---|---|---|---|---|
| REG-001 | Guest checkout completes order | Checkout | T0 | E2E | Yes | A. Ruiz | 2026-09-30 | Yes — 3 defects Q3 |
| REG-014 | Cart persists across sessions | Cart | T1 | E2E | Yes | M. Torres | 2026-08-11 | Yes — 1 defect Q3 |
| REG-052 | Promo code stacking rules | Pricing | T2 | API | Yes | A. Ruiz | 2026-07-02 | No — 0 in 12 mo |
| REG-088 | IE11 layout regression | Legacy UI | T3 | Manual | No | — | 2025-03-19 | No — IE dropped |

## Entry and Exit Rules (as adopted)

- **Entry:** new test joins at T2/T3; promotion to T1 after 30 consecutive green runs on a critical path.
- **Removal:** feature deprecated, no defect caught in 12 months with coverage elsewhere, or still flaky after 30-day fix window.
- **Flaky policy:** second intermittent failure moves the test to the quarantine lane the same day; 30 days to fix or delete.

## Pruning Log

| Date | Test ID | Decision | Reason |
|---|---|---|---|
| 2026-10-14 | REG-088 | Remove | IE11 support dropped; test silently skipped anyway |
| 2026-10-14 | REG-052 | Demote T2→T3 | Pricing rules changed Q3 — test no longer asserts current behavior |
| 2026-10-14 | 27 flaky tests | Quarantine | 19 fixed within window, 8 deleted |

## Result

T0 = 12 tests (8 min), T1 = 64 tests (24 min), T2 = 158 tests, T3 = 98 tests. CI red rate 40% → 6%.
