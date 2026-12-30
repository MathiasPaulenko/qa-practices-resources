# API Security Testing Checklist — Companion

Executable release-gate harness for the [API Security Testing Checklist: Executable OWASP Checks](https://qapractices.com/checklists/api-security-testing-checklist-owasp).

## What this is

A dependency-free Node.js lab with two deterministic modes:

- `vulnerable` — the same API with ten intentional failures across object authorization, authentication, mass assignment, rate limiting, function authorization, SSRF, error handling, inventory and webhook verification.
- `fixed` — the same routes with the release-gate controls enabled.

`src/probe.mjs` runs ten black-box probes against both modes. The canonical run fails 0/10 secure-control checks in `vulnerable` mode and passes 10/10 in `fixed` mode. That contrast is the evidence cited by the resource page: the same probe set discriminates the vulnerable build from the fixed build instead of merely illustrating the concepts.

## Files

| File | Contents |
|---|---|
| `src/harness.mjs` | Local API, JWT-like token fixtures, ten probes, CSV writer helpers |
| `src/probe.mjs` | Runs the probes against vulnerable and fixed modes and prints the canonical report |
| `src/write-csv.mjs` | Generates the importable English and Spanish CSVs from the JSON sources |
| `data/checks.json` / `data/checks.es.json` | Thirty release-gate rows covering OWASP API1-API10, in English and Spanish |
| `csv/api-security-testing-checklist-owasp.csv` / `.es.csv` | Generated CSVs with stable ids and tool-import columns |
| `evidence/probe-output.txt` | Versioned output of the canonical probe run |
| `test/harness.test.mjs` | Node test suite for the fixed/vulnerable behavior and CSV formatting |

## Usage

Requires Node.js 20 or newer. No install step is needed.

```bash
npm test
npm run probe
npm run generate:csv
```

`npm test` starts the lab on an ephemeral local port and verifies the security behavior directly. `npm run probe` prints the two-mode report. `npm run generate:csv` rewrites both CSV files from the JSON sources; they stay stable unless the checklist rows change.

## Probe coverage

| Probe | Secure expectation |
|---|---|
| API1-01/API1-02 | User B cannot read or write User A's object |
| API2-01 | Expired and tampered tokens return 401 |
| API3-01 | Mass-assigned `role` is ignored and sensitive fields stay out of the response |
| API4-01 | The sixth rapid request returns 429 with `Retry-After: 2` |
| API5-01 | A regular user cannot call the admin route |
| API7-01 | A loopback metadata URL is blocked before fetch |
| API8-01 | Malformed JSON returns a stable 400 without parser internals |
| API9-01 | The undocumented v0 endpoint is retired |
| API10-02 | An invalid webhook signature returns 401 |

## Discriminable cases for verification

The harness is built to fail when the control fails:

1. Object-owner enforcement: removing the `order.ownerId !== auth.userId` check makes API1-01/API1-02 fail in fixed mode.
2. JWT verification: ignoring the signature or expiry check makes API2-01 fail in fixed mode.
3. Rate limiting: raising the threshold or removing `Retry-After` makes API4-01 fail exactly at the burst probe.
4. Webhook verification: accepting an invalid HMAC makes API10-02 fail.
5. Inventory control: restoring `/v0/users` makes API9-01 fail even though `/v1/openapi.json` still omits it.

## Canonical evidence

`evidence/probe-output.txt` is the canonical record cited by the site. Reproducing the run writes to stdout; refresh that file only deliberately when the harness or expected behavior changes.

The local lab proves the probe logic and expected response shapes. It does not replace staging evidence: use the CSV rows to archive the real endpoint, users, request ids, route diffs and configuration references from your own system.

Site resource: [qapractices.com/checklists/api-security-testing-checklist-owasp](https://qapractices.com/checklists/api-security-testing-checklist-owasp)
