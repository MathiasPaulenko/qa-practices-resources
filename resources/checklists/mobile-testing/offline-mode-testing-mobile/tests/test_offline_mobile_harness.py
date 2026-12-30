import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from offline_mobile_harness import harness  # noqa: E402

WIDTH, HEIGHT = 960, 540


def post(url: str) -> str:
    request = urllib.request.Request(url, method="POST", data=b"")
    with urllib.request.urlopen(request, timeout=5) as response:
        return response.read().decode("utf-8")


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as pw:
        yield pw


def wait_for_cache_transition(page, required: str, absent: str, timeout: float = 8.0) -> list[str]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        keys = page.evaluate("caches.keys()")
        if any(required in key for key in keys) and not any(absent in key for key in keys):
            return keys
        time.sleep(0.2)
    raise TimeoutError(f"cache transition did not finish: {keys}")


def open_harness_page(pw, server, empty_sw=False):
    browser = pw.chromium.launch(channel="chrome", headless=True)
    context = browser.new_context(
        viewport={"width": WIDTH, "height": HEIGHT},
        service_workers="allow",
    )
    page = context.new_page()
    page.goto(server.base_url + "/", wait_until="domcontentloaded")
    if not empty_sw:
        page.wait_for_function("document.body.dataset.swActive === 'yes'", timeout=8000)
    return browser, context, page


def test_keyed_write_survives_reload_and_replays_exactly_once(playwright_instance):
    with harness() as server:
        browser, context, page = open_harness_page(playwright_instance, server)
        try:
            post(server.base_url + "/__reset")
            page.click("#write-keyed")
            page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
            page.reload(wait_until="domcontentloaded")
            page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
            assert server.state()["mutationCount"] == 1

            page.click("#flush-outbox")
            page.wait_for_function(
                "document.body.dataset.outboxCount === '0' && document.body.dataset.mutationCount === '1'",
                timeout=5000,
            )
            state = server.state()
            assert state["mutationCount"] == 1
            assert len(state["writeKeys"]) == 1
            assert state["writeKeys"][0].startswith("report-")
        finally:
            browser.close()


def test_unkeyed_negative_control_duplicates_after_replay(playwright_instance):
    with harness() as server:
        browser, context, page = open_harness_page(playwright_instance, server)
        try:
            post(server.base_url + "/__reset")
            page.click("#write-unkeyed")
            page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
            page.click("#flush-outbox")
            page.wait_for_function("document.body.dataset.mutationCount === '2'", timeout=5000)
            assert server.state()["mutationCount"] == 2
            assert server.state()["anonymousWrites"] == 2
        finally:
            browser.close()


def test_cached_shell_and_never_cached_fallback_survive_server_cut(playwright_instance):
    with harness() as server:
        browser, context, page = open_harness_page(playwright_instance, server)
        try:
            page.goto(server.base_url + "/", wait_until="domcontentloaded")
            page.wait_for_function("document.body.dataset.swActive === 'yes'", timeout=8000)
            post(server.base_url + "/__cut")
            page.reload(wait_until="domcontentloaded")
            assert page.locator("[data-testid=app-shell]").is_visible()

            page.goto(server.base_url + "/never-cached", wait_until="domcontentloaded")
            assert page.locator("[data-testid=offline-banner]").is_visible()
            post(server.base_url + "/__restore")
        finally:
            if not server.network_up:
                post(server.base_url + "/__restore")
            browser.close()


def test_empty_fetch_handler_negative_control_loses_shell_after_cut(playwright_instance):
    with harness(empty_sw=True) as server:
        browser, context, page = open_harness_page(playwright_instance, server, empty_sw=True)
        try:
            post(server.base_url + "/__cut")
            try:
                page.reload(wait_until="domcontentloaded", timeout=5000)
            except Exception:
                pass
            assert not page.locator("[data-testid=app-shell]").is_visible()
        finally:
            if not server.network_up:
                post(server.base_url + "/__restore")
            browser.close()

def test_keyed_write_survives_browser_restart_and_replays_exactly_once(playwright_instance):
    with tempfile.TemporaryDirectory() as profile_dir, harness() as server:
        context = playwright_instance.chromium.launch_persistent_context(
            profile_dir,
            channel="chrome",
            headless=True,
            viewport={"width": WIDTH, "height": HEIGHT},
            service_workers="allow",
        )
        page = context.new_page()
        page.goto(server.base_url + "/", wait_until="domcontentloaded")
        page.wait_for_function("document.body.dataset.swActive === 'yes'", timeout=8000)
        post(server.base_url + "/__reset")
        page.click("#write-keyed")
        page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
        write_keys_before_restart = server.state()["writeKeys"]
        context.close()

        restarted = playwright_instance.chromium.launch_persistent_context(
            profile_dir,
            channel="chrome",
            headless=True,
            viewport={"width": WIDTH, "height": HEIGHT},
            service_workers="allow",
        )
        try:
            page = restarted.new_page()
            page.goto(server.base_url + "/", wait_until="domcontentloaded")
            page.wait_for_function(
                "document.body.dataset.swActive === 'yes' && document.body.dataset.outboxCount === '1'",
                timeout=8000,
            )
            assert server.state()["writeKeys"] == write_keys_before_restart
            assert any(key.startswith("pages-") for key in page.evaluate("caches.keys()"))

            page.click("#flush-outbox")
            page.wait_for_function(
                "document.body.dataset.outboxCount === '0' && document.body.dataset.mutationCount === '1'",
                timeout=5000,
            )
            assert server.state()["mutationCount"] == 1
        finally:
            restarted.close()

def test_worker_update_cleans_obsolete_cache_and_preserves_outbox(playwright_instance):
    with harness() as server:
        browser, context, page = open_harness_page(playwright_instance, server)
        try:
            post(server.base_url + "/__reset")
            page.click("#write-keyed")
            page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
            assert any("mobile-offline-v1" in key for key in page.evaluate("caches.keys()"))

            post(server.base_url + "/__bump_sw")
            page.evaluate("navigator.serviceWorker.getRegistration().then((registration) => registration.update())")
            keys = wait_for_cache_transition(page, "mobile-offline-v2", "mobile-offline-v1")
            assert any(key.startswith("pages-mobile-offline-v2") for key in keys)

            page.reload(wait_until="domcontentloaded")
            page.wait_for_function(
                "document.body.dataset.swActive === 'yes' && document.body.dataset.outboxCount === '1'",
                timeout=8000,
            )
            page.click("#flush-outbox")
            page.wait_for_function(
                "document.body.dataset.outboxCount === '0' && document.body.dataset.mutationCount === '1'",
                timeout=5000,
            )
            assert server.state()["mutationCount"] == 1
        finally:
            browser.close()
