import pytest
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from selenium_playground import open_scenario

STALE_DOM = "flaky-elements/stale-dom/?seed=42"


def test_cached_reference_dies_but_refinding_completes(driver):
    open_scenario(driver, STALE_DOM)
    cached = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "flaky-stale")))
    cached.click()

    # Count updates in the same render pass that replaces the button.
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.ID, "flaky-stale-count"), "1")
    )

    with pytest.raises(StaleElementReferenceException):
        cached.click()

    driver.find_element(By.ID, "flaky-stale").click()
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-stale-done")))
