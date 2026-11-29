# Form Label Association Test Cases

Runnable Playwright examples for the QAPractices resource [Form Label Association Test Cases](https://qapractices.com/test-cases/form-label-association-test-cases/).

The tests use `page.setContent()` instead of a hosted demo. They cover explicit labels, wrapping labels, `aria-label`, `aria-labelledby`, duplicate IDs, broken references, placeholder-only inputs, and visible/accessible name mismatches.

## Requirements

- Node.js 20 or newer
- npm
- Playwright Chromium browser binary

## Run

```bash
npm install
npx playwright install chromium
npm test
```

Expected result: 8 passing tests.

If Chromium is already installed in a nonstandard location, set `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH` before running the tests.
