# Jest vs Vitest — Companion

Companion resource for [Jest vs Vitest: Migration Risks You Can Reproduce](https://qapractices.com/documentation/jest-vs-vitest).

This is a small migration laboratory, not a benchmark suite. It proves three things:

1. The same test files can run under Jest 30.5.2 and Vitest 5.1.2.
2. The two runners need different config for the same `@/` alias and ESM code.
3. Jest-to-Vitest migration breakage is observable in executable probes, including cases that fail in one runner and false-green in the other.

## Contents

- `side-by-side/package.json` — pinned runner versions and npm scripts
- `side-by-side/jest.config.js` — Jest 30.5.2 config with a `moduleNameMapper` alias
- `side-by-side/babel.config.cjs` — `@babel/preset-env` so Jest can parse the same ESM files Vitest runs natively
- `side-by-side/vite.config.ts` — Vitest 5.1.2 config sharing the same `@/` alias through `resolve.alias`
- `side-by-side/src/validators.js` — email and password validators
- `side-by-side/src/cart.js` — cart totals and discount logic
- `side-by-side/__tests__/validators.test.js` — identical under both runners
- `side-by-side/__tests__/cart.test.js` — exercises the `@/` alias to prove config parity
- `side-by-side/migration-probes/` — executable probes for migration breakage and behavior changes
- `side-by-side/scripts/verify-side-by-side.mjs` — runs the parity suite and probes, checks deterministic outcomes, and prints fresh timings
- `side-by-side/results/side-by-side-results.json` — fixed reference output for the parity suite; verification does not rewrite it
- `side-by-side/results/migration-probes.json` — versioned expected outcome for every probe run, including commands, exit codes, events and diagnostic excerpts

## Requirements

- Node 22.12+ (Vitest 5 requirement; the recorded run used Node v26.13.1)
- npm

## Usage

```bash
cd side-by-side
npm install

npm run test:jest      # Jest 30.5.2
npm run test:vitest    # Vitest 5.1.2
npm run test:watch     # Vitest HMR-powered watch mode

npm run coverage:jest    # Istanbul instrumentation, HTML in coverage/jest/lcov-report
npm run coverage:vitest  # v8 instrumentation, HTML in coverage/vitest — counters are not directly comparable

npm run verify         # checks outcomes against results/*.json
```

Recorded on 2026-12-16 on Windows x64 with Node v26.13.1: both runners passed 8/8 tests in 2/2 files. Median wall-clock process time over five alternating rounds was 614 ms for Jest and 337 ms for Vitest. Treat those timings as evidence that the comparison runs, not as a universal performance benchmark — the suite is tiny, process startup dominates, and exact timings drift between runs. The JSON keeps that reference run stable; `npm run verify` prints fresh timings instead of overwriting it.

## Migration probes

The probes are excluded from the normal parity suite because they are supposed to expose differences. `npm run verify` executes every run listed in `results/migration-probes.json` and fails if the exit code, outcome, callback/event side effect, command or expected diagnostic message drifts.

| Probe | Observable result |
|---|---|
| `mock-reset-semantics` | Jest passes because `mockReset` discards the implementation. Vitest fails because it restores the original implementation: `AssertionError: expected 'original' to be undefined`. |
| `globals-default` | Jest passes without imports. Vitest fails with `ReferenceError: describe is not defined` when `globals` is false and passes when `globals` is true. |
| `done-callback-timing` | Both runners can exit green, but the marker file exists only after Jest. Vitest may finish before the timer callback runs. |
| `clear-mocks-history` | Jest keeps mock history across tests and passes. Vitest 5.1.2 clears it by default and fails the count assertion; the `clearMocks: false` control passes. |
| `clear-mocks-false-green` | Jest correctly fails the negative assertion because setup called the mock. Vitest clears that history by default and the same negative assertion false-greens; the `clearMocks: false` control goes red again. |
| `mock-state-persistence` | Jest recreates the `mock.mock` state object on `mockClear`, so the identity assertion fails. Vitest keeps the same object reference and passes. |
| `module-factory-shape` | Jest accepts a factory returning the default value directly. Vitest rejects that shape with: `[vitest] vi.mock("./fixtures/greeting.js", factory?: () => unknown) is not returning an object. Did you mean to return an object with a "default" key?` The corrected object-shape factory passes. |
| `hoisting-and-factory-variables` | The unsafe factory-variable pattern fails in both runners because both hoist factories. Vitest adds migration-specific diagnostics. A nested mock registration leaves Jest running against the real implementation in this ESM probe, while Vitest 5 rejects it during transform and tells you to move `vi.mock` to top level. The safe controls pass: lazy closure in Jest, `vi.hoisted` in Vitest. |
| `hook-order-and-teardown` | Both runners pass, but their event logs differ. Jest runs `afterEach` hooks in declaration order and ignores the `beforeEach` teardown return; Vitest reverses after-hooks in stack order and executes the returned teardown. |

Some module-mocking probes use runner-specific filenames. That is intentional: `jest.mock` and `vi.mock` are statically analyzed and hoisted, so a single neutral file cannot express both registrations without turning the probe into indirect noise.

See the guide for the full migration matrix, the decision table, and the production migration story.
