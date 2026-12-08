"""Minimal self-healing locator pattern.

Try a primary selector, then a list of stable fallbacks in order.
In production you'd log which fallback fired so a human can review it —
that's the audit trail commercial "self-healing" tools sell you.
"""

from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By


def find_with_fallback(driver, primary, healed, log=None):
    """Try the primary selector, then stable fallbacks in order.

    When a fallback hits, call ``log(primary, selector)`` if provided so
    a human can review the substitution later. Returns the located element.
    Raises NoSuchElementException when every candidate misses — never
    return a wrong element silently.
    """
    for selector in [primary] + healed:
        try:
            element = driver.find_element(By.CSS_SELECTOR, selector)
            if selector != primary and log:
                log(primary, selector)
            return element
        except NoSuchElementException:
            continue
    raise NoSuchElementException(primary)
