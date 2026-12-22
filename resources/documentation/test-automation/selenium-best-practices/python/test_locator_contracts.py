import pytest
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from selenium_playground import open_scenario

LOCATOR_ROT = "flaky-elements/locator-rot/?seed=42"


def test_mutable_id_dies_while_testid_contract_completes(driver):
    open_scenario(driver, LOCATOR_ROT)
    morph = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="flaky-morph"]')))
    initial_id = morph.get_attribute("id")

    driver.find_element(By.ID, initial_id).click()
    WebDriverWait(driver, 5).until(
        lambda d: d.find_element(By.CSS_SELECTOR, '[data-testid="flaky-morph"]').get_attribute("id") != initial_id
    )

    with pytest.raises(NoSuchElementException):
        driver.find_element(By.ID, initial_id)

    driver.find_element(By.CSS_SELECTOR, '[data-testid="flaky-morph"]').click()
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-morph-done")))


def test_text_label_and_position_are_not_identity(driver):
    open_scenario(driver, LOCATOR_ROT)
    chameleon = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="flaky-chameleon"]')))
    initial_text = chameleon.text

    driver.find_element(By.XPATH, f'//button[@data-testid="flaky-chameleon"][normalize-space()="{initial_text}"]').click()
    WebDriverWait(driver, 5).until(
        lambda d: d.find_element(By.CSS_SELECTOR, '[data-testid="flaky-chameleon"]').text != initial_text
    )
    old_label_matches = driver.find_elements(
        By.XPATH, f'//button[@data-testid="flaky-chameleon"][normalize-space()="{initial_text}"]'
    )
    assert old_label_matches == []

    for _ in range(2):
        driver.find_element(By.CSS_SELECTOR, '[data-testid="flaky-chameleon"]').click()
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-chameleon-done")))

    before = [el.text for el in driver.find_elements(By.CSS_SELECTOR, "#flaky-order-list button")]
    driver.find_element(By.CSS_SELECTOR, '[data-testid="order-item-zebra"]').click()
    WebDriverWait(driver, 5).until(
        lambda d: [el.text for el in d.find_elements(By.CSS_SELECTOR, "#flaky-order-list button")] != before
    )
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-order-done")))
