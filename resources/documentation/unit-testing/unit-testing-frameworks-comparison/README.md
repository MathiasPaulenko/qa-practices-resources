# Jest vs Vitest vs Mocha: Evidence Companion

Companion resource for [Jest vs Vitest vs Mocha: Evidence You Can Run](https://qapractices.com/documentation/unit-testing-frameworks-comparison).

This is a greenfield decision harness, not a feature demo. It runs the same observable behavior under Jest 30.5.2, Vitest 5.1.2, and Mocha 12.0.3, then records setup cost, behavior probes, negative controls, and process timings as versioned JSON.

## What it proves

- The same smoke behavior passes under all three runners, including async module mocking.
- TypeScript ESM module mocking works in all three stacks, but the operational cost is different: Jest uses `jest.unstable_mockModule`, Vitest uses `vi.mock`, and Mocha needs `tsx` plus `testdouble` loader wiring.
- The runners are discriminating: `negative-control/` contains one intentionally red test per runner, and `npm run verify:negative` passes only when all three runners report that failure.
- The benchmark numbers in `results/greenfield-benchmark.json` come from a generated 500-test suite measured on the recorded machine. They are harness evidence, not a universal performance law.
- Node engine ranges are enforced at install time, not runtime: under a real Node 20.20.2 binary, Vitest 5.1.2 executes its probes outside the declared range, while `npm install --engine-strict` hard-fails with `EBADENGINE` on exactly `vitest@5.1.2` and `testdouble@4.1.0`.
- Install footprint inverts the dependency-count intuition: Vitest installs the fewest packages but the most bytes, Jest the most files, and the assembled Mocha profile is the lightest on disk.
- Watch-mode feedback is not equally truthful: Vitest reruns only the invalidated file, Jest reruns everything, and Mocha's serial ESM reruns execute zero tests and never report a deliberately broken assertion — while the opt-in `--parallel` watch re-executes in fresh workers and does report it.

## Contents

- `src/math.js` and `src/api.js`: native ESM smoke module and async dependency.
- `src/math.test.js`: Jest smoke test with `jest.unstable_mockModule`.
- `src/math.test.ts`: Vitest smoke test with `vi.mock`.
- `src/math.test.mocha.js`: Mocha smoke test with Chai and `testdouble.replaceEsm`.
- `typescript/`: TypeScript transpile and TypeScript ESM module-mocking probes for all three runners.
- `typecheck-blind/`: a module with a deliberate `TS2322` type error plus one test per runner — the counterexample proving that runner execution is not typechecking.
- `setup-profiles/`: minimal standalone package/config profiles used to calculate setup cost.
- `negative-control/`: intentionally failing tests used to prove each runner can go red.
- `scripts/`: inventory, behavior-probe, negative-control, benchmark, Node 20 probe, install-footprint, and watch-feedback harnesses.
- `results/`: versioned reference artifacts consumed by the article.

## Requirements

- Node.js `^22.12.0`, `^24.0.0`, or `>=26.0.0` (the Vitest 5.1.2 engine range)
- npm

Jest 30.5.2 accepts older Node lines and Mocha 12.0.3 accepts Node 20.19, but the combined harness follows the stricter Vitest gate. The Node 20 probes measure where that gate actually bites: Vitest 5.1.2 executes fine on Node 20 outside its declared range, but strict installs hard-fail before any test exists — so the constraint is real for CI even when casual execution appears to work.

## Usage

```bash
npm install
npm run verify
```

`npm-shrinkwrap.json` is checked in so `npm install` reproduces the transitive dependency tree, not just the direct versions in `package.json`.

`npm run verify` runs the smoke tests, reruns the behavior probes, checks the negative controls, typechecks the TypeScript probes, and validates that all six versioned artifacts are present and in sync.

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
- `results/behavior-probes.json`: reference outcomes for TypeScript ESM module mocking, loader warnings, `tsc --noEmit`, and the typecheck-blindness counterexample: a module with a deliberate TS2322 error that all three runners execute green while `tsc` rejects it.
- `results/greenfield-benchmark.json`: environment, methodology, samples, and medians for a generated suite of 50 files × 10 tests per runner.
- `results/node20-runtime-probes.json`: runtime and install probes executed under a pinned Node 20.20.2 binary, including `--engine-strict` outcomes and the testdouble wiring comparison.
- `results/install-footprint.json`: per-profile installed bytes, file counts, package counts, and warm-cache install times over three rounds each.
- `results/watch-feedback.json`: save-to-rerun latencies, per-round rerun scopes, and broken-assertion integrity outcomes for each runner's watcher, including Mocha's opt-in `--parallel` variant.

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

The benchmark measures wall-clock time per process invocation. It does not measure memory, large transforms, DOM environments, or real application setup. That limitation is part of the result.

## Node 20 probe reproduction

```bash
npm run probe:node20
```

The script installs pinned Node 20.20.2 and npm 11.20.0 into `.probe-cache/` (git-ignored, nothing touches your system Node), then runs seven runtime probes and six install probes under that binary: smoke tests, TypeScript ESM module mocking with both the deprecated `--loader` wiring and the modern `module.register` wiring, c8 coverage, and `--engine-strict` installs of each setup profile. `--print` shows fresh results without overwriting the reference artifact; `npm run record:node20` refreshes it after a deliberate change.

## Install footprint reproduction

```bash
npm run measure:footprint
```

Installs each setup profile fresh three times into temporary directories, then walks `node_modules` for bytes, file counts, and package counts. `npm run record:footprint` refreshes the reference artifact.

## Watch feedback reproduction

```bash
npm run measure:watch
```

Generates a 60-test suite, starts each runner's watcher, appends a comment to one test file, and measures milliseconds from save to completed rerun over five rounds. Then it flips one assertion so it must fail and records whether the runner ever reports it — the integrity probe that exposes Mocha's zero-test serial ESM reruns. Mocha is measured twice: once exactly as the setup profile ships it, and once with the opt-in `--parallel` flag, whose fresh worker processes dodge the ESM module cache and report the failure — at the cost of re-executing every file per rerun. The harness is non-interactive, so Vitest runs with an explicit `--watch` flag and Jest with `--watchAll`; both deviations are recorded in the artifact. `npm run record:watch` refreshes the reference.

## Discriminable case for verification

The simplest sabotage is `negative-control/jest.test.js`, `negative-control/vitest.test.ts`, or `negative-control/mocha.test.js`: each asserts that `2 + 2` equals `5`. If a runner or the verification script stops reporting those failures, the harness is no longer discriminating.

A behavior-level sabotage is `typescript/mocha/module-mock.test.ts`: changing `td.replaceEsm('../fixtures/mocked-client.ts')` back to the `.js` specifier makes the probe fail with `ERR_MODULE_NOT_FOUND` in this tsx/testdouble wiring. That failure is intentional evidence of how narrow the Mocha TypeScript ESM path is.
