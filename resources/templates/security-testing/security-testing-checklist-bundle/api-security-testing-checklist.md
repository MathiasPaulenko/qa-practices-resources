# API Security Testing

APIs are a primary attack surface in modern applications. For deeper guidance, see the [best security testing tools](/documentation/best-security-testing-tools/).

- [ ] Verify all API endpoints require authentication and authorization checks.
- [ ] Test for broken object level authorization (BOLA) — confirm users cannot access other users' data by ID.
- [ ] Validate API rate limiting and throttling are enforced to prevent abuse and DoS.
- [ ] Test for mass assignment vulnerabilities — confirm API endpoints do not accept unexpected fields.
- [ ] Verify input validation on all API parameters including query strings, headers, and body fields.
- [ ] Confirm API responses do not leak sensitive data or internal error details in production.
- [ ] Test for improper asset management — identify and secure orphaned or undocumented API endpoints.
- [ ] Validate JWT tokens are verified for signature, expiration, and issuer claims.
- [ ] Test CORS configuration to ensure only authorized origins can make cross-origin requests.
- [ ] Confirm API versioning is implemented and deprecated versions are sunset on a schedule.
