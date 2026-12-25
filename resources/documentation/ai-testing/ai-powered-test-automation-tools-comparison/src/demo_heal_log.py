"""Demonstration of the identity-checked fallback against the live playground.

Runs three scenarios against the production locator-rot scenario (seed 42)
and prints the heal decision trail of each one: which selector died, which
candidates were rejected for matching the wrong element, and which one
healed with its identity confirmed. This is the output the guide means when
it says the heal log is what separates auditable healing from silent
mutation — the same mechanism commercial tools either expose or hide.

Run:  python src/demo_heal_log.py
Requires: selenium 4.x and Chrome (Selenium Manager fetches the driver).
"""

import sys
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.support.ui import WebDriverWait

sys.path.insert(0, str(Path(__file__).resolve().parent))

from self_healing_fallback import find_with_fallback  # noqa: E402

LOCATOR_ROT_URL = (
    "https://qapractices.com/playground/flaky-elements/locator-rot/?seed=42"
)
INITIAL_MORPH_ID = "#flaky-morph-0002"
MORPH_TESTID = '[data-testid="flaky-morph"]'
CHAMELEON_TESTID = '[data-testid="flaky-chameleon"]'


def make_driver() -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=options)
    driver.get(LOCATOR_ROT_URL)
    WebDriverWait(driver, 15).until(
        lambda d: d.find_elements("css selector", INITIAL_MORPH_ID)
    )
    for button in driver.find_elements("tag name", "button"):
        if button.text.strip() == "Accept All" and button.is_displayed():
            button.click()
            break
    return driver


def scenario_heal_after_mutation(driver) -> None:
    print("scenario 1 — the primary id dies, the fallback heals", flush=True)
    print(f"  clicking the morphing button once: {INITIAL_MORPH_ID}", flush=True)
    driver.find_element("css selector", INITIAL_MORPH_ID).click()
    WebDriverWait(driver, 10).until(
        lambda d: not d.find_elements("css selector", INITIAL_MORPH_ID)
    )
    print("  the id mutated — the original locator is dead", flush=True)
    result = find_with_fallback(
        driver,
        primary=INITIAL_MORPH_ID,
        fallbacks=[MORPH_TESTID],
        identity={"attribute": "data-testid", "value": "flaky-morph"},
    )
    for entry in result.log:
        print(f"  heal log: {entry}", flush=True)
    print(f"  outcome: healed={result.healed} via {result.selector_used}", flush=True)


def scenario_wrong_element_rejected(driver) -> None:
    print("scenario 2 — the fallback matches the wrong element and is refused", flush=True)
    print("  primary: button.never-existed (dead on arrival)", flush=True)
    print("  fallback chain would resolve the morph button, but the test", flush=True)
    print("  meant the chameleon — identity anchor rejects the wrong heal", flush=True)
    try:
        find_with_fallback(
            driver,
            primary="button.never-existed",
            fallbacks=[MORPH_TESTID],
            identity={"attribute": "data-testid", "value": "flaky-chameleon"},
        )
    except NoSuchElementException as exc:
        trail = str(exc).split("Heal log: ")[-1]
        trail = trail.split("; For documentation")[0]  # selenium noise suffix
        for entry in trail.split(" | "):
            if entry.strip():
                print(f"  heal log: {entry.strip()}", flush=True)
        print("  outcome: NoSuchElementException — an honest failure, no false green", flush=True)


def scenario_without_identity_control(driver) -> None:
    print("scenario 3 — control: the same chain WITHOUT the identity anchor", flush=True)
    result = find_with_fallback(
        driver,
        primary="button.never-existed",
        fallbacks=[MORPH_TESTID],
    )
    for entry in result.log:
        print(f"  heal log: {entry}", flush=True)
    actual = result.element.get_attribute("data-testid")
    print(f"  outcome: healed={result.healed} — but the element is '{actual}'", flush=True)
    print("  the click would land on the wrong button and the test would pass.", flush=True)
    print("  that is the false green commercial buyers should fear.", flush=True)


def main() -> None:
    driver = make_driver()
    try:
        scenario_heal_after_mutation(driver)
        print(flush=True)
        scenario_wrong_element_rejected(driver)
        print(flush=True)
        scenario_without_identity_control(driver)
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
