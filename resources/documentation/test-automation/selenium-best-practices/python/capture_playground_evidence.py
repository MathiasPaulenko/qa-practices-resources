"""Capture deterministic playground outputs as versioned text evidence."""
import time
from pathlib import Path

from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from selenium_playground import build_driver, open_scenario, scenario_url

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
DYNAMIC_LOADS = "dynamic-loading/basic-loads/?seed=42&latency=300"
LOCATOR_ROT = "flaky-elements/locator-rot/?seed=42"
STALE_DOM = "flaky-elements/stale-dom/?seed=42"
TIMING = "flaky-elements/timing/?seed=42"


def probe_dynamic_wait(driver, lines):
    open_scenario(driver, DYNAMIC_LOADS)
    button = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "dyn-load1")))
    button.click()
    time.sleep(0.5)
    early = [el for el in driver.find_elements(By.ID, "dyn-content1") if el.is_displayed()]
    lines.append(f"dynamic-loading: after fixed sleep 500ms, visible content elements={len(early)}")
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "dyn-content1")))
    log = driver.find_element(By.ID, "dyn-log").text.splitlines()[0]
    lines.append(f'dynamic-loading: explicit wait reached visible state; log="{log}"')


def probe_locator_rot(driver, lines):
    open_scenario(driver, LOCATOR_ROT)
    locator_lines = []
    morph = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="flaky-morph"]'))
    )
    initial_id = morph.get_attribute("id")
    driver.find_element(By.ID, initial_id).click()
    WebDriverWait(driver, 5).until(
        lambda d: d.find_element(By.CSS_SELECTOR, '[data-testid="flaky-morph"]').get_attribute("id") != initial_id
    )
    mutated_id = driver.find_element(By.CSS_SELECTOR, '[data-testid="flaky-morph"]').get_attribute("id")
    try:
        driver.find_element(By.ID, initial_id)
        fragile_result = "unexpectedly still found"
    except NoSuchElementException:
        fragile_result = "NoSuchElementException"
    line = (
        f"locator-rot id: initial={initial_id}, after one click={mutated_id}, "
        f"locating initial id again -> {fragile_result}"
    )
    lines.append(line)
    locator_lines.append(line)

    driver.find_element(By.CSS_SELECTOR, '[data-testid="flaky-morph"]').click()
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-morph-done")))
    line = 'locator-rot id: two clicks through [data-testid="flaky-morph"] completed the exercise'
    lines.append(line)
    locator_lines.append(line)

    chameleon = driver.find_element(By.CSS_SELECTOR, '[data-testid="flaky-chameleon"]')
    initial_text = chameleon.text
    driver.find_element(
        By.XPATH, f'//button[@data-testid="flaky-chameleon"][normalize-space()="{initial_text}"]'
    ).click()
    WebDriverWait(driver, 5).until(
        lambda d: d.find_element(By.CSS_SELECTOR, '[data-testid="flaky-chameleon"]').text != initial_text
    )
    remaining = driver.find_elements(
        By.XPATH, f'//button[@data-testid="flaky-chameleon"][normalize-space()="{initial_text}"]'
    )
    line = (
        f'locator-rot text: initial label="{initial_text}", matching contract buttons '
        f"with that label after one click={len(remaining)}"
    )
    lines.append(line)
    locator_lines.append(line)
    for _ in range(2):
        driver.find_element(By.CSS_SELECTOR, '[data-testid="flaky-chameleon"]').click()
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-chameleon-done")))
    line = 'locator-rot text: three clicks through [data-testid="flaky-chameleon"] completed the exercise'
    lines.append(line)
    locator_lines.append(line)

    before = [el.text for el in driver.find_elements(By.CSS_SELECTOR, "#flaky-order-list button")]
    driver.find_element(By.CSS_SELECTOR, '[data-testid="order-item-zebra"]').click()
    WebDriverWait(driver, 5).until(
        lambda d: [el.text for el in d.find_elements(By.CSS_SELECTOR, "#flaky-order-list button")] != before
    )
    after = [el.text for el in driver.find_elements(By.CSS_SELECTOR, "#flaky-order-list button")]
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-order-done")))
    line = (
        f"locator-rot order: before={before}, after clicking zebra={after}; "
        "identity-based click completed the exercise"
    )
    lines.append(line)
    locator_lines.append(line)
    return locator_lines


def probe_stale_dom(driver, lines):
    open_scenario(driver, STALE_DOM)
    cached = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "flaky-stale")))
    cached.click()
    try:
        cached.click()
        stale_result = "unexpectedly clicked"
    except StaleElementReferenceException:
        stale_result = "StaleElementReferenceException"
    lines.append(f"stale-dom: second click through the cached WebElement -> {stale_result}")
    driver.find_element(By.ID, "flaky-stale").click()
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-stale-done")))
    lines.append("stale-dom: re-finding #flaky-stale before the second click completed the exercise")


def probe_timing(driver, lines):
    open_scenario(driver, TIMING)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "flaky-anim-show"))).click()
    target = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "flaky-anim-btn")))
    target.click()
    early_done = driver.find_elements(By.CSS_SELECTOR, "#flaky-anim-done:not([hidden])")
    lines.append(f"timing animation: click during entrance animation completed={bool(early_done)}")
    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, '#flaky-anim-btn[data-settled="true"]'))
    )
    driver.find_element(By.ID, "flaky-anim-btn").click()
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "flaky-anim-done")))
    lines.append('timing animation: waiting for data-settled="true" before clicking completed the exercise')

    driver.find_element(By.ID, "flaky-race-save").click()
    WebDriverWait(driver, 5).until(
        lambda d: d.find_elements(By.CSS_SELECTOR, "#flaky-race-result-ok:not([hidden])")
        or d.find_elements(By.CSS_SELECTOR, "#flaky-race-result-error:not([hidden])")
    )
    outcome = "ok" if driver.find_elements(By.CSS_SELECTOR, "#flaky-race-result-ok:not([hidden])") else "error"
    lines.append(f"timing race: first seeded save outcome after waiting for the terminal state={outcome}")


def main():
    driver = build_driver()
    lines = []
    locator_lines = []
    try:
        probe_dynamic_wait(driver, lines)
        locator_lines = probe_locator_rot(driver, lines)
        probe_stale_dom(driver, lines)
        probe_timing(driver, lines)
    finally:
        driver.quit()

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    failure_header = [
        "Selenium failure-mode probes — QA Practices playground, seed 42",
        f"dynamic-loading URL: {scenario_url(DYNAMIC_LOADS)}",
        f"locator-rot URL: {scenario_url(LOCATOR_ROT)}",
        f"stale-dom URL: {scenario_url(STALE_DOM)}",
        f"timing URL: {scenario_url(TIMING)}",
        "",
    ]
    locator_header = [
        "Selenium locator-contract probe — flaky-elements/locator-rot, seed 42",
        f"URL: {scenario_url(LOCATOR_ROT)}",
        "",
    ]
    (ARTIFACTS / "failure-mode-probes.txt").write_text(
        "\n".join(failure_header + lines) + "\n", encoding="utf-8", newline="\n"
    )
    (ARTIFACTS / "locator-contract-transcript.txt").write_text(
        "\n".join(locator_header + locator_lines) + "\n", encoding="utf-8", newline="\n"
    )
    print("wrote failure-mode-probes.txt and locator-contract-transcript.txt")


if __name__ == "__main__":
    main()
