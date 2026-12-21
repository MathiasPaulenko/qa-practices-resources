# How to Test REST APIs with Postman — Companion Resources

Companion resources for the [How to Test REST APIs with Postman guide](https://qapractices.com/documentation/how-to-test-rest-api-postman/) on QAPractices.com.

This pack is deliberately split in two:

- `jsonplaceholder-smoke.postman_collection.json` proves what JSONPlaceholder can and cannot tell you. It is green because its assertions encode the limitations instead of pretending they do not exist.
- `local-api-workflow.postman_collection.json` exercises real authentication, persistence, validation, negative responses and data-driven cases against the deterministic practice API in `practice-api/server.mjs`.

## Contents

| Path | Description |
| --- | --- |
| `practice-api/server.mjs` | Zero-dependency Node.js practice API on `http://127.0.0.1:4020`. Implements login, CRUD, reset, 400/422 validation, 401 auth failures, 404s and deterministic seeded data. |
| `collections/jsonplaceholder-smoke.postman_collection.json` | Five-request smoke collection against JSONPlaceholder, including executable proof that writes are not persisted and invalid payloads are accepted. |
| `collections/local-api-workflow.postman_collection.json` | Main workflow collection: reset, login, authenticated CRUD, negative checks and data-driven validation. |
| `environments/local.postman_environment.json` | Environment for the local practice API. |
| `environments/jsonplaceholder.postman_environment.json` | Environment for the public smoke collection. |
| `data/user-update-cases.json` | Five-row JSON data file for data-driven `PUT /users/2` validation. |
| `examples/*.js` | Teaching snippets. `scripts/build-collections.mjs` embeds them into the collections, so the page and the executable asset cannot drift silently. |
| `scripts/verify-pack.js` | Verification harness. Starts the API, runs both runners, runs the data file, and checks two intentional sabotage modes. |
| `scripts/generate-evidence-matrix.mjs` | Regenerates the verification-matrix SVGs from `reports/pack-coverage.json`; no chart value is written by hand. |
| `.github/workflows/api-tests.yml` | Minimal GitHub Actions workflow using the pinned runners. |
| `reports/` | Captured runner output from the verified pack, the machine-readable coverage matrix and its SVG rendering. Timings vary by machine; statuses and assertion counts are the evidence that matters. |

## Requirements

- Node.js 20 or newer. This pack was verified locally with Node.js `v26.13.1` and npm `11.20.0`; the CI workflow pins Node.js 20.
- Newman `6.2.3` and Postman CLI `1.97.2`, pinned in `npm-shrinkwrap.json`.
- Postman v12 if you want to import and run the collections in the GUI.

## Quick start

```bash
npm ci
npm run verify
```

`npm run verify` rebuilds the collections from `examples/`, starts the practice API on port `4020`, runs the workflow with Newman and the Postman CLI, runs the five-row data file, and checks that the assertions fail in the intended sabotage modes. A green run ends with output shaped like this:

```text
ok newman-fixed: exit=0, requests=11, assertions=17, failed=0
ok postman-cli-fixed: exit=0, requests=11, assertions=17, failed=0
ok newman-data-driven: exit=0, requests=10, assertions=15, failed=0
ok postman-cli-data-driven: exit=0, requests=10, assertions=15, failed=0
ok newman-broken-validation: exit=1, requests=8, assertions=12, failed=2
ok newman-broken-persistence: exit=1, requests=5, assertions=8, failed=1
```

To refresh the text reports and the visual verification matrix in `reports/`:

```bash
npm run evidence
```

## Run the API and collections manually

Start the API in one terminal:

```bash
npm run api
```

Run the main workflow in another terminal with the current runner:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/local-api-workflow.postman_collection.json \
  -e environments/local.postman_environment.json \
  --no-report-events \
  --disable-unicode
```

The legacy Newman equivalent is:

```bash
node node_modules/newman/bin/newman.js run collections/local-api-workflow.postman_collection.json \
  -e environments/local.postman_environment.json \
  --reporters cli \
  --color off
```

Run only the data-driven folder with the JSON data file:

```bash
node node_modules/postman-cli/bin/postman.js collection run collections/local-api-workflow.postman_collection.json \
  -e environments/local.postman_environment.json \
  -i "03 Data-Driven Validation" \
  -d data/user-update-cases.json \
  --no-report-events
```

For Newman, replace `-i "03 Data-Driven Validation"` with `--folder "03 Data-Driven Validation"`.

## JSONPlaceholder smoke evidence

The public smoke collection depends on network access and on a service you do not control, so it is not part of CI verification. Run it when you want to reproduce the tutorial evidence:

```bash
node node_modules/newman/bin/newman.js run collections/jsonplaceholder-smoke.postman_collection.json \
  -e environments/jsonplaceholder.postman_environment.json \
  --reporters cli \
  --color off
```

The captured run in `reports/jsonplaceholder-smoke-output.txt` executed 5 requests and 7 assertions with 0 failures. Its important lines are not the passes themselves: `POST /users` returned 201, `GET /users/11` returned 404, an invalid email still returned 201, `POST /login` returned 404, and the first GET took 1434 ms. That is the limit of JSONPlaceholder as a test oracle.

## Discriminating cases

The harness is not green-only theater. `practice-api/server.mjs` accepts two sabotage modes through `PRACTICE_API_MODE`:

- `broken-validation` makes `POST /users` accept `invalid-email` with 201. The negative test must fail with `expected response to have status code 422 but got 201`.
- `broken-persistence` accepts the create request but does not store the user. The read-after-write test must fail with `expected response to have status code 200 but got 404`.

`scripts/verify-pack.js` expects those failures and fails itself if the assertions stop noticing them.

## Notes on the runners

Newman 6.2.3 is included only as a legacy comparison. Postman's own v12 documentation says Newman will not receive updates or fixes. Its transitive dependency tree also produces npm audit findings; do not treat it as a fresh dependency for a new production pipeline. The Postman CLI path is the current runner and the one used first in the workflow.

The `.test` domain in user emails is reserved for testing. These messages are JSON payloads inside a local API or a public echo-like service; no email is sent.

## Related resources

- [How to Test REST APIs with Postman](https://qapractices.com/documentation/how-to-test-rest-api-postman/)
- [Postman Test Scripts Cheat Sheet](https://qapractices.com/documentation/postman-test-scripts-cheat-sheet/)
- [Postman Collection Testing Template](https://qapractices.com/templates/postman-collection-testing-template/)
- [REST API Test Cases](https://qapractices.com/test-cases/rest-api-test-cases/)
