"""Capture the write-replay evidence used by the offline mobile checklist."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import urllib.request
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright

from offline_mobile_harness import harness

WIDTH, HEIGHT = 960, 540


def post(url: str) -> str:
    request = urllib.request.Request(url, method="POST", data=b"")
    with urllib.request.urlopen(request, timeout=5) as response:
        return response.read().decode("utf-8")


def convert_video(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-i", str(source),
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "28", "-movflags", "+faststart", str(target),
    ], check=True, capture_output=True)


def capture_write_video(video_target: Path) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as tmp, harness() as server, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, slow_mo=180)
        context = browser.new_context(
            viewport={"width": WIDTH, "height": HEIGHT},
            service_workers="allow",
            record_video_dir=tmp,
            record_video_size={"width": WIDTH, "height": HEIGHT},
        )
        page = context.new_page()
        page.goto(server.base_url + "/", wait_until="domcontentloaded")
        page.wait_for_function("document.body.dataset.swActive === 'yes'", timeout=8000)
        page.wait_for_timeout(700)
        post(server.base_url + "/__reset")
        page.click("#write-keyed")
        page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
        page.wait_for_timeout(1000)
        after_drop = {
            "outboxCount": int(page.evaluate("document.body.dataset.outboxCount")),
            "serverMutationCount": server.state()["mutationCount"],
        }
        page.reload(wait_until="domcontentloaded")
        page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
        page.wait_for_timeout(900)
        after_reload = {
            "outboxCount": int(page.evaluate("document.body.dataset.outboxCount")),
            "serverMutationCount": server.state()["mutationCount"],
        }
        page.click("#flush-outbox")
        page.wait_for_function(
            "document.body.dataset.outboxCount === '0' && document.body.dataset.mutationCount === '1'",
            timeout=5000,
        )
        page.wait_for_timeout(1400)
        after_replay = {
            "outboxCount": int(page.evaluate("document.body.dataset.outboxCount")),
            "serverMutationCount": server.state()["mutationCount"],
            "writeKeys": server.state()["writeKeys"],
        }
        video = page.video
        context.close()
        raw_video = Path(video.path())
        browser.close()
        convert_video(raw_video, video_target)
    return {"afterDrop": after_drop, "afterReload": after_reload, "afterReplay": after_replay}


def run_negative_write_control() -> dict[str, object]:
    with harness() as server, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT}, service_workers="allow")
        page = context.new_page()
        page.goto(server.base_url + "/", wait_until="domcontentloaded")
        page.wait_for_function("document.body.dataset.swActive === 'yes'", timeout=8000)
        post(server.base_url + "/__reset")
        page.click("#write-unkeyed")
        page.wait_for_function("document.body.dataset.outboxCount === '1'", timeout=5000)
        page.click("#flush-outbox")
        page.wait_for_function("document.body.dataset.mutationCount === '2'", timeout=5000)
        state = server.state()
        browser.close()
        return state


def run_shell_controls() -> dict[str, object]:
    result: dict[str, object] = {}
    with harness() as server, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT}, service_workers="allow")
        page = context.new_page()
        page.goto(server.base_url + "/", wait_until="domcontentloaded")
        page.wait_for_function("document.body.dataset.swActive === 'yes'", timeout=8000)
        post(server.base_url + "/__cut")
        page.reload(wait_until="domcontentloaded")
        result["cachedShellVisibleAfterCut"] = page.locator("[data-testid=app-shell]").is_visible()
        page.goto(server.base_url + "/never-cached", wait_until="domcontentloaded")
        result["neverCachedFallbackVisibleAfterCut"] = page.locator("[data-testid=offline-banner]").is_visible()
        post(server.base_url + "/__restore")
        browser.close()

    with harness(empty_sw=True) as server, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT}, service_workers="allow")
        page = context.new_page()
        page.goto(server.base_url + "/", wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        post(server.base_url + "/__cut")
        try:
            page.reload(wait_until="domcontentloaded", timeout=5000)
        except Exception:
            pass
        result["emptyFetchHandlerShellVisibleAfterCut"] = page.locator("[data-testid=app-shell]").is_visible()
        if not server.network_up:
            post(server.base_url + "/__restore")
        browser.close()
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--json", required=True, type=Path)
    args = parser.parse_args()

    write_oracles = capture_write_video(args.video)
    negative_write = run_negative_write_control()
    shell_controls = run_shell_controls()
    empty_shell_visible = shell_controls.pop("emptyFetchHandlerShellVisibleAfterCut")
    video_sha256 = hashlib.sha256(args.video.read_bytes()).hexdigest()
    manifest = {
        "schemaVersion": 1,
        "artifactType": "browser-capture",
        "title": "Dropped offline write response survives reload and replays exactly once",
        "methodology": {
            "capturedOn": date.today().isoformat(),
            "browser": "system Chrome headless",
            "viewport": f"{WIDTH}x{HEIGHT}",
            "networkMethod": "server-side data-plane cut plus response destruction after write acceptance",
            "reason": "browser offline emulation alone does not reliably govern service-worker-initiated requests across engines",
        },
        "control": write_oracles,
        "negativeControls": {
            "unkeyedWrite": negative_write,
            "emptyFetchHandlerShellVisibleAfterCut": empty_shell_visible,
        },
        "shellControls": shell_controls,
        "oracle": {
            "keyedMutationCountExactlyOne": write_oracles["afterReplay"]["serverMutationCount"] == 1,
            "keyedOutboxPersistedAcrossReload": write_oracles["afterReload"]["outboxCount"] == 1,
            "unkeyedNegativeControlDuplicates": negative_write["mutationCount"] == 2,
            "shellFallbackDiscriminates": (
                shell_controls["cachedShellVisibleAfterCut"] is True
                and shell_controls["neverCachedFallbackVisibleAfterCut"] is True
                and empty_shell_visible is False
            ),
        },
        "videoSha256": video_sha256,
    }
    manifest["oracle"]["pass"] = all(manifest["oracle"].values())
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"pass": manifest["oracle"]["pass"], "video": str(args.video), "json": str(args.json)}))
    if not manifest["oracle"]["pass"]:
        raise SystemExit("evidence oracle failed discrimination checks")


if __name__ == "__main__":
    main()
