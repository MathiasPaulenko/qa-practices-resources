# Mobile App Security Testing

Mobile applications face unique security challenges including device storage, code reverse engineering, and insecure communications. Use this checklist for mobile app security testing.

- [ ] Verify sensitive data is stored in the iOS Keychain or Android Keystore — not in plaintext preferences.
- [ ] Confirm the app does not log sensitive information to console or crash reporting services.
- [ ] Test that certificate pinning is implemented to prevent man-in-the-middle attacks.
- [ ] Validate the app binary is obfuscated and hardened against reverse engineering.
- [ ] Confirm deep links and custom URL schemes are validated and cannot be hijacked.
- [ ] Test that the app enforces root/jailbreak detection and refuses to run on compromised devices.
- [ ] Verify WebView components do not allow JavaScript injection or insecure content loading.
- [ ] Confirm third-party SDKs and libraries are scanned for known vulnerabilities.
- [ ] Test that local authentication (biometrics, PIN) is enforced for accessing sensitive features.
- [ ] Validate the app communicates only with trusted backend endpoints over HTTPS.
