#!/usr/bin/env python3
"""Validate the playground behaviors used as oracles in the prompt experiment."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs" / "playground-validation.json"


def wait_attribute(page, selector: str, name: str, expected: str, timeout_ms: int = 9000) -> None:
    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        value = page.locator(selector).get_attribute(name)
        if value == expected:
            return
        page.wait_for_timeout(100)
    actual = page.locator(selector).get_attribute(name)
    raise AssertionError(f"{selector}[{name}] expected {expected!r}, got {actual!r}")


def wait_count_at_least(page, selector: str, count: int, timeout_ms: int = 9000) -> None:
    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        if page.locator(selector).count() >= count:
            return
        page.wait_for_timeout(100)
    raise AssertionError(f"{selector} count never reached {count}")


def accept_cookies(page) -> None:
    button = page.locator("#cookie-accept")
    if button.count() and button.first.is_visible():
        button.first.click()


def validate_llm_streaming(page) -> dict[str, object]:
    page.goto("https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50", wait_until="domcontentloaded")
    accept_cookies(page)
    page.locator("#chat-input").wait_for(state="visible", timeout=15000)
    page.wait_for_function(
        "document.querySelector('#chat-input') && !document.querySelector('#chat-input').hasAttribute('value')",
        timeout=10000,
    )

    assistants = page.locator("[data-message-id][data-streaming]")

    def ask(text: str) -> None:
        page.locator("#chat-input").fill(text)
        page.locator("#chat-send").click()

    ask("How do I test streaming?")
    wait_count_at_least(page, "[data-message-id][data-streaming]", 1)
    first = assistants.nth(0)
    first_id = first.get_attribute("data-message-id")
    deadline = time.time() + 10
    while time.time() < deadline and first.get_attribute("data-streaming") != "done":
        page.wait_for_timeout(100)
    assert first.get_attribute("data-streaming") == "done"
    first_text = first.inner_text()
    assert "checksum 0c9c6580" in first_text
    assert first.get_attribute("data-char-count") == first.get_attribute("data-total-chars")

    ask("Why is my test flaky?")
    wait_count_at_least(page, "[data-message-id][data-streaming]", 2)
    second = assistants.nth(1)
    deadline = time.time() + 10
    while time.time() < deadline and second.get_attribute("data-streaming") != "error":
        page.wait_for_timeout(100)
    assert second.get_attribute("data-streaming") == "error"
    assert int(second.get_attribute("data-char-count")) < int(second.get_attribute("data-total-chars"))
    page.locator("#chat-retry").click()
    deadline = time.time() + 10
    while time.time() < deadline and second.get_attribute("data-streaming") != "done":
        page.wait_for_timeout(100)
    assert second.get_attribute("data-streaming") == "done"
    assert "checksum 1a1bd392" in second.inner_text()

    ask("Which locator should I use?")
    wait_count_at_least(page, "[data-message-id][data-streaming]", 3)
    third = assistants.nth(2)
    deadline = time.time() + 10
    while time.time() < deadline and third.get_attribute("data-streaming") != "streaming":
        page.wait_for_timeout(100)
    page.locator("#chat-stop").click()
    deadline = time.time() + 10
    while time.time() < deadline and third.get_attribute("data-streaming") != "stopped":
        page.wait_for_timeout(100)
    assert third.get_attribute("data-streaming") == "stopped"
    assert int(third.get_attribute("data-char-count")) < int(third.get_attribute("data-total-chars"))
    old_third_id = third.get_attribute("data-message-id")
    page.locator("#chat-regenerate").click()
    regenerated = assistants.nth(2)
    deadline = time.time() + 10
    while time.time() < deadline and regenerated.get_attribute("data-streaming") != "done":
        page.wait_for_timeout(100)
    assert regenerated.get_attribute("data-streaming") == "done"
    assert regenerated.get_attribute("data-message-id") != old_third_id
    assert "checksum e358fbd6" in regenerated.inner_text()

    ask("Tell me more")
    wait_count_at_least(page, "[data-message-id][data-streaming]", 4)
    fourth = assistants.nth(3)
    page.wait_for_timeout(4000)
    hung_state = fourth.get_attribute("data-streaming")
    hung_chars = fourth.get_attribute("data-char-count")
    hung_total = fourth.get_attribute("data-total-chars")
    assert hung_state == "streaming"
    assert hung_chars != hung_total
    page.locator("#chat-stop").click()

    return {
        "url": "https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50",
        "firstMessage": {"state": "done", "checksum": "0c9c6580", "charsEqualTotal": True},
        "secondMessage": {"errorThenRetry": True, "retryChecksum": "1a1bd392"},
        "thirdMessage": {"stoppedIsPartial": True, "regenerateChecksum": "e358fbd6", "messageIdChanged": regenerated.get_attribute("data-message-id") != old_third_id},
        "fourthMessage": {"stateAfterFourSeconds": hung_state, "charsDifferFromTotal": hung_chars != hung_total},
        "firstMessageId": first_id,
    }


def fill_valid_registration(page) -> None:
    page.locator("#pf-firstName").fill("Ada")
    page.locator("#pf-lastName").fill("Lovelace")
    page.locator("#pf-username").fill("available_qa_user")
    wait_attribute(page, "#pf-username", "data-username-state", "available", timeout_ms=7000)
    page.locator("#pf-email").fill("ada@example.test")
    page.locator("#pf-password").fill("correct horse")
    page.locator("#pf-confirmPassword").fill("correct horse")
    page.locator("#pf-birthDate").fill("1990-12-10")
    page.select_option("#pf-country", "us")
    wait_attribute(page, "#pf-state", "data-select-state", "ready")
    page.select_option("#pf-state", "ca")
    wait_attribute(page, "#pf-city", "data-select-state", "ready")
    page.select_option("#pf-city", "san-francisco")
    page.locator("#pf-gender-other").check()
    page.locator("#pf-interest-automation").check()
    page.locator("#pf-terms").check()


def validate_registration(page) -> dict[str, object]:
    page.goto("https://qapractices.com/playground/practice-form/registration/?seed=42", wait_until="domcontentloaded")
    page.locator("[data-client-ready='true']").wait_for(state="attached", timeout=15000)
    accept_cookies(page)

    page.locator("#pf-email").fill("bad-email")
    page.locator("#pf-firstName").click()
    wait_attribute(page, "#pf-email", "data-field-state", "invalid")
    page.locator("#pf-email").fill("ada@example.test")

    page.select_option("#pf-country", "us")
    wait_attribute(page, "#pf-state", "data-select-state", "ready")
    state_count = page.locator("#pf-state").get_attribute("data-state-options-count")
    assert state_count == "3"
    page.select_option("#pf-state", "ca")
    wait_attribute(page, "#pf-city", "data-select-state", "ready")
    page.select_option("#pf-city", "san-francisco")

    page.locator("#pf-submit").click()
    error_count = page.locator("#pf-error-summary").get_attribute("data-error-count")
    assert error_count and int(error_count) > 0
    page.locator("#pf-error-link-firstName").click()
    assert page.locator("#pf-firstName").evaluate("el => el === document.activeElement")

    fill_valid_registration(page)
    page.locator("#pf-submit").click()
    wait_attribute(page, "#pf-registration-form", "data-form-state", "success", timeout_ms=10000)
    reference = page.locator("#pf-success-reference").get_attribute("data-reference")
    assert reference and re.fullmatch(r"REG-[0-9A-F]{8}", reference)

    page.goto("https://qapractices.com/playground/practice-form/registration/?seed=42&errorRate=50", wait_until="domcontentloaded")
    page.locator("[data-client-ready='true']").wait_for(state="attached", timeout=15000)
    accept_cookies(page)
    fill_valid_registration(page)
    form = "#pf-registration-form"
    page.locator("#pf-submit").dblclick()
    wait_attribute(page, form, "data-form-state", "error", timeout_ms=10000)
    first_attempts = page.locator(form).get_attribute("data-submit-attempts")
    ignored_clicks = page.locator(form).get_attribute("data-ignored-submit-clicks")
    assert first_attempts == "1"
    assert ignored_clicks == "1"
    page.locator("#pf-submit").click()
    wait_attribute(page, form, "data-submit-attempts", "2", timeout_ms=10000)
    wait_attribute(page, form, "data-form-state", "error", timeout_ms=10000)
    page.locator("#pf-submit").click()
    wait_attribute(page, form, "data-submit-attempts", "3", timeout_ms=10000)
    wait_attribute(page, form, "data-form-state", "success", timeout_ms=10000)

    return {
        "url": "https://qapractices.com/playground/practice-form/registration/?seed=42",
        "errorInjectionUrl": "https://qapractices.com/playground/practice-form/registration/?seed=42&errorRate=50",
        "blurValidation": {"invalidEmailState": "invalid"},
        "dependentSelects": {"stateOptionsForUS": int(state_count)},
        "errorSummary": {"initialErrorCount": int(error_count), "anchorFocusesInvalidField": True},
        "success": {"referencePattern": "REG-[0-9A-F]{8}", "observedReference": reference},
        "serverFailures": {"sequence": ["error", "error", "success"], "doubleClickIgnored": ignored_clicks == "1"},
    }


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1365, "height": 900})
        result = {
            "methodology": {
                "date": "2026-12-18",
                "browser": "Chromium headless",
                "playwrightPython": "1.65.3",
                "target": "production",
            },
            "llmStreaming": validate_llm_streaming(page),
            "registration": validate_registration(page),
        }
        browser.close()
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
