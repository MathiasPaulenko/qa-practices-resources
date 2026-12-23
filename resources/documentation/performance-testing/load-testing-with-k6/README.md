# k6 Load Testing Evidence Pack

Runnable evidence pack for the QAPractices guide [k6 Load Testing Scenarios: What Each Run Proves](https://qapractices.com/documentation/load-testing-with-k6/). It uses k6 v2.4.0 against a deterministic localhost API to show what smoke, load, stress, spike and soak runs actually prove.

**Do not point these scripts at production or shared staging.** Every iteration writes an order. Run the included API locally, then adapt the workload shape to a dedicated performance environment.

## What is inside

| Path | Purpose |
| --- | --- |
| `mock-api.mjs` | Zero-dependency Node practice API on port 4010 with seeded orders, token auth, validation errors, degradation profiles and server-state inspection. |
| `lib/common.js` | Shared authentication, `SharedArray` user loading, three-step order journey, checks and business metrics. |
| `scenarios/smoke-test.js` | Two-VU canary for harness and response-shape correctness. |
| `scenarios/load-test.js` | SLA-oriented ramp to 50 VUs with endpoint, journey and write-rejection thresholds. |
| `scenarios/stress-test.js` | Diagnostic concurrency ramp from 50 to 100 VUs. |
| `scenarios/spike-test.js` | Sudden jump from 5 to 100 VUs, hold, then drain. |
| `scenarios/soak-test.js` | Ninety-second leak canary at 15 iterations/s; not a substitute for an hours-long soak. |
| `scenarios/closed-workload.js` | Closed-model comparison probe with three fixed VUs. |
| `scenarios/open-workload.js` | Open-model comparison probe at 30 iterations/s with a dropped-iteration guard. |
| `scenarios/threshold-fail-smoke.js` | Deliberately impossible `p(95)<1` threshold used to prove exit code 99. |
| `scenarios/auth-per-iteration-probe.js` | Measures the cost of authenticating inside every iteration. |
| `scripts/capture-evidence.mjs` | Runs the suite, compacts raw k6 JSON streams into per-second CSVs, samples soak server state and refreshes evidence charts. |
| `scripts/build-evidence-charts.mjs` | Rebuilds the desktop and mobile evidence SVGs from the committed CSV/JSON artifacts. |
| `reports/` | Versioned terminal output, raw k6 summaries, per-second CSV series for closed/open/soak, soak server-state samples, generated evidence charts and the aggregate evidence summary. |
| `.github/workflows/k6-load.yml` | Pull-request/manual CI gate using Docker, with a real summary artifact and a negative exit-code probe. |

## Requirements

- Node.js 20 or newer. Evidence was captured locally with Node v26.13.1.
- Docker. Evidence was captured with Docker 29.10.1 and image `grafana/k6:2.4.0`.
- No npm dependencies are required.

The practice credentials are `load@qapractices.dev` and `load2@qapractices.dev`, both with password `correct-horse`. They only exist in the localhost API.

## Quick start

Start the API in one terminal:

```bash
node mock-api.mjs
```

Run a smoke test in a second terminal. On Windows and macOS:

```bash
docker run --rm -i -v "${PWD}:/work" -w /work grafana/k6:2.4.0 run --quiet -e BASE_URL=http://host.docker.internal:4010 --summary-export reports/smoke-summary.json scenarios/smoke-test.js
```

On Linux, use the host network instead:

```bash
docker run --rm -i --network host -v "${PWD}:/work" -w /work grafana/k6:2.4.0 run --quiet -e BASE_URL=http://127.0.0.1:4010 --summary-export reports/smoke-summary.json scenarios/smoke-test.js
```

Run the structural checks without Docker:

```bash
npm run verify
```

## Measured evidence

The committed evidence was captured on 2026-12-23 by `npm run capture:evidence`, which resets the API before every scenario and stores both terminal output and `--summary-export` JSON. Numbers are measurements, not universal performance promises; small changes are expected on another machine.

| Probe | Exit | Measured result |
| --- | ---: | --- |
| Smoke | 0 | 260 iterations, 782 requests, HTTP p95 31.4 ms, 100% checks. |
| Auth per iteration | 0 | 216 iterations and 865 requests in the same 10-second shape as smoke's 260 iterations and 782 requests. |
| Load | 0 | 3,933 iterations; orders p95 32.4 ms; create-order p95 31.7 ms; all SLA thresholds passed. |
| Stress | 0 | 10,311 iterations, HTTP p95 32.3 ms, no failed HTTP requests; the run did not reach a server breaking point. |
| Spike | 0 | 7,386 iterations, HTTP p95 32.5 ms after jumping from 5 to 100 VUs. |
| Soak canary | 0 | 1,350 iterations; journey p95 250 ms; server state retained 4,050 payloads / 4,147,200 bytes. |
| Closed workload | 0 | 399 iterations at 11.4 iterations/s when the degrading profile slowed the fixed three-VU pool. |
| Open workload | 0 | 1,051 iterations at 29.6 iterations/s with 0 dropped iterations. |
| Threshold failure | 99 | The impossible `p(95)<1` threshold crossed and k6 exited 99 as expected. |

The important closed-versus-open observation is throughput shape, not a claim that one latency number is universally better. The workload chart makes the mechanism visible: closed throughput falls from roughly 39 iterations/s into single digits after degradation while the fixed pool stays at three VUs; open throughput stays near 30 because the busy pool rises into the teens. The open model also exposes generator failure through `dropped_iterations`.

## Refresh the evidence

With the API already running on port 4010:

```bash
npm run capture:evidence
```

The script runs every scenario, expects the threshold probe to exit 99, writes `reports/evidence-summary.json`, and stores soak state before, during and after the leak canary. For closed/open/soak it captures temporary `--out json` streams, compacts them into `reports/timeseries/*.csv`, deletes the bulky NDJSON and rebuilds `reports/charts/*.svg`. Run `npm run build:charts` after editing the chart renderer without rerunning k6. The JSON files intentionally have no volatile `generatedAt` field, so diffs focus on measured data rather than capture timestamps.

## Discriminable checks

`npm run verify` is designed to fail when the practice oracle is sabotaged. The negative cases are the 401 responses for invalid or missing authentication, the exact `ORDER_ITEMS_INVALID` validation error, and the degradation timing assertion. It also checks that the per-second series, soak-state samples and SVG evidence charts exist and preserve the measured shapes. If one of those behaviors or artifacts is removed or weakened, the verification should turn red; a green run with a broken oracle is not valid evidence.

## CI behavior

`.github/workflows/k6-load.yml` runs on pull requests and manual dispatch only. It starts the practice API, runs the SLA load gate, proves that the negative threshold probe exits 99, and uploads only artifacts generated in the same job. No schedule is enabled, so copying the companion does not create surprise GitHub Actions usage.
