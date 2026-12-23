# Unit Testing Frameworks Comparison — Companion

Companion resource for [Unit Testing Frameworks Comparison](https://qapractices.com/documentation/unit-testing-frameworks-comparison).

## Contents

- `src/math.js` — Module under test (native ESM)
- `src/api.js` — Async dependency mocked by the Jest and Vitest examples
- `src/math.test.js` — Jest 30.5.x native-ESM test with `jest.unstable_mockModule`
- `src/math.test.ts` — Vitest 5.x test with `vi.mock` for module mocking
- `src/math.test.mocha.js` — Mocha 12.x + Chai 6.x + Sinon 22.x test
- `package.json` — Pinned dev dependencies and verification scripts

## Requirements

- Node.js 22.12+ (required by Vitest 5.x)
- npm

Verified with Jest 30.5.2, Vitest 5.1.2, Mocha 12.0.3, Chai 6.3.0, and Sinon 22.1.0.

## Usage

```bash
npm install
npm run verify
```

Run one framework at a time:

```bash
npm run test:jest
npm run test:vitest
npm run test:mocha
```

The Jest file uses `unstable_mockModule` because the companion runs as native ESM; that is the executable form of the guide's conceptual `jest.mock` example. See the comparison guide for the trade-offs between frameworks.
