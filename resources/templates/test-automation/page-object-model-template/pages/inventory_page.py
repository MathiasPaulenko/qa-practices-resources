"""InventoryPage — minimal second page showing fluent navigation targets."""

from selenium.webdriver.common.by import By

from .base_page import BasePage


class InventoryPage(BasePage):
    URL = "/inventory"

    PAGE_TITLE = (By.CLASS_NAME, "title")
    CART_BADGE = (By.CLASS_NAME, "shopping_cart_badge")

    def is_loaded(self) -> bool:
        return self.is_visible(self.PAGE_TITLE)

    def cart_count(self) -> int:
        if not self.is_visible(self.CART_BADGE):
            return 0
        return int(self.text_of(self.CART_BADGE))
