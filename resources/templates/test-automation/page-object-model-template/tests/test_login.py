"""Sample test file — assertions live here, never in page objects."""

import pytest
from selenium import webdriver

from pages.login_page import LoginPage

BASE_URL = "https://your-app-under-test"  # point at staging, never prod


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    with webdriver.Chrome(options=options) as d:
        yield d


@pytest.fixture
def login_page(driver):
    return LoginPage(driver, base_url=BASE_URL)


def test_valid_login_reaches_inventory(login_page):
    inventory = login_page.open().login("standard_user", "secret_sauce")
    assert inventory.is_loaded()


def test_locked_out_user_sees_error(login_page):
    login_page.open().login("locked_out_user", "secret_sauce")
    assert "locked out" in login_page.error_text()
