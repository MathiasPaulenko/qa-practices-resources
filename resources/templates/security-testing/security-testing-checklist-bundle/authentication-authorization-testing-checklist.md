# Authentication & Authorization Testing

Authentication and authorization are the front line of application security. For deeper guidance, see the [SAST vs DAST vs IAST explained](/documentation/sast-vs-dast-vs-iast-explained/).

- [ ] Verify password policies enforce minimum length, complexity, and breach-database checks.
- [ ] Test account lockout after repeated failed login attempts to prevent brute-force attacks.
- [ ] Confirm multi-factor authentication (MFA) is implemented and cannot be bypassed.
- [ ] Validate session tokens are generated using cryptographically secure random values.
- [ ] Test role-based access control (RBAC) to confirm users access only authorized resources.
- [ ] Verify privilege escalation is not possible by modifying request parameters or tokens.
- [ ] Confirm password reset flows use time-limited, single-use tokens sent to verified channels.
- [ ] Test "remember me" functionality does not store credentials in plaintext or insecure cookies.
- [ ] Validate OAuth and OpenID Connect flows follow specification and use PKCE where applicable.
- [ ] Verify account deletion or deactivation revokes all active sessions and tokens immediately.
