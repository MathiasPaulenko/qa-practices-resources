---
documentType: regression-notes
owner: QA automation engineer
reader: QA team
decision: know which checks must pass before a release candidate is accepted
updateTrigger: critical user journey or automation coverage changes
lastReviewed: 2026-11-18
canonicalLocation: test-management-tool
requiredByCompliance: no
lifetime: living
---
# Regression Suite Notes

The executable suite lives in the test management tool. This note exists only to explain why the release candidate gate contains the checkout, payment, refund and account-recovery journeys.

Do not copy execution results into this file. The tool already stores the run, the build number, the executor and the evidence. This note should link to the current run instead of duplicating it.
