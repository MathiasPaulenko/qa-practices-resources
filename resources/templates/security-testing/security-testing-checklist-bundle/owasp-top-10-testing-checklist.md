# OWASP Top 10 Testing Checklist

The OWASP Top 10 represents the most critical web application security risks. Use this checklist to verify your application is protected against each category. For deeper guidance, see the [OWASP Top 10 testing guide](/documentation/owasp-top-10-testing-guide-2025/).

- [ ] Verify protection against broken access control — confirm users cannot access resources outside their permission level.
- [ ] Test for cryptographic failures — ensure sensitive data is encrypted in transit and at rest with strong algorithms.
- [ ] Check for injection vulnerabilities (SQL, NoSQL, LDAP, OS command) across all user inputs.
- [ ] Validate that insecure design patterns are identified and mitigated with threat modeling.
- [ ] Confirm security misconfiguration is addressed — default credentials disabled, error messages sanitized, headers set.
- [ ] Test for vulnerable and outdated components — scan dependencies for known CVEs and update regularly.
- [ ] Verify identification and authentication failures — test weak passwords, credential stuffing, and MFA bypass.
- [ ] Check for software and data integrity failures — verify CI/CD pipeline security and unsigned software updates.
- [ ] Test for security logging and monitoring failures — confirm security events are logged and alerts are triggered.
- [ ] Validate server-side request forgery (SSRF) protections on all URL-fetching functionality.
