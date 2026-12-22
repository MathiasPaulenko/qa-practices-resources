# OWASP Test Report Template — Companion

Standalone files for the [OWASP Test Report Template](https://qapractices.com/templates/owasp-test-report-template/) on QAPractices.

## Contents

- `owasp-test-report-template.md` — the blank, fill-in report. Copy it into your wiki, repo, or Confluence page and replace the bracketed placeholders.
- `sample-owasp-test-report.md` — the same report completed for a fictional e-commerce API assessment (SQLi, IDOR, misconfiguration, JWT flaw). Use it as a reference for the expected level of detail.

## How to use

1. Export raw results from your scanner (OWASP ZAP, Burp Suite, Nuclei) and deduplicate findings by root cause.
2. Map each finding to its OWASP Top 10:2021 category and rate it with a CVSS 3.1 base score plus the full vector string.
3. Fill the detailed sections for every Medium-or-above finding; keep evidence reproducible and redact credentials or PII.
4. Track fixes in the Remediation and Retest Log until every finding is closed with a documented retest.
