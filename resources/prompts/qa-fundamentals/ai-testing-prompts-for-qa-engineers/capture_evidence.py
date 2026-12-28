#!/usr/bin/env python3
"""Capture video and keyframe evidence of the playground oracle behaviors.

Records the same deterministic behaviors that validate_playground.py asserts,
this time at a human-visible pace with video recording enabled. Requires
ffmpeg on PATH for mp4 conversion and keyframe composites.

Outputs land in evidence/:
- llm-streaming-oracles-seed-42.mp4 / llm-streaming-keyframes-seed-42.webp
- registration-error-retry-seed-42.mp4 / registration-keyframes-seed-42.webp
- capture-manifest.json with observed DOM facts for every keyframe
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
import sys as _sys

from evidence_output import CANONICAL as _CANONICAL
from evidence_output import compare_json_leaves, resolve_evidence_dir  # noqa: E402

# canonical evidence lives in evidence/; reproduction runs write to runs/<timestamp>/evidence
# unless --write-canonical explicitly requests the maintenance overwrite
_WRITE_CANONICAL = "--write-canonical" in _sys.argv
EVIDENCE = resolve_evidence_dir(_WRITE_CANONICAL)
RAW = EVIDENCE / "raw"
VIEWPORT = {"width": 1280, "height": 720}

STREAMING_URL = "https://qapractices.com/playground/llm-chat/streaming/?seed=42&errorRate=50"
REGISTRATION_URL = "https://qapractices.com/playground/practice-form/registration/?seed=42&errorRate=50"


def wait_state(page, locator, name: str, expected: str, timeout_ms: int = 12000) -> None:
    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        if locator.get_attribute(name) == expected:
            return
        page.wait_for_timeout(100)
    actual = locator.get_attribute(name)
    raise AssertionError(f"{name} expected {expected!r}, got {actual!r}")


def accept_cookies(page) -> None:
    button = page.locator("#cookie-accept")
    try:
        button.first.wait_for(state="visible", timeout=6000)
        button.first.click()
        page.wait_for_timeout(400)
    except Exception:
        pass


def ffmpeg(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True)


def convert_video(webm: Path, mp4: Path) -> None:
    ffmpeg(["-ss", "4", "-i", str(webm), "-c:v", "libx264", "-profile:v", "baseline", "-pix_fmt", "yuv420p", "-crf", "28", "-movflags", "+faststart", "-an", str(mp4)])


def composite(frames: list[Path], out: Path) -> None:
    inputs = []
    for f in frames:
        inputs += ["-i", str(f)]
    n = len(frames)
    scaled = "".join(f"[{i}]scale=640:-2[f{i}];" for i in range(n))
    layout = "|".join(f"{i*640}_0" for i in range(n))
    stack = "".join(f"[f{i}]" for i in range(n)) + f"xstack=inputs={n}:layout={layout}"
    ffmpeg([*inputs, "-filter_complex", scaled + stack, "-frames:v", "1", str(out)])


CONSENT_INIT = (
    "try { localStorage.setItem('qa-practices-cookie-consent', "
    "JSON.stringify({essential: true, analytics: true, advertising: true})); } catch (e) {}"
)


def capture_streaming(playwright) -> dict[str, object]:
    browser = playwright.chromium.launch(headless=True)
    context = browser.new_context(
        viewport=VIEWPORT,
        record_video_dir=str(RAW),
        record_video_size=VIEWPORT,
    )
    context.add_init_script(CONSENT_INIT)
    page = context.new_page()
    facts: dict[str, object] = {}

    page.goto(STREAMING_URL, wait_until="domcontentloaded")
    accept_cookies(page)
    page.locator("#chat-input").wait_for(state="visible", timeout=15000)
    page.wait_for_function(
        "document.querySelector('#chat-input') && !document.querySelector('#chat-input').hasAttribute('value')",
        timeout=10000,
    )
    page.wait_for_timeout(800)

    assistants = page.locator("[data-message-id][data-streaming]")

    def ask(text: str) -> None:
        page.locator("#chat-input").fill(text)
        page.wait_for_timeout(350)
        page.locator("#chat-send").click()

    ask("How do I test streaming?")
    first = assistants.nth(0)
    wait_state(page, first, "data-streaming", "done")
    assert "checksum 0c9c6580" in first.inner_text()
    page.wait_for_timeout(1200)
    first.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    page.screenshot(path=str(RAW / "stream-kf1-done.png"))
    facts["firstMessage"] = {
        "state": "done",
        "checksum": "0c9c6580",
        "charCount": first.get_attribute("data-char-count"),
        "totalChars": first.get_attribute("data-total-chars"),
    }

    ask("Why is my test flaky?")
    second = assistants.nth(1)
    wait_state(page, second, "data-streaming", "error")
    page.wait_for_timeout(1200)
    second.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    page.screenshot(path=str(RAW / "stream-kf2-error.png"))
    facts["secondMessageError"] = {
        "state": "error",
        "charCount": second.get_attribute("data-char-count"),
        "totalChars": second.get_attribute("data-total-chars"),
    }
    page.locator("#chat-retry").click()
    wait_state(page, second, "data-streaming", "done")
    assert "checksum 1a1bd392" in second.inner_text()
    facts["secondMessageRetry"] = {"state": "done", "checksum": "1a1bd392"}

    ask("Which locator should I use?")
    third = assistants.nth(2)
    wait_state(page, third, "data-streaming", "streaming", timeout_ms=6000)
    page.wait_for_timeout(1500)
    page.locator("#chat-stop").click()
    wait_state(page, third, "data-streaming", "stopped")
    page.wait_for_timeout(1000)
    third.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    page.screenshot(path=str(RAW / "stream-kf3-stopped.png"))
    facts["thirdMessageStopped"] = {
        "state": "stopped",
        "charCount": third.get_attribute("data-char-count"),
        "totalChars": third.get_attribute("data-total-chars"),
    }
    old_third_id = third.get_attribute("data-message-id")
    page.locator("#chat-regenerate").click()
    wait_state(page, third, "data-streaming", "done")
    assert "checksum e358fbd6" in third.inner_text()
    facts["thirdMessageRegenerated"] = {
        "state": "done",
        "checksum": "e358fbd6",
        "messageIdChanged": third.get_attribute("data-message-id") != old_third_id,
    }

    ask("Tell me more")
    fourth = assistants.nth(3)
    page.wait_for_timeout(4000)
    fourth.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    page.screenshot(path=str(RAW / "stream-kf4-hung.png"))
    facts["fourthMessageHung"] = {
        "stateAfterFourSeconds": fourth.get_attribute("data-streaming"),
        "charCount": fourth.get_attribute("data-char-count"),
        "totalChars": fourth.get_attribute("data-total-chars"),
    }
    page.wait_for_timeout(800)

    context.close()
    browser.close()
    return facts


def fill_valid_registration(page, pause: int = 250) -> None:
    page.locator("#pf-firstName").fill("Ada")
    page.wait_for_timeout(pause)
    page.locator("#pf-lastName").fill("Lovelace")
    page.wait_for_timeout(pause)
    page.locator("#pf-username").fill("available_qa_user")
    wait_state(page, page.locator("#pf-username"), "data-username-state", "available")
    page.locator("#pf-email").fill("ada@example.test")
    page.wait_for_timeout(pause)
    page.locator("#pf-password").fill("correct horse")
    page.wait_for_timeout(pause)
    page.locator("#pf-confirmPassword").fill("correct horse")
    page.wait_for_timeout(pause)
    page.locator("#pf-birthDate").fill("1990-12-10")
    page.wait_for_timeout(pause)
    page.select_option("#pf-country", "us")
    wait_state(page, page.locator("#pf-state"), "data-select-state", "ready")
    page.select_option("#pf-state", "ca")
    wait_state(page, page.locator("#pf-city"), "data-select-state", "ready")
    page.select_option("#pf-city", "san-francisco")
    page.wait_for_timeout(pause)
    page.locator("#pf-gender-other").check()
    page.locator("#pf-interest-automation").check()
    page.locator("#pf-terms").check()


def capture_registration(playwright) -> dict[str, object]:
    browser = playwright.chromium.launch(headless=True)
    context = browser.new_context(
        viewport=VIEWPORT,
        record_video_dir=str(RAW),
        record_video_size=VIEWPORT,
    )
    context.add_init_script(CONSENT_INIT)
    page = context.new_page()
    facts: dict[str, object] = {}

    page.goto(REGISTRATION_URL, wait_until="domcontentloaded")
    page.locator("[data-client-ready='true']").wait_for(state="attached", timeout=15000)
    accept_cookies(page)
    page.wait_for_timeout(600)

    fill_valid_registration(page)
    page.locator("#pf-submit").scroll_into_view_if_needed()
    page.wait_for_timeout(600)
    page.screenshot(path=str(RAW / "reg-kf1-filled.png"))

    form = page.locator("#pf-registration-form")
    page.locator("#pf-submit").dblclick()
    wait_state(page, form, "data-form-state", "error")
    page.locator("#pf-server-error").scroll_into_view_if_needed()
    page.wait_for_timeout(1600)
    page.screenshot(path=str(RAW / "reg-kf2-error.png"))
    facts["firstSubmit"] = {
        "state": "error",
        "submitAttempts": form.get_attribute("data-submit-attempts"),
        "ignoredClicks": form.get_attribute("data-ignored-submit-clicks"),
    }

    page.locator("#pf-submit").scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    page.locator("#pf-submit").click()
    wait_state(page, form, "data-submit-attempts", "2")
    wait_state(page, form, "data-form-state", "error")
    page.locator("#pf-server-error").scroll_into_view_if_needed()
    page.wait_for_timeout(1600)
    facts["secondSubmit"] = {"state": "error", "submitAttempts": "2"}

    page.locator("#pf-submit").click()
    wait_state(page, form, "data-form-state", "success")
    reference = page.locator("#pf-success-reference").get_attribute("data-reference")
    assert reference and re.fullmatch(r"REG-[0-9A-F]{8}", reference)
    page.locator("#pf-success-reference").scroll_into_view_if_needed()
    page.wait_for_timeout(1300)
    page.screenshot(path=str(RAW / "reg-kf3-success.png"))
    facts["thirdSubmit"] = {"state": "success", "reference": reference, "submitAttempts": "3"}
    page.wait_for_timeout(800)

    context.close()
    browser.close()
    return facts


def latest_webm(exclude: set[Path]) -> Path:
    candidates = sorted(RAW.glob("*.webm"), key=lambda p: p.stat().st_mtime)
    for c in reversed(candidates):
        if c not in exclude:
            return c
    raise FileNotFoundError("no webm recorded")


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for old in RAW.glob("*.webm"):
        old.unlink()

    manifest: dict[str, object] = {"captured": time.strftime("%Y-%m-%d"), "videos": {}}
    used: set[Path] = set()

    with sync_playwright() as playwright:
        facts = capture_streaming(playwright)
        webm = latest_webm(used)
        used.add(webm)
        convert_video(webm, EVIDENCE / "llm-streaming-oracles-seed-42.mp4")
        composite(
            [RAW / "stream-kf1-done.png", RAW / "stream-kf2-error.png", RAW / "stream-kf4-hung.png"],
            EVIDENCE / "llm-streaming-keyframes-seed-42.webp",
        )
        manifest["videos"]["llm-streaming-oracles-seed-42.mp4"] = {"url": STREAMING_URL, "facts": facts}

        facts = capture_registration(playwright)
        webm = latest_webm(used)
        used.add(webm)
        convert_video(webm, EVIDENCE / "registration-error-retry-seed-42.mp4")
        composite(
            [RAW / "reg-kf1-filled.png", RAW / "reg-kf2-error.png", RAW / "reg-kf3-success.png"],
            EVIDENCE / "registration-keyframes-seed-42.webp",
        )
        manifest["videos"]["registration-error-retry-seed-42.mp4"] = {"url": REGISTRATION_URL, "facts": facts}

    (EVIDENCE / "capture-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("capture complete")
    print(json.dumps(manifest, indent=2))
    if not _WRITE_CANONICAL:
        print()
        print(f"reproduction written under {EVIDENCE.relative_to(ROOT)} — canonical evidence untouched")
        print("comparison vs canonical evidence:")
        canonical_manifest = _CANONICAL / "capture-manifest.json"
        if canonical_manifest.exists():
            compare_json_leaves(EVIDENCE / "capture-manifest.json", canonical_manifest, "capture-manifest.json")
        for media in sorted(EVIDENCE.glob("*.mp4")) + sorted(EVIDENCE.glob("*.webp")):
            print(f"  {media.name}: media artifact re-captured (bytes differ per capture by design)")
    else:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")


if __name__ == "__main__":
    main()
