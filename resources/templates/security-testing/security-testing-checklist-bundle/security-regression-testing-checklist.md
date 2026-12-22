# Security Regression Testing

Security regression testing ensures that new code changes do not introduce vulnerabilities or weaken existing security controls. Use this checklist for every release.

- [ ] Verify SAST scans run automatically on every pull request and block merges on critical findings.
- [ ] Confirm DAST scans are executed against the staging environment before each release.
- [ ] Validate dependency scanning (SCA) runs in CI and flags newly disclosed CVEs.
- [ ] Test that security unit tests (e.g., input validation, auth checks) are part of the automated suite.
- [ ] Confirm secrets scanning detects and blocks committed API keys, tokens, and passwords.
- [ ] Verify container image scanning runs before deployment and blocks on critical vulnerabilities.
- [ ] Test that security headers (CSP, HSTS, X-Frame-Options) are verified by automated tests.
- [ ] Confirm TLS certificate validity and expiration are monitored and alerted.
- [ ] Validate that security regression test results are tracked and trended over time.
- [ ] Test that any security fix includes a regression test to prevent reintroduction of the vulnerability.
