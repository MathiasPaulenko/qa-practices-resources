# Postman Interview Questions — Runnable FinFlow Pack

Companion resources for [Postman Interview Questions: 20 Answers + Runnable CI Pack](https://qapractices.com/documentation/postman-interview-questions/) on QAPractices.com.

FinFlow is a fictional payment API scenario. The pack is real: the collection runs against the local Express mock in this folder, the data files drive Newman iterations, and the refund retry case has both a failing regression mode and a passing fixed mode.

## Contents

| File | Description |
| --- | --- |
| `server/finflow-mock.js` | Local Express 4 mock for auth, payments, refunds and processor webhooks. It binds to `127.0.0.1` only and uses demo credentials. |
| `collections/FinFlow-Payments-v3.json` | Postman v2.1 collection: 5 folders, 6 requests, 16 smoke assertions, chained `login → createPayment → getPayment`, a data-driven payment request, refund retry checks and a signed webhook. |
| `environments/local.json` | Environment for the local mock at `http://127.0.0.1:4010`. |
| `environments/staging.json` | Template environment for a real staging API. Its `finflow.example` URL is a deliberate placeholder, not a runnable service. |
| `data/payments-test-data.csv` | 120 payment rows: valid purchases, invalid currencies, expired tokens and duplicate idempotency keys. |
| `data/refunds-edge-cases.json` | 6 refund rows covering duplicate retries, minimum partial refunds, invalid amounts and expired correlation IDs. |
| `scripts/run-pack.js` | Starts the mock in the required mode, runs Newman, checks expected pass/fail outcomes and writes evidence. |
| `reports/` | Versioned outputs from the verified local run, including `pack-coverage.json`. |
| `.github/workflows/api-tests.yml` | Copyable GitHub Actions template for running the pack in CI. |
| `package.json` / `npm-shrinkwrap.json` | Locked local dependencies: Express 4.22.3 and Newman 6.2.3. |

## Requirements

- Node.js 22 recommended (Node.js 20+ works)
- Newman 6.2.3 is installed locally by `npm ci`; no global install is needed
- Postman v11 or v12 if you want to inspect the collection in the GUI

Security note: Newman 6.2.3 is in maintenance mode and its dependency tree currently has transitive `npm audit` findings. Run this pack only with the trusted files in this repository, keep the mock on `127.0.0.1`, and use the Postman CLI for new automation.

## Quick start

```bash
npm ci
npm run test:pack
```

`test:pack` runs four scenarios:

| Scenario | Expected result | Verified output |
| --- | --- | --- |
| smoke | pass | 6 requests, 16 assertions, 0 failed |
| payments-data | pass | 120 requests, 360 assertions, 0 failed |
| refunds-regression | fail | 2 requests, 8 assertions, 2 failed |
| refunds-fixed | pass | 6 requests, 24 assertions, 0 failed |

The regression failure is intentional. In regression mode, the retry using the duplicate-charge correlation ID returns `422` with `RFN-2025-RETRY`; in fixed mode, the same retry returns `201` with `RFN-2025-OK`. That is the negative control for this pack: if the mock stops reproducing the bug, `npm run test:pack` fails.

To refresh the versioned evidence files:

```bash
npm run evidence
```

This rewrites the text outputs and `reports/pack-coverage.json`.

## Run individual Newman scenarios

Start the mock in one terminal:

```bash
npm run mock
```

The mock defaults to fixed mode. To reproduce the regression manually, start it with the mode variable instead:

```bash
# Linux / macOS
FINFLOW_MODE=regression npm run mock

# Windows (cmd)
set FINFLOW_MODE=regression&& npm run mock

# Windows (PowerShell)
$env:FINFLOW_MODE="regression"; npm run mock
```

Then run a folder in another terminal:

```bash
# 120-row payment data file
npx newman run collections/FinFlow-Payments-v3.json \
  -e environments/local.json \
  --folder "Payment Cases" \
  --iteration-data data/payments-test-data.csv \
  --color off --bail

# refund edge cases
npx newman run collections/FinFlow-Payments-v3.json \
  -e environments/local.json \
  --folder Refunds \
  --iteration-data data/refunds-edge-cases.json \
  --color off --bail
```

The data files are folder-scoped on purpose. Running the whole collection with `-d` would repeat auth, lifecycle and webhook requests once per row. That is a useful interview answer because it shows that data-driven design is not only about file format; it is also about collection structure.

## CI integration

In this repository, `.github/workflows/postman-interview-pack.yml` runs `npm ci` and `npm run evidence` for this resource and uploads `reports/` as an artifact.

The workflow inside this resource folder, `.github/workflows/api-tests.yml`, is the copyable template. Move it to the `.github/workflows/` directory of the repository where you copy this pack. It uses the locked dependencies in `npm-shrinkwrap.json`; it does not install a moving global Newman version.

## Import into Postman

1. Import `collections/FinFlow-Payments-v3.json`.
2. Import `environments/local.json`.
3. Start the mock with `npm run mock`.
4. Select **FinFlow Local Mock** in Postman.
5. Run the collection or individual folders.

The login request stores `auth_token` in the environment. `environments/local.json` also ships the deterministic demo token so folder-only Newman runs can authenticate without first executing the Auth folder.

## Safety notes

This mock is for local interview practice. Do not expose it as a production service, do not reuse its demo credentials, and do not treat the FinFlow incident dates or metrics as empirical production data. They are a composite interview scenario.

## Related resources

- [Postman Interview Questions: 20 Answers + Runnable CI Pack](https://qapractices.com/documentation/postman-interview-questions/)
- [How to Test REST APIs with Postman](https://qapractices.com/documentation/how-to-test-rest-api-postman/)
- [API Testing Guide](https://qapractices.com/documentation/api-testing-guide/)
