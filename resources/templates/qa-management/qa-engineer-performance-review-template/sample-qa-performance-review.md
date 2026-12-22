# Sample QA Engineer Performance Review — Ana Ruiz (fictional)

**Review period:** 2026 H2
**Reviewer:** Martín Ledesma, QA Lead
**Review date:** 2026-11-20
**Rating scale:** 1 = Below expectations · 2 = Meets · 3 = Exceeds · 4 = Exceptional

## 1. Review Metadata and Goals

| Field | Value |
|---|---|
| Engineer | Ana Ruiz |
| Role / level | Mid-level QA Engineer |
| Team / product | Checkout team, e-commerce platform |
| Period covered | 2026-07-01 – 2026-11-15 |

**Prior period goals:**

| Goal | Target date | Met? | Evidence |
|---|---|---|---|
| Raise automation coverage to 75% | 2026-10-31 | Yes | Coverage report: 78% |
| Reduce escaped defects to < 25 | 2026-11-15 | Yes | 19 escaped, down from 35 |
| Onboard one junior QA | 2026-09-30 | Yes | Two juniors onboarded |

## 2. Self-Assessment

- **Top accomplishments:** Cut escaped defects 46% by shifting regression effort to risk-based selection; built the checkout smoke suite (85 cases, 72 automated); onboarded two junior QAs who now own cart tests.
- **Biggest challenges:** Admin dashboard requirements arrived after development started twice — coverage there stayed at 60%.
- **Self-rating:** Test quality 3 · Defect detection 4 · Automation 3 · Collaboration 3.

## 3. Test Quality Metrics

| Metric | This Period | Previous Period | Change | Target |
|---|---|---|---|---|
| Test Cases Executed | 1,820 | 1,650 | +10% | — |
| Automated Tests | 1,300 | 970 | +34% | > 1,000 |
| Automation Coverage | 78% | 62% | +16% | 75% |
| Test Pass Rate | 94.2% | 91.8% | +2.4% | > 90% |

**Coverage by feature:** Checkout 82% automated (96% pass), Search 87% (94% pass), User Auth 89% (98% pass), Admin Dashboard 60% automated (88% pass) — risk area; requirements arrived post-development twice this period (documented).

## 4. Defect Detection Effectiveness

| Metric | This Period | Previous Period | Change | Target |
|---|---|---|---|---|
| Defects Found in QA | 172 | 148 | +16% | — |
| Escaped Defects (Production) | 19 | 35 | −46% | < 25 |
| Detection Efficiency | 90.1% | 80.9% | +9.2% | > 85% |
| Critical Escaped | 1 | 3 | −67% | 0 |

The single critical escape was a currency-rounding edge case; a parameterized test for rounding rules was added to the checkout suite.

## 5. Automation and Technical Contributions

- Coverage delta: 62% → 78% overall; checkout module 58% → 82%.
- Built the shared test-data factory used by three suites; deprecated 45 obsolete cases.
- Flake rate down from 4.1% to 1.8% after replacing fixed sleeps with condition waits.

## 6. Collaboration and Communication

- Gave 62 test case reviews and 31 design/PR reviews; two caught requirement contradictions before development.
- Ran weekly defect triage with the dev team; median time-to-triage down from 3 days to 1.
- Mentored two junior QAs; both now own cart test areas independently.

## 7. 360-Degree Feedback (anonymized)

| Source | Theme | Summary |
|---|---|---|
| Developer | Code review quality | "Her reviews catch contract issues we miss; feedback is specific, not nitpicky." |
| PM | Requirements input | "Flags ambiguity early — saved us two rework cycles this half." |
| QA peer | Knowledge sharing | "Test-data factory docs let me automate without asking her every day." |

## 8. Career Development and Improvement Plan

- **Strengths to leverage:** escaped-defect reduction through risk-based selection; mentoring.
- **Gaps:** API contract testing — zero Pact coverage while the team ships 4 microservices; limited experience with load test design.
- **Goals for next period:**

| Goal | Success measure | Target date | Manager support commitment |
|---|---|---|---|
| Own contract-test rollout for checkout + payments | Pact suite live in CI, both services | 2027-03-31 | 2 days/week dedicated, Pact workshop seat |
| Design the holiday load test profile | k6 scenario approved + executed | 2026-12-15 | Pairing with SRE, staging window |

- **Overall rating:** 3 — Exceeds. Targets met or beaten on every prior goal, with the largest year-over-year escaped-defect drop on the team.
