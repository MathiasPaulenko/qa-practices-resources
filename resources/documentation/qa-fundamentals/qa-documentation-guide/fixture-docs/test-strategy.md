---
documentType: test-strategy
owner: QA Lead
reader: QA team and engineering leads
decision: align the testing approach across teams
updateTrigger: architecture, team topology or quality risk changes
lastReviewed: 2026-05-18
canonicalLocation: git
requiredByCompliance: no
lifetime: living
---
# Test Strategy

The release train uses risk-based regression selection. Contract tests protect service boundaries, end-to-end checks cover only revenue-critical journeys, and exploratory testing focuses on changed risk areas.

The strategy assumes that each team owns its service tests. QA coordinates the release-level risk review and maintains the shared regression gate.
