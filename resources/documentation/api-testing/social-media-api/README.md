# Social Media API Testing — Companion

Runnable versions of the snippets from the [Social Media API Testing Guide](https://qapractices.com/documentation/social-media-api/) on QAPractices.

Tests run fully offline: Playwright intercepts platform calls, so no real Meta/X/LinkedIn credentials are needed. Set `META_APP_SECRET` only if you want to exercise signature verification with a real secret value — the default test secret works fine.

## What's inside

| File | What it covers |
|---|---|
| `tests/rate-limit.spec.ts` | Client backs off on `429` + `Retry-After` instead of hammering |
| `tests/webhook-signature.spec.ts` | `X-Hub-Signature-256` HMAC verification — valid, tampered, wrong secret |
| `tests/webhook-handshake.spec.ts` | Meta `GET` subscription challenge echoes `hub.challenge` |
| `tests/pagination.spec.ts` | Cursor pagination walks `paging.next` until exhausted |

## Run

```bash
npm install
npx playwright test
```

`META_APP_SECRET=test-secret` is already the fallback in the specs — no env setup required for local runs.
