from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from selenium_playground import open_scenario

TIMING = "flaky-elements/timing/?seed=42"


def test_animation_click_requires_the_settled_state(driver):
    open_scenario(driver, TIMING)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "flaky-anim-show"))).click()
    target = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "flaky-anim-btn")))
    target.click()

    assert not driver.find_elements(By.CSS_SELECTOR, "#flaky-anim-done:not([hidden])")

    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, '#flaky-anim-btn[data-settled="true"]'))
    )
    driver.find_element(By.ID, "flaky-anim-btn").click()
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-anim-done")))


def test_seeded_race_reaches_a_terminal_state(driver):
    open_scenario(driver, TIMING)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "flaky-race-save"))).click()

    WebDriverWait(driver, 5).until(
        lambda d: d.find_elements(By.CSS_SELECTOR, "#flaky-race-result-ok:not([hidden])")
        or d.find_elements(By.CSS_SELECTOR, "#flaky-race-result-error:not([hidden])")
    )
    assert driver.find_elements(By.CSS_SELECTOR, "#flaky-race-result-ok:not([hidden])")
    assert not driver.find_elements(By.CSS_SELECTOR, "#flaky-race-result-error:not([hidden])")
