# Data Encryption & Privacy Testing

Data encryption and privacy controls protect sensitive information from unauthorized access. Use this checklist to verify encryption and privacy compliance.

- [ ] Verify all data in transit is encrypted using TLS 1.2 or higher with strong cipher suites.
- [ ] Confirm sensitive data at rest is encrypted using AES-256 or equivalent strong algorithms.
- [ ] Test that encryption keys are managed in a secure key management system (KMS) and rotated regularly.
- [ ] Validate that passwords are hashed using bcrypt, scrypt, or Argon2 — never MD5 or SHA1.
- [ ] Confirm PII is masked or anonymized in logs, error messages, and non-production environments.
- [ ] Test that data retention policies are enforced — old data is purged per compliance requirements.
- [ ] Verify GDPR and CCPA data subject rights — access, deletion, and portability requests are supported.
- [ ] Confirm database connections use encrypted channels and credentials are not hardcoded.
- [ ] Test that backup data is encrypted and access is restricted to authorized personnel only.
- [ ] Validate that sensitive data is not exposed in URLs, query strings, or client-side storage.
