"""Capture frame-level evidence of reset-driven session invalidation."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import tempfile
import time
from datetime import UTC, datetime
from importlib.metadata import version as package_version
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

import capture_reset_browser_evidence as base

COMPANION_EVIDENCE_DIR = base.resolve_companion_evidence_dir()
KEYFRAMES_OUTPUT = COMPANION_EVIDENCE_DIR / "reset-session-invalidation-keyframes-seed-42.webp"
MANIFEST_OUTPUT = COMPANION_EVIDENCE_DIR / "reset-session-invalidation-seed-42.json"

SELECTED_FRAMES = [
    ("01-session-active-before-reset.png", "1 session active"),
    ("02-reset-completed-session-survives.png", "2 reset done, still active"),
    ("03-session-invalidated-on-sync.png", "3 invalidated on sync"),
]


def web_output_paths(web_root: Path) -> tuple[Path, Path]:
    image_dir = web_root / "src" / "assets" / "images" / "evidence" / "password-reset-test-cases"
    evidence_dir = web_root / "src" / "assets" / "evidence" / "password-reset-test-cases"
    return image_dir / KEYFRAMES_OUTPUT.name, evidence_dir / MANIFEST_OUTPUT.name


def capture_frames(work_dir: Path) -> dict:
    shot_dir = work_dir / "screenshots"
    shot_dir.mkdir(parents=True, exist_ok=True)
    events = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport=base.VIEWPORT, locale="en-US")
        page = context.new_page()
        page.goto(base.BASE_URL + base.PATH, wait_until="commit", timeout=20_000)
        base.wait_ready(page)
        sequence_start = time.perf_counter()

        def event(action: str, shot_name: str) -> None:
            page.screenshot(path=str(shot_dir / f"{shot_name}.png"), full_page=False)
            events.append({
                "tMs": round((time.perf_counter() - sequence_start) * 1000),
                "action": action,
                "observed": base.capture_state(page),
            })

        page.wait_for_timeout(400)
        base.login(page, base.INITIAL_PASSWORD)
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-session-state", "active")
        expect(page.locator("#auth-reset-sync")).to_be_visible()
        page.wait_for_timeout(700)
        event("existing-session-active-before-reset", "01-session-active-before-reset")

        base.request_token(page)
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-reset-state", "pending")
        base.open_newest_token(page)
        base.submit_new_password(page, base.NEW_PASSWORD)
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-reset-state", "completed")
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-password-version", "2")
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-session-state", "active")
        page.wait_for_timeout(800)
        event("reset-completed-existing-session-still-active", "02-reset-completed-session-survives")

        page.click("#auth-reset-sync")
        expect(page.locator("#auth-reset-lab")).to_have_attribute("data-session-state", "invalidated")
        expect(page.locator("#auth-reset-invalidated-notice")).to_have_attribute("data-error-kind", "session-invalidated")
        page.wait_for_timeout(900)
        event("next-interaction-reveals-session-invalidation", "03-session-invalidated-on-sync")

        browser_version = browser.version
        context.close()
        browser.close()

    frames = []
    for filename, label in SELECTED_FRAMES:
        path = shot_dir / filename
        frames.append({
            "file": filename,
            "label": label,
            "sha256": base.sha256(path),
            "sizeBytes": path.stat().st_size,
        })
    return {
        "events": events,
        "shotDir": shot_dir,
        "frames": frames,
        "browserVersion": browser_version,
        "playwrightVersion": package_version("playwright"),
    }


def compose_keyframes(shot_dir: Path) -> None:
    font = "C\\:/Windows/Fonts/segoeui.ttf"
    parts = []
    for index, (_, label) in enumerate(SELECTED_FRAMES):
        parts.append(
            f"[{index}:v]{base.crop_filter()},scale=340:360,"
            f"pad=340:388:0:28:color=0x0f172a,"
            f"drawtext=fontfile='{font}':text='{label}':x=8:y=6:fontsize=14:fontcolor=white[f{index}]"
        )
    filter_graph = ";".join(parts) + ";[f0][f1][f2]hstack=inputs=3[out]"
    command = ["ffmpeg", "-y"]
    for filename, _ in SELECTED_FRAMES:
        command.extend(["-i", str(shot_dir / filename)])
    command.extend([
        "-filter_complex", filter_graph,
        "-map", "[out]",
        "-frames:v", "1",
        "-c:v", "libwebp",
        "-quality", "82",
        str(KEYFRAMES_OUTPUT),
    ])
    subprocess.run(command, check=True)


def write_manifest(capture: dict, web_root: Path | None) -> dict:
    keyframes_meta = base.media_meta(KEYFRAMES_OUTPUT)
    manifest = {
        "schemaVersion": 1,
        "artifactType": "browser-state-sequence",
        "capturedAt": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "captureMethod": (
            f"Python Playwright {capture['playwrightVersion']} Chromium {capture['browserVersion']} "
            f"against {base.BASE_URL}; one browser page, {base.VIEWPORT['width']}x{base.VIEWPORT['height']} viewport; "
            "state frames cropped and composed with ffmpeg"
        ),
        "sourceScript": "resources/test-cases/authentication/password-reset-test-cases/tests/capture_reset_session_invalidation_evidence.py",
        "flow": "existing session remains active until the reset completes, then discovers invalidation on the next interaction",
        "coversTestCases": ["TC-017"],
        "seed": "42",
        "url": base.BASE_URL + base.PATH,
        "fixture": {
            "username": base.USERNAME,
            "initialPassword": base.INITIAL_PASSWORD,
            "newPassword": base.NEW_PASSWORD,
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "ffmpeg": subprocess.check_output(["ffmpeg", "-version"], text=True, stderr=subprocess.STDOUT).splitlines()[0],
        },
        "captureEdits": {
            "crop": f"{base.CROP['width']}x{base.CROP['height']} from x={base.CROP['x']}, y={base.CROP['y']} of the {base.VIEWPORT['width']}x{base.VIEWPORT['height']} viewport",
            "labels": "A fixed evidence label was added above each frame; no application action or observed state was edited.",
        },
        "sequence": capture["events"],
        "frameDigests": capture["frames"],
        "artifacts": [
            {"path": "/assets/images/evidence/password-reset-test-cases/reset-session-invalidation-keyframes-seed-42.webp", "type": "image/webp", **keyframes_meta},
        ],
    }
    payload = json.dumps(manifest, indent=2) + "\n"
    MANIFEST_OUTPUT.write_text(payload, encoding="utf-8")
    if not base.WRITE_CANONICAL:
        import sys as _sys

        _sys.path.insert(0, str(base.TESTS_DIR))
        from evidence_output import CANONICAL as _CANONICAL
        from evidence_output import compare_json_leaves

        print()
        print(f"reproduction written under {COMPANION_EVIDENCE_DIR.relative_to(base.RESOURCE_DIR)} — canonical evidence untouched")
        print("comparison vs canonical evidence:")
        for artifact in (KEYFRAMES_OUTPUT, MANIFEST_OUTPUT):
            canonical_file = _CANONICAL / artifact.name
            if not canonical_file.exists():
                print(f"  {artifact.name}: no canonical counterpart")
            elif artifact.suffix == ".json":
                compare_json_leaves(artifact, canonical_file, artifact.name)
            else:
                print(f"  {artifact.name}: media artifact re-captured (bytes differ per capture by design; canonical sha in the manifest)")
    else:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")
    if web_root is not None and base.WRITE_CANONICAL:
        web_keyframes, web_manifest = web_output_paths(web_root)
        web_keyframes.parent.mkdir(parents=True, exist_ok=True)
        web_manifest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(KEYFRAMES_OUTPUT, web_keyframes)
        web_manifest.write_text(payload, encoding="utf-8")
    return manifest


def main() -> None:
    web_root = base.resolve_web_root()
    COMPANION_EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="password-reset-session-capture-") as temp:
        capture = capture_frames(Path(temp))
        compose_keyframes(capture["shotDir"])
        manifest = write_manifest(capture, web_root)
    print(json.dumps({
        "keyframes": str(KEYFRAMES_OUTPUT),
        "manifest": str(MANIFEST_OUTPUT),
        "webSynced": web_root is not None,
        "webRoot": str(web_root) if web_root is not None else None,
        "dimensions": manifest["artifacts"][0]["dimensions"],
        "sizeBytes": manifest["artifacts"][0]["sizeBytes"],
        "events": len(manifest["sequence"]),
    }, indent=2))


if __name__ == "__main__":
    main()
