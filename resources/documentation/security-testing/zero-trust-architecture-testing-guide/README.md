# Zero Trust Architecture Testing — Companion

Runnable versions of the snippets from the [Zero Trust Architecture Testing Guide](https://qapractices.com/documentation/zero-trust-architecture-testing-guide/) on QAPractices.

All specs run offline: Playwright intercepts every request and enforces the Zero Trust policy locally, so no real IdP, firewall or cluster is needed. The assertions model what the deny paths must do — port them to your staging policy engine when you have one.

## What's inside

| File | What it covers |
|---|---|
| `tests/privilege-escalation.spec.ts` | Standard-user token gets `403` on admin endpoints; forged `role` claim is rejected |
| `tests/segmentation.spec.ts` | East-west deny: a workload in segment A cannot reach segment B; allowed flow still passes |
| `tests/posture-check.spec.ts` | Unenrolled/unpatched devices are denied even with valid credentials |
| `tests/break-glass.spec.ts` | Emergency path works, alerts on use, and the grant auto-expires |

## Run

```bash
npm install
npx playwright test
```

No environment setup required — the mock policy engine lives inside the specs.
