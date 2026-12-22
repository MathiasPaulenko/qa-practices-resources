"""LoginPage — completed sample: locators as constants, actions as methods."""

from selenium.webdriver.common.by import By

from .base_page import BasePage
from .inventory_page import InventoryPage


class LoginPage(BasePage):
    URL = "/login"

    USERNAME_INPUT = (By.CSS_SELECTOR, "[data-testid='username']")
    PASSWORD_INPUT = (By.CSS_SELECTOR, "[data-testid='password']")
    SUBMIT_BUTTON = (By.ID, "login-button")
    ERROR_BANNER = (By.CLASS_NAME, "error-message-container")

    def open(self):
        self.navigate_to(self.URL)
        return self

    def login(self, username: str, password: str):
        self.type(self.USERNAME_INPUT, username)
        self.type(self.PASSWORD_INPUT, password)
        self.click(self.SUBMIT_BUTTON)
        return InventoryPage(self.driver)

    def error_text(self) -> str:
        return self.text_of(self.ERROR_BANNER)
