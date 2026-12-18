# Production Deployment Checklist — Companion

Companion file for the [Production Deployment Checklist: 70 Verified Checks](https://qapractices.com/checklists/production-deployment-testing-checklist) resource.

The 70 deployment checks ship as one importable CSV so a release manager can drop them into a spreadsheet, a test-management tool or a runbook ticket without retyping. The CSV mirrors the published checklist exactly — same items, same order, same risk levels.

## Files

| File | Contents |
|---|---|
| `checklist-items.csv` | All 70 checklist items across 9 areas (Pre-Deployment Verification, Infrastructure and Configuration Readiness, Database Migration, Health Checks and Graceful Shutdown, Rollback Readiness, Monitoring and Alerting Readiness, Security and Performance Verification, Cutover Smoke Tests, Sign-off and Go/No-Go) with a risk level per item |

## Usage

- Import `checklist-items.csv` as tasks (Jira, TestRail, a spreadsheet) and sort by `area` — run the areas in order.
- Filter by `risk` and treat every `High` as a hard gate: no High item unchecked, no deploy.
- Scale depth to blast radius: a config-only release can skip load testing, never rollback capability or smoke tests.

Site resource: [qapractices.com/checklists/production-deployment-testing-checklist](https://qapractices.com/checklists/production-deployment-testing-checklist)
