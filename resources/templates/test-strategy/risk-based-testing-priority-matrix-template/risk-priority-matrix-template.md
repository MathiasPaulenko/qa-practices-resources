# Risk-Based Testing Priority Matrix — Fill-In Document

### 1. Document Information

#### 1.1 Document Details

- **Document Title:** [Project Name, e.g. QA Practices Web] Risk-Based Testing Priority Matrix
- **Document Version:** [e.g., 1.0]
- **Date:** [YYYY-MM-DD, e.g. 2025-01-15]
- **Author:** [Your Name, e.g. Ravi Iyer]
- **Reviewers:** [Reviewer Names, e.g. Rosa Martínez, Tomás Herrera]

#### 1.2 Document History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | [Date, e.g. 2025-01-15] | [Name, e.g. Laura Chen] | Initial version |

### 2. Risk Scoring Framework

#### 2.1 Likelihood Scale

| Score | Level | Definition | Indicators |
|---|---|---|---|
| 5 | Very High | Almost certain to fail | New complex feature, no unit tests, untested integration, new technology |
| 4 | High | Likely to fail | New feature with some complexity, partial unit tests, third-party integration |
| 3 | Medium | Might fail | Modified existing feature, moderate complexity, some test coverage |
| 2 | Low | Unlikely to fail | Minor changes to existing feature, good test coverage, well-understood code |
| 1 | Very Low | Almost certainly will not fail | No changes, stable feature, thorough test coverage |

#### 2.2 Impact Scale

| Score | Level | Definition | Indicators |
|---|---|---|---|
| 5 | Catastrophic | Data loss, security breach, revenue loss, legal/compliance violation | Payment processing, user data, authentication, regulatory compliance |
| 4 | Major | Core functionality broken, significant user impact, no workaround | Checkout, search, login, primary user flow |
| 3 | Moderate | Feature degraded, workaround available, moderate user impact | Secondary features, non-critical workflows, reporting |
| 2 | Minor | Minor inconvenience, easy workaround, limited user impact | UI issues, minor validation, non-critical notifications |
| 1 | Negligible | Cosmetic, no functional impact, barely noticeable | Styling, tooltips, text formatting |

#### 2.3 Risk Score Calculation

> **Risk Score = Likelihood x Impact (range: 1-25)**

#### 2.4 Risk Level Mapping

| Risk Score | Risk Level | Color | Action |
|---|---|---|---|
| 20-25 | Critical | Red | Deep testing required. Multiple test types. Full regression. |
| 12-19 | High | Orange | Thorough testing. Multiple scenarios. Regression included. |
| 6-11 | Medium | Yellow | Standard testing. Key scenarios. Selective regression. |
| 1-5 | Low | Green | Light testing. Smoke tests only. No regression needed. |

### 3. Risk Assessment Matrix

#### 3.1 Feature Risk Assessment

| Feature ID | Feature Name | Likelihood (1-5) | Impact (1-5) | Risk Score | Risk Level | Test Priority | Notes |
|---|---|---|---|---|---|---|---|
| F-001 | User authentication and SSO | 4 | 5 | 20 | Critical | P1 | New SSO integration, high impact |
| F-002 | Payment processing | 5 | 5 | 25 | Critical | P1 | New payment gateway, high complexity |
| F-003 | Product catalog and search | 3 | 4 | 12 | High | P2 | Modified search algorithm |
| F-004 | Shopping cart | 2 | 4 | 8 | Medium | P3 | Minor changes, stable code |
| F-005 | Order management | 3 | 3 | 9 | Medium | P3 | Updated status workflow |
| F-006 | Email notifications | 2 | 2 | 4 | Low | P4 | Template changes only |
| F-007 | Admin dashboard | 3 | 3 | 9 | Medium | P3 | New reporting module |
| F-008 | User profile | 1 | 2 | 2 | Low | P4 | No changes this release |
| F-009 | API rate limiting | 4 | 3 | 12 | High | P2 | New rate limiting logic |
| F-010 | Accessibility compliance | 3 | 4 | 12 | High | P2 | WCAG 2.2 AA audit required |

#### 3.2 Risk Matrix Visualization

|  | Impact 1 | Impact 2 | Impact 3 | Impact 4 | Impact 5 |
|---|---|---|---|---|---|
| **Likelihood 5** | Low (5) | Medium (10) | High (15) | High (20) | Critical (25) |
| **Likelihood 4** | Low (4) | Medium (8) | Medium (12) | High (16) | Critical (20) |
| **Likelihood 3** | Low (3) | Low (6) | Medium (9) | High (12) | High (15) |
| **Likelihood 2** | Low (2) | Low (4) | Medium (6) | Medium (8) | High (10) |
| **Likelihood 1** | Low (1) | Low (2) | Low (3) | Low (4) | Medium (5) |

#### 3.3 Risk Distribution Summary

| Risk Level | Count | Percentage | Recommended Test Effort |
|---|---|---|---|
| Critical | [N, e.g. 2] | [%, e.g. 20%] | 40% of testing time |
| High | [N, e.g. 3] | [%, e.g. 30%] | 30% of testing time |
| Medium | [N, e.g. 3] | [%, e.g. 30%] | 20% of testing time |
| Low | [N, e.g. 2] | [%, e.g. 20%] | 10% of testing time |
| **Total** | **[N, e.g. 10]** | **100%** | **100%** |

### 4. Test Strategy by Risk Level

#### 4.1 Critical Risk (Score 20-25)

**Test Depth:** Deep
> **Test Types Required:**

- Functional testing (all scenarios, positive and negative)
- Security testing (penetration testing, vulnerability scanning)
- Performance testing (load, stress, spike)
- Regression testing (full regression suite)
- Integration testing (all integration points)
- API testing (all endpoints)
- Accessibility testing (WCAG 2.2 AA)

**Test Case Count Target:** [N, e.g. 15] per feature
**Automation Requirement:** 90% automated
**Review Requirement:** Peer review + QA lead review

#### 4.2 High Risk (Score 12-19)

**Test Depth:** Thorough
> **Test Types Required:**

- Functional testing (key scenarios, positive and negative)
- Security testing (vulnerability scanning)
- Performance testing (load testing)
- Regression testing (affected areas)
- Integration testing (critical integration points)
- API testing (key endpoints)

**Test Case Count Target:** [N, e.g. 8] per feature
**Automation Requirement:** 70% automated
**Review Requirement:** Peer review

#### 4.3 Medium Risk (Score 6-11)

**Test Depth:** Standard
> **Test Types Required:**

- Functional testing (key positive scenarios)
- Selective regression testing
- Integration testing (if applicable)

**Test Case Count Target:** [N, e.g. 4] per feature
**Automation Requirement:** 50% automated
**Review Requirement:** Self-review

#### 4.4 Low Risk (Score 1-5)

**Test Depth:** Light
> **Test Types Required:**

- Smoke testing
- Visual verification

**Test Case Count Target:** [N, e.g. 1] per feature
**Automation Requirement:** Optional
**Review Requirement:** None

### 5. Risk Mitigation and Monitoring

#### 5.1 Risk Mitigation Plan

| Feature ID | Feature | Risk | Mitigation Action | Owner | Due Date | Status |
|---|---|---|---|---|---|---|
| F-002 | Payment processing | New gateway integration | Early integration testing, vendor sandbox testing | [Name, e.g. Kwame Asante] | [Date, e.g. 2025-01-15] | In Progress |
| F-001 | Authentication and SSO | New SSO provider | Security review before testing, penetration test | [Name, e.g. Grace Oduya] | [Date, e.g. 2025-01-15] | Not Started |
| F-009 | API rate limiting | New logic | Load test with expected and peak traffic | [Name, e.g. Yuki Tanaka] | [Date, e.g. 2025-01-15] | Not Started |
| F-010 | Accessibility | WCAG 2.2 AA compliance | External accessibility audit | [Name, e.g. Sarah Johnson] | [Date, e.g. 2025-01-15] | Scheduled |

#### 5.2 Risk Monitoring

| Feature ID | Feature | Initial Risk | Current Risk | Trend | Change Reason |
|---|---|---|---|---|---|
| F-002 | Payment processing | Critical (25) | High (20) | Down | Vendor sandbox testing passed, likelihood reduced |
| F-003 | Catalog search | High (12) | High (12) | Flat | No change |
| F-005 | Order management | Medium (9) | High (12) | Up | New requirements added, complexity increased |

#### 5.3 Escalation Criteria

| Trigger | Action | Escalate To |
|---|---|---|
| Critical risk feature fails testing | Stop release, fix immediately | QA Lead + Project Manager |
| Risk score increases by 2+ levels | Reassess test strategy | QA Lead |
| New high-risk feature identified mid-cycle | Add to testing scope | QA Lead + Product Owner |
| Mitigation action overdue | Escalate delay | Project Manager |

### 6. Sign-off

#### 6.1 Approval

| Role | Name | Signature | Date |
|---|---|---|---|
| QA Lead | [Name, e.g. Dimitri Sokolov] | ________________ | [Date, e.g. 2025-01-15] |
| Project Manager | [Name, e.g. Aisha Hassan] | ________________ | [Date, e.g. 2025-01-15] |
| Product Owner | [Name, e.g. Björn Andersson] | ________________ | [Date, e.g. 2025-01-15] |
| Development Lead | [Name, e.g. Kenji Mori] | ________________ | [Date, e.g. 2025-01-15] |
