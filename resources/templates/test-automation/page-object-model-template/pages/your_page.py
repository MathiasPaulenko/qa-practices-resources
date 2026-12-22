"""YourPage — blank skeleton. Copy this file per page and rename the class."""

from selenium.webdriver.common.by import By

from .base_page import BasePage


class YourPage(BasePage):
    URL = "/your-path"

    # Locators — ordered by stability: data-testid > id > css > xpath
    HEADING = (By.CSS_SELECTOR, "[data-testid='page-heading']")
    PRIMARY_ACTION = (By.ID, "primary-action")

    def open(self):
        self.navigate_to(self.URL)
        return self

    def is_loaded(self) -> bool:
        return self.is_visible(self.HEADING)

    def do_primary_action(self):
        self.click(self.PRIMARY_ACTION)
        return self
