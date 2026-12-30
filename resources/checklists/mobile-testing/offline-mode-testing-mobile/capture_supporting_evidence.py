"""Capture supporting visual and machine-readable evidence for the offline mobile checklist."""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
import time
import urllib.request
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright

from capture_evidence import convert_video, run_shell_controls
from offline_mobile_harness import harness

WIDTH, HEIGHT = 960, 540


def post(url: str) -> str:
    request = urllib.request.Request(url, method="POST", data=b"")
    with urllib.request.urlopen(request, timeout=5) as response:
        return response.read().decode("utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cache_snapshot(page) -> dict[str, object]:
    return page.evaluate(
        """
        async () => {
          const keys = await caches.keys()
          const entries = {}
          for (const key of keys) {
            const cache = await caches.open(key)
            entries[key] = (await cache.keys()).map((request) => new URL(request.url).pathname)
          }
          const estimate = navigator.storage && navigator.storage.estimate ? await navigator.storage.estimate() : null
          const persisted = navigator.storage && navigator.storage.persisted ? await navigator.storage.persisted() : null
          return { keys, entries, estimate, persisted }
        }
        """
    )


def open_page(pw, server, *, record_video_dir: str | None = None, slow_mo: int = 0):
    browser = pw.chromium.launch(channel="chrome", headless=True, slow_mo=slow_mo)
    options = {
        "viewport": {"width": WIDTH, "height": HEIGHT},
        "service_workers": "allow",
    }
    if record_video_dir:
        options["record_video_dir"] = record_video_dir
        options["record_video_size"] = {"width": WIDTH, "height": HEIGHT}
    context = browser.new_context(**options)
    page = context.new_page()
    page.goto(server.base_url + "/", wait_until="domcontentloaded")
    page.wait_for_function("document.body.dataset.swActive === 'yes'", timeout=8000)
    return browser, context, page


def wait_for_cache_transition(page, required: str, absent: str, timeout: float = 8.0) -> list[str]:
    deadline = time.monotonic() + timeout
    keys: list[str] = []
    while time.monotonic() < deadline:
        keys = page.evaluate("caches.keys()")
        if any(required in key for key in keys) and not any(absent in key for key in keys):
            return keys
        time.sleep(0.2)
    raise TimeoutError(f"cache transition did not finish: {keys}")


def capture_cache_update(screenshot_target: Path) -> dict[str, object]:
    with harness() as server, sync_playwright() as pw:
        browser, _context, page = open_page(pw, server, slow_mo=120)
        post(server.base_url + "/__reset")
        page.click("#write-keyed")
        page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
        before_update = {
            "cacheKeys": page.evaluate("caches.keys()"),
            "outboxCount": int(page.evaluate("document.body.dataset.outboxCount")),
            "serverMutationCount": server.state()["mutationCount"],
            "serviceWorkerVersion": server.state()["serviceWorkerVersion"],
        }
        post(server.base_url + "/__bump_sw")
        page.evaluate("navigator.serviceWorker.getRegistration().then((registration) => registration.update())")
        keys_after_activation = wait_for_cache_transition(page, "mobile-offline-v2", "mobile-offline-v1")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_function(
            "document.body.dataset.swActive === 'yes' && document.body.dataset.outboxCount === '1'",
            timeout=8000,
        )
        page.wait_for_timeout(800)
        after_update = {
            "cacheKeys": page.evaluate("caches.keys()"),
            "outboxCount": int(page.evaluate("document.body.dataset.outboxCount")),
            "serverMutationCount": server.state()["mutationCount"],
            "serviceWorkerVersion": server.state()["serviceWorkerVersion"],
            "storage": cache_snapshot(page),
        }
        screenshot_target.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(screenshot_target), full_page=False)
        page.click("#flush-outbox")
        page.wait_for_function(
            "document.body.dataset.outboxCount === '0' && document.body.dataset.mutationCount === '1'",
            timeout=5000,
        )
        final = {
            "outboxCount": int(page.evaluate("document.body.dataset.outboxCount")),
            "serverMutationCount": server.state()["mutationCount"],
            "writeKeys": server.state()["writeKeys"],
        }
        browser.close()
        return {
            "beforeUpdate": before_update,
            "keysAfterActivation": keys_after_activation,
            "afterUpdate": after_update,
            "afterReplay": final,
        }


def capture_shell_fallback(video_target: Path) -> tuple[dict[str, object], dict[str, object]]:
    with tempfile.TemporaryDirectory() as tmp, harness() as server, sync_playwright() as pw:
        browser, context, page = open_page(pw, server, record_video_dir=tmp, slow_mo=180)
        page.wait_for_timeout(700)
        before_cut = cache_snapshot(page)
        post(server.base_url + "/__cut")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("[data-testid=app-shell]", timeout=5000)
        page.wait_for_timeout(900)
        after_cut = cache_snapshot(page)
        cached_shell_visible = page.locator("[data-testid=app-shell]").is_visible()
        server_cut_observed = page.evaluate("document.body.dataset.serverNetworkUp") == "false"

        page.goto(server.base_url + "/never-cached", wait_until="domcontentloaded")
        page.wait_for_selector("[data-testid=offline-banner]", timeout=5000)
        page.wait_for_timeout(1000)
        fallback_visible = page.locator("[data-testid=offline-banner]").is_visible()
        page.click("a[href='/']")
        page.wait_for_selector("[data-testid=app-shell]", timeout=5000)
        page.wait_for_timeout(1000)
        fallback_link_returns_to_shell = page.locator("[data-testid=app-shell]").is_visible()
        post(server.base_url + "/__restore")

        video = page.video
        context.close()
        raw_video = Path(video.path())
        browser.close()
        convert_video(raw_video, video_target)

    controls = run_shell_controls()
    result = {
        "beforeCut": before_cut,
        "afterCut": after_cut,
        "cachedShellVisibleAfterCut": cached_shell_visible,
        "serverDataPlaneCutObserved": server_cut_observed,
        "neverCachedFallbackVisibleAfterCut": fallback_visible,
        "fallbackLinkReturnsToShell": fallback_link_returns_to_shell,
    }
    return result, controls


def capture_unkeyed_negative(screenshot_target: Path) -> dict[str, object]:
    with harness() as server, sync_playwright() as pw:
        browser, _context, page = open_page(pw, server, slow_mo=120)
        post(server.base_url + "/__reset")
        page.click("#write-unkeyed")
        page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
        page.click("#flush-outbox")
        page.wait_for_function("document.body.dataset.mutationCount === '2'", timeout=5000)
        page.wait_for_timeout(800)
        screenshot_target.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(screenshot_target), full_page=False)
        state = server.state()
        browser.close()
        return state


def capture_storage_restart(screenshot_target: Path) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as profile_dir, harness() as server, sync_playwright() as pw:
        context = pw.chromium.launch_persistent_context(
            profile_dir,
            channel="chrome",
            headless=True,
            viewport={"width": WIDTH, "height": HEIGHT},
            service_workers="allow",
        )
        page = context.new_page()
        page.goto(server.base_url + "/", wait_until="domcontentloaded")
        page.wait_for_function("document.body.dataset.swActive === 'yes'", timeout=8000)
        user_agent = page.evaluate("navigator.userAgent")
        post(server.base_url + "/__reset")
        page.click("#write-keyed")
        page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
        before_close = {
            "outboxCount": int(page.evaluate("document.body.dataset.outboxCount")),
            "serverMutationCount": server.state()["mutationCount"],
            "writeKeys": server.state()["writeKeys"],
            "storage": cache_snapshot(page),
        }
        context.close()

        restarted = pw.chromium.launch_persistent_context(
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
            page.wait_for_timeout(800)
            after_restart = {
                "outboxCount": int(page.evaluate("document.body.dataset.outboxCount")),
                "serverMutationCount": server.state()["mutationCount"],
                "writeKeys": server.state()["writeKeys"],
                "storage": cache_snapshot(page),
            }
            screenshot_target.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(screenshot_target), full_page=False)
            page.click("#flush-outbox")
            page.wait_for_function(
                "document.body.dataset.outboxCount === '0' && document.body.dataset.mutationCount === '1'",
                timeout=5000,
            )
            final = {
                "outboxCount": int(page.evaluate("document.body.dataset.outboxCount")),
                "serverMutationCount": server.state()["mutationCount"],
                "writeKeys": server.state()["writeKeys"],
            }
        finally:
            restarted.close()

    return {
        "userAgent": user_agent,
        "profilePersistenceMethod": "same Chromium user-data-dir closed and reopened; this is a browser/profile restart, not an OS restart",
        "beforeClose": before_close,
        "afterRestart": after_restart,
        "afterReplay": final,
    }


def cache_update_manifest(result: dict[str, object], screenshot_target: Path) -> dict[str, object]:
    before_keys = result["beforeUpdate"]["cacheKeys"]
    after_keys = result["afterUpdate"]["cacheKeys"]
    oracle = {
        "v1CachePresentBeforeUpdate": any("mobile-offline-v1" in key for key in before_keys),
        "v2CachePresentAfterUpdate": any("mobile-offline-v2" in key for key in after_keys),
        "obsoleteV1CacheDeleted": not any("mobile-offline-v1" in key for key in after_keys),
        "outboxPreservedAcrossWorkerUpdate": result["afterUpdate"]["outboxCount"] == 1,
        "replayAfterUpdateExactlyOnce": result["afterReplay"]["serverMutationCount"] == 1
        and result["afterReplay"]["outboxCount"] == 0,
    }
    oracle["pass"] = all(oracle.values())
    return {
        "schemaVersion": 1,
        "artifactType": "browser-screenshot",
        "title": "Service-worker update deletes obsolete cache keys and preserves the IndexedDB outbox",
        "methodology": {
            "capturedOn": date.today().isoformat(),
            "browser": "system Chrome headless",
            "viewport": f"{WIDTH}x{HEIGHT}",
            "updateMethod": "same-origin service-worker byte change followed by registration.update()",
        },
        "control": result,
        "oracle": oracle,
        "screenshotSha256": sha256(screenshot_target),
    }


def shell_manifest(result: dict[str, object], controls: dict[str, object], video_target: Path) -> dict[str, object]:
    empty_shell_visible = controls["emptyFetchHandlerShellVisibleAfterCut"]
    all_entries = [entry for entries in result["afterCut"]["entries"].values() for entry in entries]
    oracle = {
        "cachedShellVisibleAfterCut": result["cachedShellVisibleAfterCut"] is True,
        "serverDataPlaneCutObserved": result["serverDataPlaneCutObserved"] is True,
        "neverCachedFallbackVisibleAfterCut": result["neverCachedFallbackVisibleAfterCut"] is True,
        "fallbackLinkReturnsToShell": result["fallbackLinkReturnsToShell"] is True,
        "offlineFallbackCached": "/offline.html" in all_entries,
        "shellFallbackDiscriminates": empty_shell_visible is False,
    }
    oracle["pass"] = all(oracle.values())
    return {
        "schemaVersion": 1,
        "artifactType": "browser-capture",
        "title": "Cached shell and designed fallback survive a server-side data-plane cut",
        "methodology": {
            "capturedOn": date.today().isoformat(),
            "browser": "system Chrome headless",
            "viewport": f"{WIDTH}x{HEIGHT}",
            "networkMethod": "server-side data-plane cut after service-worker warm-up",
        },
        "control": result,
        "negativeControls": {"emptyFetchHandlerShellVisibleAfterCut": empty_shell_visible},
        "shellControls": controls,
        "oracle": oracle,
        "videoSha256": sha256(video_target),
    }


def negative_manifest(state: dict[str, object], screenshot_target: Path) -> dict[str, object]:
    oracle = {
        "unkeyedReplayDuplicates": state["mutationCount"] == 2,
        "anonymousWritesRecorded": state["anonymousWrites"] == 2,
    }
    oracle["pass"] = all(oracle.values())
    return {
        "schemaVersion": 1,
        "artifactType": "browser-screenshot",
        "title": "Unkeyed offline write replay duplicates the server mutation",
        "methodology": {
            "capturedOn": date.today().isoformat(),
            "browser": "system Chrome headless",
            "viewport": f"{WIDTH}x{HEIGHT}",
        },
        "control": state,
        "oracle": oracle,
        "screenshotSha256": sha256(screenshot_target),
    }


def storage_manifest(result: dict[str, object], screenshot_target: Path) -> dict[str, object]:
    before_keys = result["beforeClose"]["storage"]["keys"]
    after_keys = result["afterRestart"]["storage"]["keys"]
    oracle = {
        "outboxSurvivedBrowserRestart": result["afterRestart"]["outboxCount"] == 1,
        "sameWriteKeyAfterRestart": result["afterRestart"]["writeKeys"] == result["beforeClose"]["writeKeys"],
        "pagesCacheSurvivedBrowserRestart": any(key.startswith("pages-") for key in before_keys)
        and any(key.startswith("pages-") for key in after_keys),
        "replayAfterRestartExactlyOnce": result["afterReplay"]["serverMutationCount"] == 1
        and result["afterReplay"]["outboxCount"] == 0,
    }
    oracle["pass"] = all(oracle.values())
    return {
        "schemaVersion": 1,
        "artifactType": "browser-screenshot",
        "title": "IndexedDB outbox and Cache Storage survive a browser profile restart",
        "methodology": {
            "capturedOn": date.today().isoformat(),
            "browser": "system Chrome headless",
            "viewport": f"{WIDTH}x{HEIGHT}",
            "profilePersistenceMethod": result["profilePersistenceMethod"],
        },
        "userAgent": result["userAgent"],
        "control": {
            "beforeClose": result["beforeClose"],
            "afterRestart": result["afterRestart"],
            "afterReplay": result["afterReplay"],
        },
        "oracle": oracle,
        "screenshotSha256": sha256(screenshot_target),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    shell_video = out_dir / "offline-shell-fallback-evidence.mp4"
    shell_json = out_dir / "offline-shell-fallback-oracles.json"
    negative_png = out_dir / "unkeyed-negative-control.png"
    negative_json = out_dir / "unkeyed-negative-control-oracles.json"
    storage_png = out_dir / "storage-restart-evidence.png"
    storage_json = out_dir / "storage-durability-oracles.json"
    cache_update_png = out_dir / "cache-update-evidence.png"
    cache_update_json = out_dir / "cache-update-oracles.json"

    cache_update_result = capture_cache_update(cache_update_png)
    cache_update_data = cache_update_manifest(cache_update_result, cache_update_png)
    cache_update_json.write_text(json.dumps(cache_update_data, indent=2) + "\n", encoding="utf-8")

    shell_result, shell_controls = capture_shell_fallback(shell_video)
    shell_data = shell_manifest(shell_result, shell_controls, shell_video)
    shell_json.write_text(json.dumps(shell_data, indent=2) + "\n", encoding="utf-8")

    negative_state = capture_unkeyed_negative(negative_png)
    negative_data = negative_manifest(negative_state, negative_png)
    negative_json.write_text(json.dumps(negative_data, indent=2) + "\n", encoding="utf-8")

    storage_result = capture_storage_restart(storage_png)
    storage_data = storage_manifest(storage_result, storage_png)
    storage_json.write_text(json.dumps(storage_data, indent=2) + "\n", encoding="utf-8")

    passes = {
        "cacheUpdate": cache_update_data["oracle"]["pass"],
        "shell": shell_data["oracle"]["pass"],
        "negative": negative_data["oracle"]["pass"],
        "storage": storage_data["oracle"]["pass"],
    }
    print(json.dumps({"pass": all(passes.values()), "oraclePasses": passes, "outDir": str(out_dir)}))
    if not all(passes.values()):
        raise SystemExit("supporting evidence oracle failed")


if __name__ == "__main__":
    main()
