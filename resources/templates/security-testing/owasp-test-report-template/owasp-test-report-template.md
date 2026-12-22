# [PROJECT NAME] — OWASP Security Test Report

**Report ID:** [OWASP-RPT-YYYY-###]
**Engagement:** [Pentest / DAST scan / Bug bounty triage / Regression]
**Date:** [YYYY-MM-DD]
**Author:** [Name, role]
**Classification:** [Confidential / Internal]
**Version:** [1.0]

## 1. Executive Summary

[2-4 sentences: what was tested, total findings by severity,
overall risk statement for non-technical readers.]

| Severity | Count |
|---|---|
| Critical | [#] |
| High | [#] |
| Medium | [#] |
| Low | [#] |
| Informational | [#] |

## 2. Scope

- **Targets:** [URLs, APIs, environments tested]
- **Excluded:** [Out-of-scope systems and why]
- **Environment:** [Production / staging / dedicated]
- **Test window:** [Start date – end date]

## 3. Methodology

- **Framework:** OWASP WSTG v4.2, Top 10:2021 mapping
- **Automated:** [OWASP ZAP 2.15 full scan / Burp Scanner / Nuclei 3.x]
- **Manual:** [Authentication, authorization, business logic, injection]

## 4. Findings Summary

| ID | Finding | OWASP Top 10:2021 | CVSS 3.1 | Status |
|---|---|---|---|---|
| F-01 | [Title] | [A0X category] | [Score] | [Open/Fixed/Retested] |
| F-02 | [Title] | [A0X category] | [Score] | [Open] |

## 5. Detailed Findings

### F-01: [Finding title]

- **OWASP Category:** [e.g. A03:2021 Injection]
- **CVSS 3.1:** [Score] — [vector string]
- **Affected asset:** [Endpoint, parameter, component]
- **Description:** [What the vulnerability is and how it was found]
- **Evidence:** [Request/response, screenshot ref, payload used]
- **Impact:** [What an attacker gains]
- **Remediation:** [Specific fix, not "sanitize input"]
- **References:** [OWASP cheat sheet, CWE-ID]

## 6. Severity Model

| Rating | CVSS 3.1 Range | Remediation SLA |
|---|---|---|
| Critical | 9.0 – 10.0 | [SLA, e.g. 24h] |
| High | 7.0 – 8.9 | [SLA, e.g. 72h] |
| Medium | 4.0 – 6.9 | [SLA, e.g. 2 weeks] |
| Low | 0.1 – 3.9 | [Next release] |

## 7. Remediation and Retest Log

| ID | Fix owner | Fix date | Retest date | Retest result | Notes |
|---|---|---|---|---|---|
| F-01 | [Name] | [Date] | [Date] | [Pass/Fail] | [Notes] |

## 8. Sign-off

| Role | Name | Date |
|---|---|---|
| Security tester | [Name] | [Date] |
| Engineering lead | [Name] | [Date] |
| Risk owner | [Name] | [Date] |
