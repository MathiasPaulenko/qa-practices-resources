# Postman Best Practices — Governance Evidence Pack

Companion resources for the [Postman Best Practices for QA Teams guide](https://qapractices.com/documentation/postman-best-practices/) on QAPractices.com.

This pack is not a first-request tutorial. It is a small governance laboratory for a Postman v12 suite. It proves four claims that are usually only asserted in best-practice articles:

- the narrowest variable scope wins, and `local` beats `data`;
- a folder that passes only inside a full run has a hidden dependency;
- Newman 6.2.3 still runs v2.1 JSON, but it cannot load the v3 collection directory produced for Postman v12 Native Git workflows;
- export hygiene can be audited with pass/fail checks instead of advice alone.

## Contents

| Path | Description |
| --- | --- |
| `server.mjs` | Zero-dependency practice API on `http://127.0.0.1:4010`. Implements `/health`, `/reset`, `/auth/login`, `/echo` and `/items/:id`. |
| `collections/scope-precedence.postman_collection.json` | Same `scopeProbe` key resolved from global, collection, environment, data and local scopes. |
| `environments/staging.sanitized.json` | Sanitized environment with the practice base URL, credentials placeholder and empty runtime token. |
| `globals.sanitized.json` | Sanitized globals file used by the precedence probe. |
| `data/scope-probe.csv` | One-row data file that supplies `scopeProbe=data-value`. |
| `collections/hidden-dependency-broken.postman_collection.json` | Negative fixture: the item folder depends on a login request in another folder. |
| `collections/hidden-dependency-fixed.postman_collection.json` | Fixed fixture: the dependent folder authenticates itself and passes alone. |
| `collections/legacy-v21.postman_collection.json` | Minimal v2.1 smoke collection used for runner comparison and migration. |
| `collections/native-v3/` | v3 YAML collection generated with `postman collection migrate`; do not edit it by hand. |
| `fixtures/noncompliant-export.postman_collection.json` | Intentionally bad export used to prove that the audit can fail. |
| `scripts/audit-collection.mjs` | Static collection scorecard: hardcoded URLs, missing tests, secret-shaped strings, folder ownership and `{{baseUrl}}` coverage. |
| `scripts/check-exported-secrets.mjs` | High-confidence secret scanner for exported collections, environments and globals. |
| `scripts/verify-pack.js` | Verification harness. Starts the API, runs the runner matrix, checks expected failures and validates the audit outputs. |
| `reports/` | Captured outputs, machine-readable scorecards, the run summary and a deterministic evidence summary. Exit codes and assertion counts are the evidence. |
| `.github/workflows/governance-audit.yml` | Minimal GitHub Actions workflow using the pinned runners. |

## Requirements

- Node.js 20 or newer. This pack was verified locally with Node.js `v26.13.1` and npm `11.20.0`.
- Newman `6.2.3` and Postman CLI `1.102.0`, pinned in `npm-shrinkwrap.json`.
- Postman v12 if you want to inspect the v3 migration in the GUI.

## Quick start

```bash
npm ci
npm run verify
```

A green run ends with output shaped like this:

```text
ok scope-no-data: exit=0, requests=2, assertions=4, failed=0
ok scope-with-data: exit=0, requests=2, assertions=4, failed=0
ok hidden-full: exit=0, requests=2, assertions=3, failed=0
ok hidden-folder: exit=1, requests=1, assertions=2, failed=2
ok hidden-fixed-folder: exit=0, requests=2, assertions=3, failed=0
ok newman-v21: exit=0, requests=1, assertions=2, failed=0
ok postman-cli-v21: exit=0, requests=1, assertions=2, failed=0
ok newman-v3: exit=1
ok postman-cli-v3: exit=0
ok audit-fixed-scorecard: exit=0
ok audit-noncompliant-scorecard: exit=1
ok secret-scan-clean: exit=0
ok secret-scan-noncompliant: exit=1
ok migration-v21-to-v3: exit=0
```

The committed reports are normalized so two identical runs produce byte-identical files: volatile timings are redacted to `N ms`, machine-local paths become `<pack>`, and the runner summary tables are stripped because their width depends on millisecond values — the counts they showed are versioned deterministically in `run-summary.json` and `evidence-summary.md`. Scenario lines stream as each scenario finishes, so a long run never looks hung.

To refresh the committed reports after changing a fixture:

```bash
npm run build:v3
npm run evidence
```

## What the probes prove

### Variable precedence

Run the scope probe without a data file:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/scope-precedence.postman_collection.json \
  -e environments/staging.sanitized.json \
  -g globals.sanitized.json \
  --no-report-events \
  --disable-unicode
```

The first request resolves `scopeProbe` as `environment-value`; the second sets a local value in its pre-request script and resolves `local-value`. The captured output is `reports/scope-no-data-output.txt`.

Run the same collection with `data/scope-probe.csv`:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/scope-precedence.postman_collection.json \
  -e environments/staging.sanitized.json \
  -g globals.sanitized.json \
  -d data/scope-probe.csv \
  --no-report-events \
  --disable-unicode
```

Now the first request resolves `data-value`, while the local override still resolves `local-value`. That is the executable version of the official order: global, collection, environment, data, local — broadest to narrowest.

### Hidden folder dependency

The broken collection passes as a full suite because `01 Setup - acquires shared auth` logs in first. The dependent folder fails alone:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/hidden-dependency-broken.postman_collection.json \
  -e environments/staging.sanitized.json \
  -i "02 Items - dependent reads" \
  --no-report-events \
  --disable-unicode
```

The captured failure is `reports/hidden-folder-output.txt`: the item read returns 401 because no earlier request populated `authToken`. The fixed collection moves authentication into the dependent folder, and `reports/hidden-fixed-folder-output.txt` passes with the same folder selection.

### Newman v2.1 versus Postman CLI v3

`collections/legacy-v21.postman_collection.json` passes under both runners. The interesting split appears after migration:

```bash
node node_modules/postman-cli/bin/postman.js collection migrate collections/legacy-v21.postman_collection.json -o collections/native-v3
```

Newman 6.2.3 cannot load the resulting directory. `reports/newman-v3-output.txt` ends at the real error: `EISDIR: illegal operation on a directory`. Postman CLI 1.102.0 runs the same directory successfully in `reports/postman-cli-v3-output.txt`.

The v3 directory is committed so the failure and the successful run are reproducible without a Postman account. If you change the v2.1 source, regenerate it with `npm run build:v3`; the verifier compares a fresh migration against the committed directory.

### Audit scorecard and secret scan

Run the scorecard against the fixed collection:

```bash
node scripts/audit-collection.mjs collections/hidden-dependency-fixed.postman_collection.json \
  --out reports/audit-scorecard.json
```

It passes 5/5 checks. The intentional negative fixture fails all five in `reports/audit-scorecard-noncompliant.json`: hardcoded URL, missing tests, secret-shaped strings, missing folder owner and zero `{{baseUrl}}` coverage.

`scripts/check-exported-secrets.mjs` is narrower. It looks for high-confidence token shapes in exported JSON and returns exit code 1 when it finds one. The clean fixtures pass; `fixtures/noncompliant-export.postman_collection.json` fails with both `jwt-like-token` and `long-bearer-token` findings.

## Discriminating cases

The harness is designed to fail when the behavior it documents stops being true:

- `hidden-folder` must fail isolated with 401 while `hidden-full` passes.
- `newman-v3` must fail to load the v3 directory while `postman-cli-v3` passes.
- `audit-noncompliant-scorecard` must exit 1 and produce an overall `fail` scorecard.
- `secret-scan-noncompliant` must exit 1 and report the intentional token shapes.

These negative cases are the reason the pack is not green-only theater.

## Credentials and secrets

The login credentials are harmless practice values for a server that only listens on localhost. They are not real secrets. The point of the fixture is to keep exports reviewable: real tokens belong in local values, secure variables or vault-backed shared values, not in a JSON file committed to Git.

## CI

The GitHub Actions workflow installs the pinned dependencies and runs `npm run verify`. It does not need a Postman account because the collections and v3 directory are local files.
