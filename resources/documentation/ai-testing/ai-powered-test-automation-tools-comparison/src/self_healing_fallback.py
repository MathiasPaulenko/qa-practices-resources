"""Identity-checked locator fallback for Selenium 4.x.

Commercial self-healing tools repair a dead locator by scanning the DOM for
a plausible replacement. The dangerous version of that idea is a fallback
chain that clicks whatever it finds first: the element is not the one your
test meant, the click lands somewhere else, and the test passes anyway.
That is a false green — worse than a failure, because it teaches you nothing.

This helper is the controlled version of the same idea: an ordered fallback
chain where every candidate must confirm an identity anchor before it counts
as a heal. The heal log tells you exactly which selector died, which one
healed, and which candidates were rejected for matching the wrong element.
"""

from dataclasses import dataclass, field

from selenium.common.exceptions import (
    InvalidSelectorException,
    NoSuchElementException,
    StaleElementReferenceException,
)
from selenium.webdriver.common.by import By

_FIND_EXCEPTIONS = (
    NoSuchElementException,
    InvalidSelectorException,
    StaleElementReferenceException,
)


@dataclass
class HealResult:
    """Outcome of one identity-checked lookup."""

    element: object
    selector_used: str
    healed: bool
    log: list[str] = field(default_factory=list)


def _identity_matches(element, identity: dict) -> bool:
    """Check that a candidate element carries the expected identity anchor."""
    return element.get_attribute(identity["attribute"]) == identity["value"]


def find_with_fallback(
    driver,
    primary: str,
    fallbacks: list[str],
    identity: dict | None = None,
) -> HealResult:
    """Find an element through an ordered, identity-checked fallback chain."""
    log: list[str] = []
    chain = [primary] + list(fallbacks)

    for index, selector in enumerate(chain):
        try:
            element = driver.find_element(By.CSS_SELECTOR, selector)
        except _FIND_EXCEPTIONS:
            log.append(f"dead: {selector}")
            continue

        if index == 0:
            log.append(f"primary alive: {selector}")
            return HealResult(element, selector, healed=False, log=log)

        if identity is not None and not _identity_matches(element, identity):
            log.append(
                f"rejected: {selector} matched a different element "
                f"(missing {identity['attribute']}={identity['value']})"
            )
            continue

        log.append(f"healed: {selector} (identity confirmed)")
        return HealResult(element, selector, healed=True, log=log)

    raise NoSuchElementException(
        f"No acceptable element for {primary}. Heal log: " + " | ".join(log)
    )
