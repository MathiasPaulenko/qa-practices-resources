import pytest

from selenium_playground import build_driver


@pytest.fixture(scope="session")
def driver():
    browser = build_driver()
    yield browser
    browser.quit()
