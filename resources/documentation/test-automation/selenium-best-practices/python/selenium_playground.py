"""Shared Selenium helpers for the QA Practices playground."""
import os
import time

from selenium import webdriver
from selenium.common.exceptions import ElementClickInterceptedException, StaleElementReferenceException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver

DEFAULT_BASE_URL = "https://qapractices.com"


def base_url() -> str:
    return os.environ.get("QAP_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def build_driver(headless: bool = True) -> WebDriver:
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1280,900")
    return webdriver.Chrome(options=options)


def scenario_url(path: str) -> str:
    return f"{base_url()}/playground/{path.lstrip('/')}"


def dismiss_cookie_banner(driver: WebDriver, timeout: float = 8.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        buttons = driver.find_elements(By.CSS_SELECTOR, "#cookie-accept")
        if not buttons or not buttons[0].is_displayed():
            return
        try:
            buttons[0].click()
        except (ElementClickInterceptedException, StaleElementReferenceException):
            pass
        time.sleep(0.25)
    raise TimeoutError("cookie banner did not disappear")


def open_scenario(driver: WebDriver, path: str) -> None:
    driver.get(scenario_url(path))
    dismiss_cookie_banner(driver)
