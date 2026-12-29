# Authentication Testing Checklist — Companion

Executable release-gate oracles for the [Authentication Testing Checklist](https://qapractices.com/checklists/authentication-checklist).

## What this is

One Playwright spec, eight tests — one verifiable oracle per checklist area — executed against the live, seed-deterministic [QAPractices playground](https://qapractices.com/playground). The 2026-12-29 verification run passed 8/8 with Playwright 1.66.1 in about 50 seconds.

| Oracle | Checklist area | Scenario |
|---|---|---|
| Login errors are byte-identical for unknown user and wrong password | Login and access | `login-mfa/sign-in-flow` |
| Three wrong OTP codes drain the attempt counter and lock the factor | MFA and recovery | `login-mfa/sign-in-flow` |
| Remember-me moves the session from sessionStorage to localStorage | Session after login | `auth/remember-me` |
| A completed reset kills the old password, the token and every session | Password lifecycle | `auth/password-reset` |
| A callback with foreign state is rejected even carrying a code | OAuth, SSO and tokens | `auth/oauth-dance` |
| Admin actions are absent from the DOM for lesser roles — not hidden | Attack surface | `auth/roles` |
| An expired session returns to login with `returnTo` and resumes after re-auth | Session after login | `auth/session-expiry` |
| Correct credentials on a pending account are rejected until confirmation | Password lifecycle | `auth/registration` |

## Files

| File | Contents |
|---|---|
| `tests/release-gate.spec.ts` | The eight-oracle Playwright suite |
| `evidence/playwright-output.txt` | Captured output of the canonical 8/8 verification run |
| `capture/capture-lockout-video.spec.ts` | Recording script for the lockout-sequence video published on the resource page |
| `capture/capture-remember-me-video.spec.ts` | Recording script for the remember-me storage-boundary video |
| `capture/capture-roles-video.spec.ts` | Recording script for the role-based DOM-absence contrast video |
| `playwright.capture.config.ts` | Separate config for video capture — not part of the verification run |

## Usage

```bash
npm install
npx playwright install chromium
npm test
```

The suite runs against the production playground — no local server, no credentials, no inbox. Every scenario is deterministic by URL seed (`?seed=42`), so a green run today means the same assertions tomorrow.

## Measured mechanics worth knowing

- **OTP retries are rate-limited before they reach the verifier.** Submissions spaced under 3000 ms get a 429-style rejection and never consume an attempt — the suite waits 3100 ms between wrong codes because the first probe run proved that faster loops cannot trigger the lockout at all. A lockout without that throttle is brute-forceable in parallel; this is the detail the resource page cites.
- The lockout is timed: three consumed attempts produce a 30-second lock state during which submits are ignored.
- Session invalidation is lazy on the victim's side: the pre-reset session does not die visibly — the workspace discovers it on the next interaction, the same oracle as an API token rejected on its next call.

## Discriminable cases for verification

The suite is built to fail when the behavior fails — these are the cases a verifier can sabotage:

1. **Enumeration parity** compares the two error texts byte for byte; any divergence in the scenario's error handling fails the test.
2. **DOM absence** uses `toHaveCount(0)`, not visibility checks; rendering the admin actions hidden instead of absent fails the test.
3. **State correlation** injects attacker-controlled state/nonce through `postMessage`; accepting it — or rejecting the legitimate popup flow — fails the test.
4. **Lockout** depends on attempts being consumed per wrong code; a scenario that stops decrementing, or that counts rate-limited retries as attempts, fails the test.

## Canonical evidence

`evidence/playwright-output.txt` is the canonical record the site cites. Reproducing the run writes to Playwright's own output instead of overwriting it; refreshing the canonical file is a maintenance operation, done deliberately.

Site resource: [qapractices.com/checklists/authentication-checklist](https://qapractices.com/checklists/authentication-checklist)
