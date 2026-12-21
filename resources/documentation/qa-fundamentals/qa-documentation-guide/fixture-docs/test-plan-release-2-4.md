---
documentType: test-plan
owner: QA Lead
reader: release manager
decision: approve the release testing scope and residual risk
updateTrigger: release scope or risk changes
lastReviewed: 2026-12-10
canonicalLocation: git
requiredByCompliance: no
lifetime: living
---
# Release 2.4 Test Plan

Scope covers checkout, payment authorization and rollback of the new pricing rules. Performance and accessibility remain out of scope because both have separate release gates.

The plan depends on the [Environment Setup Guide](./environment-setup-guide.md), the [Test Data Requirements](./test-data-requirements.md) and the [Regression Suite Notes](./regression-suite-notes.md). Results are consolidated in the [Release 2.4 Test Summary](./release-2-4-test-summary.md).

## Exit criteria

- No open critical or high defects in checkout or payment authorization.
- Regression suite passing on the release candidate build.
- Product owner accepts the residual risk for the postponed accessibility fixes.
