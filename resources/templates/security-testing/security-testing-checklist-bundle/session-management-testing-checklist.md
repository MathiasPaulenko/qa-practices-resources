# Session Management Testing

Session management vulnerabilities allow attackers to hijack or predict user sessions. Use this checklist to verify session handling is secure.

- [ ] Confirm session IDs are generated using cryptographically secure random number generators.
- [ ] Verify session IDs are sufficiently long (at least 128 bits) to resist brute-force guessing.
- [ ] Test that session IDs are rotated after login and privilege level changes.
- [ ] Validate session timeouts are configured and enforced after inactivity (e.g., 15-30 minutes).
- [ ] Confirm the `HttpOnly` flag is set on session cookies to prevent JavaScript access.
- [ ] Verify the `Secure` flag is set so session cookies are only transmitted over HTTPS.
- [ ] Test that the `SameSite` attribute is configured to prevent cross-site request forgery (CSRF).
- [ ] Validate session termination on logout — confirm the session is invalidated server-side, not just client-side.
- [ ] Test for session fixation by verifying the session ID changes after authentication.
- [ ] Confirm concurrent session limits are enforced to prevent session sharing abuse.
