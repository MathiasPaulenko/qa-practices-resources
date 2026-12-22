# Plantilla de Page Object Model — Companion

Archivos Python ejecutables para la [Plantilla de Page Object Model](https://qapractices.com/es/templates/page-object-model-template/) de QAPractices.

## Contenido

- `pages/base_page.py` — clase base que gestiona el driver, esperas explícitas, navegación y helpers compartidos.
- `pages/login_page.py` — clase de página de ejemplo completada (localizadores + métodos de acción).
- `pages/inventory_page.py` — segunda página mínima para mostrar navegación fluida.
- `tests/test_login.py` — archivo pytest que ejercita el ejemplo mediante una fixture `login_page`.
- `pages/your_page.py` — esqueleto en blanco para copiar por cada página nueva.

## Cómo usarlo

1. Copia `pages/` y `tests/` en tu framework. Requiere `selenium>=4.15` y `pytest>=8`.
2. Ajusta `BasePage.TIMEOUT` al presupuesto real de render de tu app.
3. Para cada página nueva, copia `your_page.py`, renombra la clase, declara localizadores como tuplas `(By.X, "selector")` y escribe métodos de acción que devuelvan `self` o el siguiente page object.
4. Mantén las aserciones en los tests; los page objects exponen estado (`error_text()`, `is_loaded()`).
