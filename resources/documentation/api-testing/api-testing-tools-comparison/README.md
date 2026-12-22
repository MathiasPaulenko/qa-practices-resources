# API Client Migration Evidence Pack

Companion resources for the [Postman vs Insomnia vs Bruno migration test](https://qapractices.com/documentation/api-testing-tools-comparison/) on QAPractices.com.

This pack compares collection formats by executing and measuring them, not by repeating vendor feature tables. It starts with one Postman v2.1 checkout contract and checks four claims:

- Postman CLI 1.102.0 can run the migrated Collection v3 YAML directory.
- Bruno CLI 4.4.0 can run the imported OpenCollection YAML collection.
- Inso 13.5.0 can run the canonical Insomnia collection v5 YAML file.
- Newman 6.2.3 cannot load the Postman v3 directory and fails before the first request with `EISDIR`.

It also measures migration fidelity and Git diff noise for one controlled semantic change.

## Contents

| Path | Description |
| --- | --- |
| `server.mjs` | Zero-dependency PayFuse practice API on `http://127.0.0.1:4021`. Implements health, reset, carts, checkout and refunds. |
| `legacy/postman-v2.1/checkout-contract.postman_collection.json` | Source fixture: a four-request chained Postman v2.1 export. |
| `postman/checkout-v3/` | Collection v3 YAML generated with `postman collection migrate` and committed for review. |
| `bruno/checkout/` | OpenCollection YAML imported with `bru import postman`, plus the local environment used by this pack. |
| `insomnia/payfuse-checkout.collection.yaml` | Canonical Insomnia `collection.insomnia.rest/5.0` YAML artifact for the same chain. |
| `environments/local.postman_environment.json` | Localhost environment for the Postman and Newman runs. |
| `scripts/build-postman-v3.mjs` | Rebuilds the committed Postman v3 migration output from the v2.1 export. |
| `scripts/measure-migration.mjs` | Reruns the Postman and Bruno conversions in a temporary directory and compares them with the committed artifacts. |
| `scripts/measure-diff-noise.mjs` | Applies the same header addition inside temporary Git repositories and records `git diff --numstat`. |
| `scripts/setup-inso.mjs` | Downloads the correct Inso 13.5.0 release asset, verifies pinned SHA-256 digests and installs the local binary. |
| `scripts/verify-pack.js` | Starts the API, resets state before each runner, executes the matrix and validates expected outcomes. |
| `results/` | Committed measured outputs: run summary, normalized stdout, JUnit output, migration measurements and diff-noise rows. |
| `.github/workflows/api-client-matrix.yml` | GitHub Actions workflow that reproduces migration, diff measurement and the runner matrix. |

## Requirements

- Node.js 20 or newer. This pack was verified locally with Node.js `v26.13.1` on Windows.
- Postman CLI `1.102.0`, Newman `6.2.3` and Bruno CLI `4.4.0`, pinned in `npm-shrinkwrap.json`.
- Inso `13.5.0`. The binary is not committed. `npm run setup:inso` downloads the correct official asset, verifies the pinned SHA-256 digests of the archive and extracted binary, and installs it under `tools/inso-13.5.0/`.
- Git, used by the diff-noise measurement in temporary repositories.

The official Inso release assets are published in the [Kong Insomnia `core@13.5.0` release](https://github.com/Kong/insomnia/releases/tag/core%4013.5.0). The CI workflow downloads `inso-linux-x64-13.5.0.tar.xz` and verifies its SHA-256 digest before running it.

## Quick start

```bash
npm ci
npm run setup:inso
npm run verify
```

The setup step supports the official x64 assets for Windows, Linux and macOS. It is idempotent: when the installed binary already matches the pinned digest it does not download the asset again.

Manual alternative: download the asset for your platform from the release page, verify its SHA-256 digest yourself, extract it under `tools/inso-13.5.0/` as `inso` on Linux/macOS or `inso.exe` on Windows, or set `INSO_BIN` to the executable:

```bash
INSO_BIN=/path/to/inso npm run verify
```

On Windows PowerShell, set the variable for the invocation instead:

```powershell
$env:INSO_BIN = "C:\path\to\inso.exe"
npm run verify
```

A green run ends with this summary:

```text
verification summary: 3/3 current-format runners passed; Newman v3 negative control failed with the expected EISDIR signature
```

The exact committed run is `results/run-summary.json`. It records command lines, durations, output hashes, expected exit codes, request counts and assertion counts: the three current-format runners execute 4/4 requests and 12/12 assertions, while the Newman control exits 1 before request execution. Durations are audit metadata from single cold CLI runs, not benchmark results.

## What the measurements prove

### Runner matrix

`npm run verify` starts `server.mjs` and waits for `/health`. Before every runner it resets the API, so the chained flow cannot pass because a previous runner left a cart or transaction behind.

The positive commands are:

```bash
postman collection run postman/checkout-v3 \
  -e environments/local.postman_environment.json

bru run -r --env local --reporter-junit results/bruno-junit.raw.xml

inso run collection wrk_payfuse_checkout_contract_tests \
  -w insomnia/payfuse-checkout.collection.yaml \
  --env env_payfuse_base \
  --output results/inso-run.raw.json \
  --includeFullData redact \
  --acceptRisk
```

The Newman control deliberately points at the v3 directory:

```bash
newman run postman/checkout-v3 \
  -e environments/local.postman_environment.json
```

Newman exits 1 with `EISDIR` before executing a request. The control is not there to make Newman look bad; it proves that a red legacy job after migration can be a format loading failure rather than an API regression.

### Migration fidelity

Run the migration measurement directly:

```bash
npm run measure:migration
```

The script performs two fresh conversions in a temporary directory:

```bash
postman collection migrate legacy/postman-v2.1/checkout-contract.postman_collection.json -o <temp>/postman-v3
bru import postman -s legacy/postman-v2.1/checkout-contract.postman_collection.json -o <temp>/bruno-import
```

For Postman, all five generated v3 files must match the committed files after line-ending normalization. For Bruno, the four generated request files must match. The root `opencollection.yml` is allowed to differ only in the intentional local `baseUrl` adaptation from `https://staging.payfuse.internal/api/v1` to `http://127.0.0.1:4021`.

The measured artifact is `results/migration-measurements.json`. It stores file counts, bytes, lines and short hashes. Inso 13.5.0 is documented in the same artifact as having no equivalent Postman-to-Insomnia CLI import command; the Insomnia v5 YAML file is therefore treated as the checked-in canonical artifact and verified by execution.

### Git diff noise

Run the measurement directly:

```bash
npm run measure:diff
```

The script copies each canonical artifact into a temporary Git repository, commits it, adds `X-Client-Version: 2026.1` to all four requests and parses `git diff --numstat`.

Measured rows:

| Format | Files changed | Lines added | Lines deleted |
| --- | ---: | ---: | ---: |
| Postman Collection v3 YAML | 4 | 4 | 0 |
| Bruno OpenCollection YAML | 4 | 8 | 0 |
| Insomnia collection v5 YAML | 1 | 8 | 0 |
| Legacy Postman v2.1 JSON | 1 | 16 | 0 |

The machine-readable rows are in `results/diff-noise.json` and `results/diff-noise.csv`. The script fails if those exact counts drift. The measurement is intentionally narrow: it compares the cost of one realistic edit shape, not every possible merge workflow.

## Discriminating cases

This pack is not green-only evidence. It is designed to fail when the behavior it documents changes:

- `newman-v3-negative-control` must exit 1 and contain the `EISDIR` signature.
- Fresh Postman v3 output must match the committed v3 directory.
- Fresh Bruno request output must match the committed request files.
- Bruno's root collection file may differ only by the documented local `baseUrl` adaptation.
- Diff-noise counts must remain exactly 4, 8, 8 and 16 added lines for the four measured formats.

If one of these controls fails, do not assume the API broke. Inspect whether a tool version changed the conversion, loading or serialization behavior.

## CI

The workflow in `.github/workflows/api-client-matrix.yml` performs the same sequence on Ubuntu:

1. Install pinned Node dependencies with `npm ci`.
2. Download Inso 13.5.0 and verify its SHA-256 digest.
3. Rebuild the Postman v3 artifact.
4. Check migration drift.
5. Measure Git diff noise.
6. Run the full verification matrix.

The workflow assumes this pack is the repository root. In a product repository, copy the artifacts and scripts into your own layout and set `working-directory` explicitly.

## Credentials and boundaries

The bearer token and payment method in the fixtures are harmless practice values for a server that only listens on localhost. They are not real credentials. Do not reuse the pattern as a reason to commit production tokens.

The pack does not compare vendor cloud collaboration, pricing, monitors, mock servers, documentation publishing or performance at scale. Those are real selection criteria, but they are outside the controlled executable evidence measured here.
