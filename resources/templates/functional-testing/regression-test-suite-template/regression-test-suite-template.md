# Regression Test Suite Document

## Part 1 — Tier Definitions

| Tier | Purpose | Runs when | Max duration | Failure policy |
|---|---|---|---|---|
| T0 Smoke | [Can the app be tested at all] | Every build | [< 10 min] | [Block the build] |
| T1 Core | [Critical business paths] | Every merge to main | [< 30 min] | [Block the merge] |
| T2 Extended | [High-risk feature areas] | Per release candidate | [< 2 h] | [Block the release] |
| T3 Full | [Everything else + edge cases] | Scheduled weekly/nightly | [No limit] | [Triage within 48 h] |

## Part 2 — Suite Inventory

| Test ID | Name | Feature area | Tier | Type | Automated | Owner | Last updated | Catches bugs? |
|---|---|---|---|---|---|---|---|---|
| REG-001 | | | | | | | | |
| REG-002 | | | | | | | | |
| REG-003 | | | | | | | | |

## Part 3 — Entry and Exit Rules

- **Entry:** [when a test joins the suite — critical path / escaped defect / high-risk change area]
- **Promotion:** [stability requirement — e.g. green for 30 consecutive runs]
- **Demotion/removal:** [deprecation, risk drop, no bug caught in 12 months + coverage elsewhere]
- **Flaky policy:** [quarantine lane + fix-by window — e.g. out of blocking lane after 2 flaky failures, fix within 30 days]

## Part 4 — Maintenance Cadence

| Activity | Cadence | Owner |
|---|---|---|
| Flaky test triage | [Weekly] | [Suite owner] |
| Tier review (promote/demote) | [Per release] | [QA lead] |
| Pruning review (remove stale tests) | [Quarterly] | [QA lead + dev lead] |
| Feature-area coverage audit | [Quarterly] | [QA lead] |

## Pruning Log

| Date | Test ID | Decision | Reason |
|---|---|---|---|
| | | Keep / Demote / Remove | |
