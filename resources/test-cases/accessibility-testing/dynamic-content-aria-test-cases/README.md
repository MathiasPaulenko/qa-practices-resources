# Dynamic Content ARIA Test Cases — Live Region Companion

Companion for [Dynamic Content ARIA Test Cases](https://qapractices.com/test-cases/dynamic-content-aria-test-cases/).

- `live-region-demo.html` — small fixture with a polite save status, an atomic cart summary, and a coalesced progress update.
- `announcement-observer.js` — MutationObserver helper that records writes to a live region.
- `dynamic-content-aria.spec.ts` — Playwright 1.48.0 + `@axe-core/playwright` 4.10.0 checks loaded through `file://`, so no local server is needed.
- `playwright.config.ts` — optional executable-path override for machines that already have a compatible Chromium build.

## Run

```bash
npm install
npx playwright install chromium   # first time
npm test
```

These tests verify DOM timing, attributes, and mutation behavior. They do **not** prove what NVDA, JAWS, or VoiceOver announces. After they pass, run the manual screen reader matrix from the resource.

To see the point of TC-001, move `<div id="save-status">` so it is created only after the Save click. The browser test will fail because the locator no longer exists during initial render — the same class of timing bug that often produces silence in a real screen reader.
