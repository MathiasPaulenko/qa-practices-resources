# Service Worker Test Cases: Web Push & Lifecycle — Companion

Companion for [Service Worker Test Cases: Web Push & Lifecycle](https://qapractices.com/test-cases/web-notification-service-worker-testing/) ([versión en español](https://qapractices.com/es/test-cases/web-notification-service-worker-testing/)).

## What's inside

- `sw.js` — a real fixture service worker implementing the handlers the article tests: `install` precache, `activate` cache purge + `clients.claim()`, `fetch` offline fallback, `push` → `showNotification` inside `waitUntil`, `notificationclick` routing, and `notificationclose` analytics.
- `index.html`, `app.js`, `app.css`, `offline.html`, `serve.mjs` — the controlled visual fixture and static server that expose service-worker control, scope, push-oracle state, cached shell entries and the offline fallback in a browser.
- `tests/sw-push.spec.js` — the Playwright/CDP harness. It captures `registrationId` from `ServiceWorker.workerRegistrationUpdated` by matching `scopeURL`, delivers real synthetic push messages with `ServiceWorker.deliverPushMessage`, checks the malformed-payload fallback and verifies controlled offline navigation.
- `sw_lifecycle.py` — stdlib-only model of the lifecycle states and push pipeline: first registration activation, update waiting state, insecure-context refusal, install precaching, cache purge on activate, stuck-update detection, push payload validation, 410 subscription expiry, and opt-out cleanup.
- `tests/test_sw_lifecycle.py` — pytest suite; each test is named after the `TC-xx` it covers so a failure points straight at the scenario.
- `evidence/playwright-cdp-run.txt` and `evidence/pytest-lifecycle-run.txt` — normalized transcripts of the browser and model proofs; durations are replaced so the files are stable between runs.
- `evidence/visual/` — reproducible browser evidence: desktop/mobile WebP captures, a short mp4 of the CDP-push sequence and a JSON manifest with browser/version data, observed state, source hashes and artifact hashes.

## Run

Python 3.11+ and Node.js 20+ are enough:

```bash
python -m pip install -r requirements.txt
npm install
npx playwright install chromium
npm run test:model
npm run test:browser
```

Regenerate the normalized transcripts after changing the harness:

```bash
npm run proof
```

Regenerate the visual evidence when the fixture UI or browser oracle changes. This command also needs `ffmpeg` and `ffprobe` on `PATH`:

```bash
npm run proof:visual
```

## Measured browser boundary

The browser project uses `channel: 'chromium'` on purpose. Measured on this machine with Playwright 1.66.1, the default headless shell reports `Notification.permission === 'denied'` even after `grantPermissions(['notifications'])`; `showNotification` then throws `No notification permission has been granted for this origin`. Full headless Chromium honors the grant. That distinction decides whether the CDP push test exercises the real handler or fails for the wrong reason.

`ServiceWorker.deliverPushMessage` is Chromium-only and does not need a push subscription, VAPID key or push service. It injects the message from the event onward, which is exactly the application-owned part of the pipeline. Provider delivery, encryption and subscription expiry stay outside this harness.

## Discrimination hooks

The harness is meant to fail when the behavior it certifies is removed:

- Remove `cache.addAll(SHELL)` from `install` and `TC-09/10` fails because the shell is not precached.
- Change the malformed-payload default in the `push` handler and `TC-05` fails on the `New update` fallback.
- Remove the offline `catch` branch in `fetch` and `TC-14` fails instead of serving `offline.html`.
- Remove or rename the `push-rendered` `postMessage` oracle and the CDP delivery tests time out even though the push event still fires.

In the Python model, `handle_push(..., wait_until=False)` is the negative control for a worker that can be terminated before `showNotification` resolves.

## Notes

- The first service worker registration activates after installation; it does not wait for a nonexistent incumbent. Waiting belongs to updates while an older worker is active. The pytest suite encodes that distinction because getting it wrong makes update tests impossible to interpret.
- On iOS, web push only works for PWAs installed to the Home Screen on iOS 16.4+ — see TC-18 in the article.
