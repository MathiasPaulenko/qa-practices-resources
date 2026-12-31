# Jest vs Vitest vs Mocha: Evidence Companion

Companion resource for [Jest vs Vitest vs Mocha: Evidence You Can Run](https://qapractices.com/documentation/unit-testing-frameworks-comparison).

This is a greenfield decision harness, not a feature demo. It runs the same observable behavior under Jest 30.5.2, Vitest 5.1.2, and Mocha 12.0.3, then records setup cost, behavior probes, negative controls, and process timings as versioned JSON.

## What it proves

- The same smoke behavior passes under all three runners, including async module mocking.
- TypeScript ESM module mocking works in all three stacks, but the operational cost is different: Jest uses `jest.unstable_mockModule`, Vitest uses `vi.mock`, and Mocha needs `tsx` plus `testdouble` loader wiring.
- The runners are discriminating: `negative-control/` contains one intentionally red test per runner, and `npm run verify:negative` passes only when all three runners report that failure.
- The benchmark numbers in `results/greenfield-benchmark.json` come from a generated 500-test suite measured on the recorded machine. They are harness evidence, not a universal performance law.

## Contents

- `src/math.js` and `src/api.js`: native ESM smoke module and async dependency.
- `src/math.test.js`: Jest smoke test with `jest.unstable_mockModule`.
- `src/math.test.ts`: Vitest smoke test with `vi.mock`.
- `src/math.test.mocha.js`: Mocha smoke test with Chai and `testdouble.replaceEsm`.
- `typescript/`: TypeScript transpile and TypeScript ESM module-mocking probes for all three runners.
- `setup-profiles/`: minimal standalone package/config profiles used to calculate setup cost.
- `negative-control/`: intentionally failing tests used to prove each runner can go red.
- `scripts/`: inventory, behavior-probe, negative-control, and benchmark harnesses.
- `results/`: versioned reference artifacts consumed by the article.

## Requirements

- Node.js `^22.12.0`, `^24.0.0`, or `>=26.0.0` (the Vitest 5.1.2 engine range)
- npm

Jest 30.5.2 accepts older Node lines and Mocha 12.0.3 accepts Node 20.19, but the combined harness follows the stricter Vitest gate. Node 20.x is therefore a real constraint for a greenfield Vitest 5 setup, not a theoretical compatibility note.

## Usage

```bash
npm install
npm run verify
```

`npm-shrinkwrap.json` is checked in so `npm install` reproduces the transitive dependency tree, not just the direct versions in `package.json`.

`npm run verify` runs the smoke tests, reruns the behavior probes, checks the negative controls, typechecks the TypeScript probes, and validates that the versioned inventory and benchmark artifacts are present and in sync.

Run one piece at a time:

```bash
npm run test:jest
npm run test:vitest
npm run test:mocha
npm run test:typescript:jest
npm run test:typescript:vitest
npm run test:typescript:mocha
npm run verify:negative
```

Coverage probes are included because coverage is part of the setup cost:

```bash
npm run coverage:jest
npm run coverage:vitest
npm run coverage:mocha
```

## Evidence artifacts

- `results/setup-inventory.json`: mechanical counts from `setup-profiles/`: direct dev dependencies, setup files, non-empty setup lines, scripts, and feature packaging.
- `results/behavior-probes.json`: reference outcomes for TypeScript ESM module mocking, loader warnings, and `tsc --noEmit`.
- `results/greenfield-benchmark.json`: environment, methodology, samples, and medians for a generated suite of 50 files × 10 tests per runner.

The setup inventory check is deterministic. Regenerate it only after reviewing a deliberate setup change:

```bash
npm run record:inventory
npm run verify:artifacts
```

## Benchmark reproduction

```bash
npm run measure
```

The script generates 50 test files per runner, measures one-test process invocations, warms each full suite once, alternates five measured full-suite rounds, then measures a targeted 10-test file. It prints fresh numbers without overwriting the reference artifact.

To intentionally refresh the reference after an environment or version change:

```bash
npm run record:benchmark
```

The benchmark measures wall-clock time per process invocation. It does not measure watch-mode HMR latency, memory, large transforms, DOM environments, or real application setup. That limitation is part of the result.

## Discriminable case for verification

The simplest sabotage is `negative-control/jest.test.js`, `negative-control/vitest.test.ts`, or `negative-control/mocha.test.js`: each asserts that `2 + 2` equals `5`. If a runner or the verification script stops reporting those failures, the harness is no longer discriminating.

A behavior-level sabotage is `typescript/mocha/module-mock.test.ts`: changing `td.replaceEsm('../fixtures/mocked-client.ts')` back to the `.js` specifier makes the probe fail with `ERR_MODULE_NOT_FOUND` in this tsx/testdouble wiring. That failure is intentional evidence of how narrow the Mocha TypeScript ESM path is.
