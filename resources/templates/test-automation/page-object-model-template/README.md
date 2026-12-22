# Page Object Model Template — Companion

Runnable Python files for the [Page Object Model Template](https://qapractices.com/templates/page-object-model-template/) on QAPractices.

## Contents

- `pages/base_page.py` — base class owning the driver, explicit waits, navigation, and shared helpers.
- `pages/login_page.py` — completed sample page class (locators + action methods).
- `pages/inventory_page.py` — minimal second page to show fluent navigation.
- `tests/test_login.py` — pytest file exercising the sample through a `login_page` fixture.
- `pages/your_page.py` — blank skeleton to copy for each new page.

## How to use

1. Copy `pages/` and `tests/` into your framework. Requires `selenium>=4.15` and `pytest>=8`.
2. Adjust `BasePage.TIMEOUT` to your app's real render budget.
3. For each new page, copy `your_page.py`, rename the class, declare locators as `(By.X, "selector")` tuples, and write action methods that return `self` or the next page object.
4. Keep assertions in tests; page objects expose state (`error_text()`, `is_loaded()`).
