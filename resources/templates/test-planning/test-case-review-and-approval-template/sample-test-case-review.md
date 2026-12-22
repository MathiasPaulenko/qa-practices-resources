# Completed Sample — Checkout Test Case Review

Review of 3 checkout test cases, Sprint 24, Jira Xray — first review cycle, 2026-02-10. Author: Ana Gómez; peer reviewer: Mei Wong; approver: QA Lead.

### Rubric scores

| Case | Clarity (25%) | Completeness (25%) | Traceability (20%) | Executability (20%) | Coverage (10%) | Weighted | Verdict |
|---|---|---|---|---|---|---|---|
| TC-101 Guest checkout | 5 | 5 | 4 | 5 | 4 | 4.6 | Approved |
| TC-102 Card payment | 2 | 4 | 4 | 3 | 3 | 3.1 | Revise — resubmit after FB-001 and FB-002 |
| TC-103 Expired card handling | 4 | 5 | 5 | 4 | 4 | 4.4 | Approved with comments |

### Feedback log

| ID | Case | Category | Severity | Status | Fix |
|---|---|---|---|---|---|
| FB-001 | TC-102 | Clarity | High | Fixed | Step 3 now names the confirmation fields to verify |
| FB-002 | TC-102 | Test data | Medium | Fixed | Expiry date changed to a valid future value |
| FB-003 | TC-103 | Coverage | Low | Open | Add retry-flow variant next cycle |

**Traceability gap:** REQ-208 (3-D Secure challenge) has no test case — action assigned to the author, due 2026-02-14.

### Sign-off record

| Role | Name | Decision | Date |
|---|---|---|---|
| Author | Ana Gómez | Submitted | 2026-02-10 |
| Peer reviewer | Mei Wong | TC-101, TC-103 approved; TC-102 revise | 2026-02-11 |
| Technical reviewer | Luca Ferrero | Verified — environment and edge cases accurate | 2026-02-11 |
| QA Lead / Approver | — | Baselined approved cases | 2026-02-12 |

**Metrics:** 66% approved on first pass (target >70% — vague wording drove both failures), 1.3 revisions per case, 2-day cycle.

## Complete Template

The fill-in version of this document lives in the companion repository — [test-case-review-and-approval-template](https://github.com/mathiaspaulenko/qa-practices-resources/tree/main/resources/templates/test-planning/test-case-review-and-approval-template). It contains the eight sections as blank tables; the completed sample above shows them filled in.

