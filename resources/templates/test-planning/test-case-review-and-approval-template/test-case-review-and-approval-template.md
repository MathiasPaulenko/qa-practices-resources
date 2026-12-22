# Test Case Review and Approval Template

### 1. Review Metadata

| Field | Value |
|---|---|
| Project / Module | [Checkout service] |
| Sprint / Release | [Sprint 24] |
| Test case IDs under review | [TC-101 … TC-112] |
| Author | [Ana Gómez] |
| Peer reviewer | [Mei Wong] |
| Technical reviewer | [Luca Ferrero] |
| Approver | [QA Lead] |
| Review date / cycle | [YYYY-MM-DD / cycle] |
| Test management tool | [Xray, TestRail] |

### 2. Review Checklist

| # | Criterion | Pass | Comment |
|---|---|---|---|
| 1 | Unique ID linked to a requirement or story | [ ] | |
| 2 | Objective stated in one sentence | [ ] | |
| 3 | Preconditions and environment explicit | [ ] | |
| 4 | Test data defined and realistic | [ ] | |
| 5 | Steps numbered, one action each, verifiable result | [ ] | |
| 6 | Postconditions or cleanup documented | [ ] | |
| 7 | Priority and test type assigned | [ ] | |
| 8 | Negative and boundary scenarios covered | [ ] | |
| 9 | No vague wording like "looks fine" | [ ] | |
| 10 | No duplication of an existing case | [ ] | |

### 3. Traceability Map

| Req | Case(s) | Coverage | Gap |
|---|---|---|---|
| REQ-001 | TC-101, TC-102 | Full | — |
| REQ-002 | TC-103 | Partial | No edge case |
| REQ-003 | — | None | No test case |

### 4. Quality Rubric

| Criterion | Weight | Score 1 | Score 5 |
|---|---|---|---|
| Clarity | 25% | Ambiguous steps | Every step verifiable |
| Completeness | 25% | Missing sections | All fields filled |
| Traceability | 20% | No requirement link | Full bidirectional link |
| Executability | 20% | Needs the author | Any tester can run it |
| Coverage | 10% | Happy path only | Positive, negative, boundary, edge |

**Verdicts:** 4.5-5.0 Approved · 3.5-4.4 Approved with comments · 2.5-3.4 Revise · <2.5 Reject.

### 5. Score Summary

Per-criterion scores live in the rubric above; this table collects the outcome.

| Test case | Weighted | Verdict |
|---|---|---|
| TC-101 | | |

### 6. Approval Workflow

| Stage | Action | Owner |
|---|---|---|
| 1. Submission | Batch handed in for review | Author |
| 2. Peer review | Peer runs the checklist and rubric, logs feedback | Peer reviewer |
| 3. Technical review | Accuracy, edge cases and environment verified | Technical reviewer |
| 4. Revision | Author fixes the feedback, resubmits | Author |
| 5. Final review | Reviewer confirms the fixes hold | Peer reviewer |
| 6. Approval | Formal sign-off, cases cleared for execution | QA Lead |
| 7. Baseline | Approved cases versioned in the tool | QA Lead |

### 7. Sign-off Record

| Role | Name | Decision | Date |
|---|---|---|---|
| Author | | Submitted | |
| Peer reviewer | | | |
| Technical reviewer | | | |
| QA Lead / Approver | | | |

### 8. Feedback Log

Tag each finding with a category — clarity, test data, structure, coverage or traceability — plus a severity (high, medium or low) and whether it is still open or already fixed.

| ID | Case | Category | Severity | Status | Fix |
|---|---|---|---|---|---|
| FB-001 | | | | | |

