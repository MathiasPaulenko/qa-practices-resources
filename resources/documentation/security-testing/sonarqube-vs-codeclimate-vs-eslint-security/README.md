# SonarQube vs Qlty vs ESLint Security Evidence Companion

This is the runnable evidence project behind the QA Practices comparison of SonarQube Community Build, Qlty, and `eslint-plugin-security`. It is not a secure application. The Express fixture is deliberately vulnerable so the three layers can be measured against the same code instead of compared from vendor feature pages.

The canonical evidence lives in `results/`. Reproduction runs write to `runs/local/` and do not overwrite those files.

## What the fixture plants

The fixture is a small Node.js 26 / Express 5.2.1 application with 147 NCLOC as counted by SonarQube. It contains:

- a SQL query assembled with a JavaScript template string;
- an HTTP value passed across route, service, and repository boundaries before reaching that query;
- reflected HTML interpolation without escaping;
- `eval` used for report formulas;
- a non-literal filename passed to `fs.readFileSync`;
- a filename interpolated into `child_process.exec`;
- a user-controlled object key that `eslint-plugin-security` flags as object injection;
- a safe `Map.get` negative control for the object-injection case;
- two nearly identical maintenance modules to make duplication measurable;
- a fake payment-provider test API key. The value is intentionally invalid and exists only to test secret detection.

## Tool versions measured

| Layer | Version in the evidence run | Role in this project |
|---|---:|---|
| ESLint | 10.17.0 | Local JavaScript static analysis |
| eslint-plugin-security | 4.2.1 | Security-oriented ESLint rules |
| Qlty CLI | 0.683.0 | Orchestrates ESLint, Semgrep, Gitleaks, and duplication smells |
| Semgrep through Qlty | 1.179.0 | Local SAST rules, including the custom rules in `.semgrep.yaml` |
| Gitleaks through Qlty | 8.29.1 | Secret scanning |
| SonarQube Community Build | 26.12.0.136340 | Server-side baseline, duplication metrics, quality gates |
| SonarScanner CLI | 8.5.0.16571 | Scanner used against the temporary Community Build server |

The Sonar evidence uses Docker images `sonarqube:26.12.0.136340-community` and `sonarsource/sonar-scanner-cli:12.5.0.4351_8.5.0`. The uncompressed local image sizes reported by Docker were about 2.40 GB for the server and 1.44 GB for the scanner.

## Headline results

| Evidence point | Result |
|---|---|
| ESLint positive fixture | 4 findings, exit code 1, median 333 ms across three runs |
| ESLint negative control | 0 findings, exit code 0 |
| Qlty check | 7 findings: the 4 ESLint findings, 2 custom Semgrep findings, and 1 Gitleaks finding |
| Qlty smells | 2 duplication findings in the maintenance modules |
| Qlty cold tool setup | 331,532 ms for the first `qlty check` with an empty tool cache |
| Qlty warm feedback | 1,313 ms median for `qlty check`; 1,180 ms median for `qlty smells` |
| SonarQube Community issues | 2 vulnerability issues: `javascript:S1523` for `eval` and `javascript:S5689` for Express version disclosure |
| SonarQube duplication | 2 duplicated blocks and 31.4% duplicated lines reported as measures, not as issues |
| SonarQube scan time | 20,569 ms with the default gate and 19,008 ms with the strict overall-vulnerability gate |
| SonarQube startup | 36,648 ms from fresh container start to `UP` |
| Default Sonar way gate | Passed on the first baseline scan even with the two vulnerabilities present |
| Strict overall gate | Failed because overall vulnerabilities were greater than zero; scanner exit code 3 |

The most important negative result is intentional: none of the three layers reported the cross-file HTTP-to-SQL dataflow in this Community Build fixture. Qlty's custom Semgrep rule did flag the locally visible dynamic SQL construction. SonarQube Community Build also did not report the reflected HTML interpolation case. Treat this as evidence about this fixture and edition, not as a universal proof that those tools can never detect similar defects.

## Repository layout

```text
src/                         deliberately vulnerable Express fixture
negative-control/            safe Map-based object-key control
scripts/run-eslint.mjs       repeated local ESLint measurement
scripts/run-qlty.mjs         Dockerized Qlty measurement with cached tools
scripts/run-sonar-community.mjs  disposable SonarQube server plus scanner harness
scripts/verify-detection-matrix.mjs  parses evidence and builds the matrices
scripts/render-evidence-charts.mjs  deterministic SVG and JSON render of the timing evidence
results/                     canonical evidence committed with the companion
runs/local/                  generated reproduction output; ignored by git
.github/workflows/quality.yml  CI evidence harness for all three layers
```

## Reproduce the measurements

Prerequisites:

- Node.js 26.x and npm;
- Docker running locally;
- enough disk space for the Qlty tool cache and the two Sonar Docker images.

Install the pinned Node dependencies:

```bash
npm ci
```

Run the local ESLint measurement:

```bash
npm run measure:eslint
```

Run Qlty in Docker:

```bash
npm run measure:qlty
```

The first Qlty run is slow because the CLI downloads Node, Python, ESLint, and Semgrep into its cache. Later runs reuse `runs/local/qlty-cache`. If you want to measure cold setup again, delete that generated cache directory first.

Run SonarQube Community Build in Docker:

```bash
npm run measure:sonar
```

The script creates a temporary Docker network and server container, changes the initial admin password inside that disposable server, generates a scanner token, runs default and strict scans, collects the API payloads, and removes the containers and network. No token is written into the repository. Use `--keep` only when you deliberately want to inspect the running server.

## Verify the evidence

Validate the canonical artifacts shipped in `results/`:

```bash
npm run verify
```

Validate a reproduction directory instead:

```bash
npm run verify:runs
```

The verifier checks that the expected positive and negative detections are still true, then writes `detection-matrix.json`, `detection-matrix.csv`, and `timing.csv` into the selected artifact directory.

The timing chart is generated evidence, not a decorative redraw. Regenerate the desktop and mobile SVGs plus their source-hash manifest with `npm run render:charts`; use `npm run verify:charts` in maintenance or CI to fail if the committed SVGs drift from the measured timing JSON files.

## CI harness

`.github/workflows/quality.yml` runs the three measurement scripts side by side. It is an evidence workflow, not a recommended production gate as written:

- `run-eslint.mjs` intentionally reports instead of hiding the nonzero positive-fixture exit;
- `run-qlty.mjs` passes `--no-fail` so SARIF can be collected from a deliberately vulnerable fixture;
- `run-sonar-community.mjs` expects the strict scan to fail the quality gate.

In a real repository, invert that posture: the fixture findings should be fixed, the safe negative control should stay clean, and nonzero quality gates should block the branch.

## Safety note

Do not deploy this application or copy its vulnerable handlers into production code. The secret is fake, but the SQL construction, HTML interpolation, file read, shell command, and `eval` patterns are intentionally unsafe.
