# Ejemplo de catálogo de libros con Behave BDD

Ejemplo completo y ejecutable de Behave 1.3.3 para el [tutorial de Behave en Python](https://qapractices.com/es/documentation/behave-bdd-project-setup-guide/).

Este proyecto muestra el mismo catálogo bajo cuatro capas de prueba:

1. **Catálogo en memoria** — comportamiento de dominio en Python directo.
2. **Catálogo vía API HTTP** — un pequeño `http.server` y un cliente `requests`.
3. **Catálogo con SQLite** — BDD respaldado por base de datos con rollback por savepoint.
4. **Catálogo con UI web** — escenarios de Playwright contra la UI local.

## Configuración

```bash
python -m venv .venv
source .venv/bin/activate  # .venv\Scripts\activate en Windows
python -m pip install -r requirements-dev.txt
python -m playwright install chromium  # solo necesario para escenarios @ui
```

Verificado con Python 3.13.17, Behave 1.3.3, requests 2.32.3 y Playwright 1.66.1.

## Ejecutar

```bash
# Todas las capas: 13 escenarios y 46 steps cuando está en verde
python -m behave

# Solo catálogo en memoria
python -m behave --tags="not @api and not @db and not @ui"

# API HTTP
python -m behave --tags="@api"

# SQLite
python -m behave --tags="@db"

# UI con Playwright
python -m behave --tags="@ui"
```

El proyecto usa tag expressions v2. Escribe las expresiones entre comillas para que los paréntesis y operadores booleanos lleguen intactos a Behave.

### Reportes para CI

```bash
mkdir -p reports
python -m behave --junit --junit-directory=reports/junit --format=json --outfile=reports/behave-report.json
```

`ci/behave.yml` contiene el workflow mínimo de GitHub Actions mostrado en la guía. Cópialo a `.github/workflows/behave.yml` en un repositorio independiente.

## Qué demuestra que la suite puede fallar

- `Scenario: Request a missing book` falla si la API devuelve `200` o un payload de soft-404 en vez de la respuesta esperada para un libro ausente.
- `Scenario: Search for a missing book` falla si la UI renderiza un falso positivo en vez del estado vacío de búsqueda.
- Los escenarios SQLite fallan si la disponibilidad se guarda o lee mal, mientras el rollback por savepoint evita que un escenario pase solo porque otro dejó filas.
- El escenario smoke falla si la búsqueda exacta por título deja de devolver el libro esperado.

## Estructura del proyecto

```text
book-catalog/
├── catalog_service.py           # catálogo en memoria
├── catalog_db.py                # catálogo con SQLite
├── book_server.py               # servidor HTTP para la API y la UI local
├── api_client.py                # wrapper de requests
├── behave.ini                   # configuración y userdata
├── requirements-dev.txt
├── pyproject.toml
├── ci/
│   └── behave.yml               # workflow mínimo de GitHub Actions
├── test/
│   └── book_factory.py          # factory reutilizable de libros
└── features/
    ├── environment.py           # hooks unificados para las cuatro capas
    ├── book_catalog.feature     # escenarios en memoria
    ├── book_api.feature         # escenarios de API
    ├── book_catalog_db.feature  # escenarios de SQLite
    ├── book_ui.feature          # escenarios UI con Playwright
    └── steps/
        ├── book_catalog_steps.py  # steps para memoria y SQLite
        ├── api_steps.py           # steps para la API
        └── ui_steps.py            # steps para la UI
```

## Tags

- `@smoke` — escenarios rápidos y representativos.
- `@regression` — cobertura extendida.
- `@api` — escenarios de API HTTP.
- `@db` — escenarios de SQLite.
- `@ui` — escenarios de navegador con Playwright.
- `@integration` — cambia `context.base_url` a `REAL_API_URL` desde `behave.ini`.
