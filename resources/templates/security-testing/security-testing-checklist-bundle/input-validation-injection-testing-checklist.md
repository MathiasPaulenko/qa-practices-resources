# Input Validation & Injection Testing

Injection vulnerabilities remain one of the most common and dangerous attack vectors. Use this checklist to verify all input paths are validated and sanitized.

- [ ] Verify all user inputs are validated on the server side, not just the client.
- [ ] Test SQL injection on all database queries that incorporate user input (form fields, URL params, headers).
- [ ] Confirm parameterized queries or prepared statements are used for all database interactions.
- [ ] Test for cross-site scripting (XSS) — reflected, stored, and DOM-based — across all input vectors.
- [ ] Validate that output encoding is applied to prevent XSS in all rendered user content.
- [ ] Test for OS command injection on any functionality that executes system commands.
- [ ] Confirm XML external entity (XXE) attacks are prevented in all XML parsers.
- [ ] Test for LDAP injection on authentication or search functionality using LDAP.
- [ ] Validate file upload restrictions — file type, size, content validation, and storage isolation.
- [ ] Verify path traversal attacks are prevented on all file access functionality.
