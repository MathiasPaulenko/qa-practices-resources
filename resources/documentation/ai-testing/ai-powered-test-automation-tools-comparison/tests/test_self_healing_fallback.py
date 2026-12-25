"""Browser tests for the identity-checked fallback helper.

Runs against the seed-deterministic locator-rot scenario of the QAPractices
playground. Seed 42 makes the mutation sequence reproducible: the initial id
is always ``flaky-morph-0002`` and it mutates on every click.

Discriminable cases (what a sabotage run should break):
- ``test_fallback_heals_after_id_mutation`` depends on ``data-testid``
  surviving the mutation. Remove the attribute in the build and it fails.
- ``test_wrong_element_heal_is_rejected`` depends on the morph button NOT
  carrying the chameleon testid. If identity checking were removed from the
  helper, this test would fail because the wrong-element heal would pass.
"""

import sys
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.support.ui import WebDriverWait

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from self_healing_fallback import find_with_fallback  # noqa: E402

LOCATOR_ROT_URL = (
    "https://qapractices.com/playground/flaky-elements/locator-rot/?seed=42"
)
# At seed 42 the morphing button always starts with this id (verified
# 2026-12-25 against production; the sequence is seed-deterministic).
INITIAL_MORPH_ID = "#flaky-morph-0002"
MORPH_TESTID = '[data-testid="flaky-morph"]'
CHAMELEON_TESTID = '[data-testid="flaky-chameleon"]'


@pytest.fixture()
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    instance = webdriver.Chrome(options=options)
    try:
        instance.get(LOCATOR_ROT_URL)
        # The SPA boots with a placeholder id and applies the seed-derived id
        # once the scenario resets; wait for the seed-42 initial state.
        WebDriverWait(instance, 15).until(
            lambda d: d.find_elements("css selector", INITIAL_MORPH_ID)
        )
        # Dismiss the cookie consent overlay: it intercepts clicks otherwise.
        for button in instance.find_elements("tag name", "button"):
            if button.text.strip() == "Accept All" and button.is_displayed():
                button.click()
                break
        yield instance
    finally:
        instance.quit()


def test_primary_id_locator_dies_after_first_mutation(driver):
    """The initial id resolves once, then the first click kills it."""
    driver.find_element("css selector", INITIAL_MORPH_ID).click()
    # Sync on the transition, not on time: the click returns before Angular
    # re-renders, so the assertion must wait for the mutation to flush.
    WebDriverWait(driver, 10).until(
        lambda d: not d.find_elements("css selector", INITIAL_MORPH_ID)
    )
    with pytest.raises(NoSuchElementException):
        driver.find_element("css selector", INITIAL_MORPH_ID)


def test_fallback_heals_after_id_mutation(driver):
    """Primary dies, testid fallback heals, identity confirmed, exercise completes."""
    driver.find_element("css selector", INITIAL_MORPH_ID).click()
    WebDriverWait(driver, 10).until(
        lambda d: not d.find_elements("css selector", INITIAL_MORPH_ID)
    )

    result = find_with_fallback(
        driver,
        primary=INITIAL_MORPH_ID,
        fallbacks=[MORPH_TESTID],
        identity={"attribute": "data-testid", "value": "flaky-morph"},
    )

    assert result.healed is True
    assert result.selector_used == MORPH_TESTID
    assert any("dead: #flaky-morph-0002" in entry for entry in result.log)

    # The healed element is the real button: clicking it completes the exercise.
    result.element.click()
    done = driver.find_element("css selector", "#flaky-morph-done")
    # The done banner unhides in the Angular render after the click, so the
    # visibility assertion must sync on that state instead of racing it.
    WebDriverWait(driver, 10).until(lambda d: done.is_displayed())


def test_wrong_element_heal_is_rejected(driver):
    """A fallback matching the wrong element must not count as a heal.

    The chameleon button's text mutates per click, so a text-shaped locator
    dies. A naive chain falling back to ``[data-testid="flaky-morph"]``
    would resolve — to the wrong button — and the test would click it
    anyway. The identity anchor refuses that heal.
    """
    with pytest.raises(NoSuchElementException) as excinfo:
        find_with_fallback(
            driver,
            primary="button.never-existed",
            fallbacks=[MORPH_TESTID],
            identity={"attribute": "data-testid", "value": "flaky-chameleon"},
        )
    assert "rejected" in str(excinfo.value)
    assert "healed" not in str(excinfo.value)


def test_fallback_without_identity_anchor_accepts_wrong_element(driver):
    """Control case: without the anchor the same chain heals to the wrong button.

    This is the false-green mechanism in one assertion: the lookup 'succeeds',
    but the element it returns is the morph button, not the chameleon.
    """
    result = find_with_fallback(
        driver,
        primary="button.never-existed",
        fallbacks=[MORPH_TESTID],
    )
    assert result.healed is True
    assert result.element.get_attribute("data-testid") == "flaky-morph"


def test_unresolvable_chain_raises_with_full_log(driver):
    """Nothing acceptable anywhere: the exception carries the decision trail."""
    with pytest.raises(NoSuchElementException) as excinfo:
        find_with_fallback(
            driver,
            primary="#nope-primary",
            fallbacks=["#nope-fallback", CHAMELEON_TESTID],
            identity={"attribute": "data-testid", "value": "flaky-morph"},
        )
    message = str(excinfo.value)
    assert "dead: #nope-primary" in message
    assert "rejected" in message  # chameleon matched but identity mismatched
