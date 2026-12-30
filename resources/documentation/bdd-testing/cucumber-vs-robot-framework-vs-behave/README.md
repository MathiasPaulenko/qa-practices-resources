# Cucumber vs Robot Framework vs Behave — Runnable Comparison

Companion resource for [Cucumber vs Robot Framework vs Behave](https://qapractices.com/documentation/cucumber-vs-robot-framework-vs-behave/).

This repository runs the same login contract through three BDD tools against a versioned local Flask API:

- **Cucumber JVM 8.1.0** with REST Assured 7.0.1 and JUnit 6.1.3
- **Robot Framework 7.5.1** with RequestsLibrary 0.9.7
- **Behave 1.3.3** with requests 2.34.2

The comparison is executable, not illustrative. `evidence/run-matrix.json` contains the measured snapshot used by the article, and `evidence/logs/` contains real passing and induced-failure output.

## Contract under test

The API in `api/app.py` exposes:

- `GET /api/v1/health`
- `POST /api/v1/test-users`
- `POST /api/v1/auth/login`
- `GET /api/v1/dashboard`

A test user with email `qa@qapractices.com` and password `ValidPass!2026` logs in, receives a bearer token, and reads a dashboard response containing `Welcome to QA Practices`.

## Structure

```text
api/                 # Flask login API and contract tests
cucumber-jvm/        # Maven project with Cucumber + REST Assured
robot-framework/     # Robot Framework with RequestsLibrary
behave/              # Behave with requests
scripts/             # Measurement and failure-capture script
evidence/            # Canonical measured outputs and generated reports
```

## Prerequisites

- Java 17+ and Maven 3.9+
- Python 3.12+
- One virtual environment for the Python-side tools

## Setup

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows PowerShell
python -m pip install -r api/requirements.txt -r robot-framework/requirements.txt -r behave/requirements.txt
```

Check the API contract before running the BDD suites:

```bash
python -m unittest api.test_app -v
```

## Run the suites

Start the API in one terminal:

```bash
python api/app.py
```

Run Cucumber JVM in another terminal:

```bash
cd cucumber-jvm
mvn test -Dtest=RunCucumberTest
```

Run Robot Framework:

```bash
cd robot-framework
python -m robot --variable BASE_URL:http://127.0.0.1:8080 tests/login.robot
```

Run Behave:

```bash
cd behave
python -m behave features/login.feature
```

## Measurement script

The script starts the API, runs each suite, measures warm-cache execution time, copies generated reports, and captures induced failures:

```bash
python scripts/run_comparison.py --runs 5 --output-root runs/local --experiment-date local --include-failures
```

Normal reproductions must write to `runs/`. The canonical `evidence/` directory is only overwritten during deliberate maintenance:

```bash
python scripts/run_comparison.py --runs 5 --output-root evidence --experiment-date YYYY-MM-DD --include-failures
```

## Measured snapshot

Captured on 2026-12-29 on Windows 11, Python 3.12.10, OpenJDK 21.0.13.1 and Maven 3.9.9. These are five warm-cache local runs of one small scenario, not universal benchmarks. Cucumber includes Maven and JVM startup.

| Tool | Median command time | Direct dependencies | Non-empty glue lines | Human/machine reports in the companion configuration |
| --- | ---: | ---: | ---: | --- |
| Cucumber JVM + REST Assured | 4.893 s | 8 | 55 | 951,044-byte HTML report + 750-byte JUnit XML |
| Robot Framework + RequestsLibrary | 0.471 s | 3 | 0 separate glue lines | 7,777-byte output XML + 244,983-byte log HTML + 248,393-byte report HTML |
| Behave + requests | 0.277 s | 2 | 28 | 980-byte JUnit XML |

## Failure evidence

`evidence/logs/` contains three passing logs and twelve induced-failure logs:

- API down for each tool
- Undefined step in Cucumber and Behave
- Missing RequestsLibrary import in Robot Framework
- Invalid credentials for each tool
- Missing bearer token for each tool

Those files are the source for the debugging comparison in the article. Published evidence normalizes machine-specific paths and hostnames; test behavior, exit codes, timings and report structure are unchanged.

## CI

The executable workflow lives at the repository root in `.github/workflows/bdd-comparison.yml`. It is path-filtered to this companion, starts the Flask API, runs the API contract tests and all three BDD suites, then uploads the generated reports. The old workflow copy inside this directory was removed because GitHub Actions does not execute workflows below `resources/`. On 2026-12-29 the workflow completed successfully locally under `act` 0.2.99; `evidence/ci-act-summary.txt` keeps the relevant transcript lines.

## Versions

| Tool | Version |
| --- | --- |
| Cucumber JVM | 8.1.0 |
| REST Assured | 7.0.1 |
| JUnit | 6.1.3 |
| Maven Surefire | 3.7.0 |
| Robot Framework | 7.5.1 |
| robotframework-requests | 0.9.7 |
| Behave | 1.3.3 |
| requests | 2.34.2 |
| Flask | 3.1.3 |
