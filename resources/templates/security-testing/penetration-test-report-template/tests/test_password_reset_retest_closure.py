import os

import pytest
from playwright.sync_api import expect, sync_playwright

BASE_URL = os.environ.get("QAP_BASE_URL", "https://qapractices.com")
PATH = "/playground/auth/password-reset/?seed=42"
USERNAME = "reset_user"
INITIAL_PASSWORD = "qaplayground"
NEW_PASSWORD = "Newpass1!"


def request_token(page) -> str:
    page.fill("#auth-reset-request-username", USERNAME)
    page.click("#auth-reset-request-submit")
    expect(page.locator("#auth-reset-lab")).to_have_attribute("data-reset-state", "pending")
    return page.locator("[data-reset-mail]").first.get_attribute("data-reset-mail")


def click_token(page, token: str) -> None:
    page.locator(f'[data-token-value="{token}"]').click()


@pytest.fixture()
def page():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1024, "height": 1000}, locale="en-US")
        page = context.new_page()
        page.goto(BASE_URL + PATH, wait_until="commit", timeout=20_000)
        expect(page.locator("#playground-scenario-host")).to_have_attribute("data-client-ready", "true", timeout=15_000)
        if page.locator("#cookie-accept").count() > 0:
            page.locator("#cookie-accept").click()
        expect(page.locator("#auth-reset-lab")).to_be_visible(timeout=10_000)
        yield page
        context.close()
        browser.close()


def test_password_reset_retest_closure_seed_42(page):
    lab = page.locator("#auth-reset-lab")

    page.fill("#auth-reset-login-username", USERNAME)
    page.fill("#auth-reset-login-password", INITIAL_PASSWORD)
    page.click("#auth-reset-login-submit")
    expect(lab).to_have_attribute("data-session-state", "active")

    first_token = request_token(page)
    assert first_token == "rst_bcaebf52bd"
    expect(lab).to_have_attribute("data-token-count", "1")

    click_token(page, first_token)
    expect(lab).to_have_attribute("data-token-result", "valid")
    expect(lab).to_have_attribute("data-reset-state", "ready")

    page.fill("#auth-reset-new-password", NEW_PASSWORD)
    page.click("#auth-reset-password-submit")
    expect(lab).to_have_attribute("data-reset-state", "completed")
    expect(lab).to_have_attribute("data-password-version", "2")

    page.click("#auth-reset-sync")
    expect(lab).to_have_attribute("data-session-state", "invalidated")

    click_token(page, first_token)
    expect(lab).to_have_attribute("data-token-result", "consumed")
    expect(page.locator("#auth-reset-token-error")).to_have_attribute("data-error-kind", "token-consumed")

    second_token = request_token(page)
    assert second_token == "rst_4e2afa0f4d"
    expect(lab).to_have_attribute("data-token-count", "2")

    page.evaluate(
        """(tokenValue) => {
            const key = 'qap-auth-password-reset-store';
            const store = JSON.parse(localStorage.getItem(key));
            store.tokens = store.tokens.map((token) => token.value === tokenValue
                ? { ...token, issuedAt: token.issuedAt - 121000, expiresAt: Date.now() - 1000 }
                : token);
            localStorage.setItem(key, JSON.stringify(store));
        }""",
        second_token,
    )
    click_token(page, second_token)
    expect(lab).to_have_attribute("data-token-result", "expired")
    expect(page.locator("#auth-reset-token-error")).to_have_attribute("data-error-kind", "token-expired")
