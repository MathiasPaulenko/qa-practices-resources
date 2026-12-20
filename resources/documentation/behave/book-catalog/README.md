# Behave BDD Book Catalog Example

A complete, runnable Behave 1.3.3 example for the [Behave Python tutorial](https://qapractices.com/documentation/behave-bdd-project-setup-guide/).

This project shows the same catalog under four testing layers:

1. **In-memory catalog** — direct Python domain behavior.
2. **HTTP API catalog** — a small `http.server` and a `requests` client.
3. **SQLite catalog** — database-backed BDD with savepoint rollback.
4. **Web UI catalog** — Playwright scenarios against the local UI.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate  # .venv\Scripts\activate on Windows
python -m pip install -r requirements-dev.txt
python -m playwright install chromium  # only needed for @ui scenarios
```

Verified with Python 3.13.17, Behave 1.3.3, requests 2.32.3 and Playwright 1.66.1.

## Run

```bash
# All layers: 13 scenarios, 46 steps when green
python -m behave

# In-memory catalog only
python -m behave --tags="not @api and not @db and not @ui"

# HTTP API
python -m behave --tags="@api"

# SQLite
python -m behave --tags="@db"

# Playwright UI
python -m behave --tags="@ui"
```

The project uses tag expressions v2. Quote expressions in the shell so parentheses and boolean operators survive unchanged.

### CI-friendly reports

```bash
mkdir -p reports
python -m behave --junit --junit-directory=reports/junit --format=json --outfile=reports/behave-report.json
```

`ci/behave.yml` contains the minimal GitHub Actions workflow shown in the guide. Copy it to `.github/workflows/behave.yml` in a standalone repository.

## What proves the suite can fail

- `Scenario: Request a missing book` fails if the API returns `200` or a soft-404 payload instead of the expected missing-book response.
- `Scenario: Search for a missing book` fails if the UI renders a false positive instead of the empty search state.
- The SQLite scenarios fail if availability is stored or read incorrectly, while the savepoint rollback prevents one scenario from passing because another left rows behind.
- The smoke scenario fails if exact-title search stops returning the expected book.

## Project structure

```text
book-catalog/
├── catalog_service.py           # in-memory catalog
├── catalog_db.py                # SQLite catalog
├── book_server.py               # HTTP server for the API and local UI
├── api_client.py                # requests wrapper
├── behave.ini                   # configuration and userdata
├── requirements-dev.txt
├── pyproject.toml
├── ci/
│   └── behave.yml               # minimal GitHub Actions workflow
├── test/
│   └── book_factory.py          # reusable book data factory
└── features/
    ├── environment.py           # unified hooks for all four layers
    ├── book_catalog.feature     # in-memory scenarios
    ├── book_api.feature         # API scenarios
    ├── book_catalog_db.feature  # SQLite scenarios
    ├── book_ui.feature          # Playwright UI scenarios
    └── steps/
        ├── book_catalog_steps.py  # steps for in-memory and SQLite
        ├── api_steps.py           # steps for the API
        └── ui_steps.py            # steps for the UI
```

## Tags

- `@smoke` — quick, representative scenarios.
- `@regression` — extended coverage.
- `@api` — HTTP API scenarios.
- `@db` — SQLite scenarios.
- `@ui` — Playwright browser scenarios.
- `@integration` — switch `context.base_url` to `REAL_API_URL` from `behave.ini`.
