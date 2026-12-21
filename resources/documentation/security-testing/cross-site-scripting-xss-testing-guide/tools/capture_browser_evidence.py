#!/usr/bin/env python3
# Requires: Python 3.12, playwright 1.4x (chromium installed), ffmpeg on PATH
"""Capture browser evidence of context-dependent XSS execution.

Drives headless Chromium through the attribute-injection lab in three beats
that mirror the guide's central lesson:

  1. the canonical <script> payload reflected raw inside an <input value>
     attribute stays inert — no console output, no execution;
  2. a quote-and-event breakout payload in the same sink fires (console proof
     plus a visible crimson background painted by the payload itself);
  3. the same breakout payload against the encoded variant is entity-escaped
     and dies as inert text.

Console events are captured independently by Playwright and stored in the
manifest with timestamps. The capture aborts if any expectation fails, so a
shipped artifact proves the browser actually discriminated the three states.

    python tools/capture_browser_evidence.py --web-root D:/Proyectos/codigo/qa-practices-web
"""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
import threading
import time
from datetime import datetime, UTC
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

COMPANION = Path(__file__).resolve().parents[1]
REPO_ROOT = COMPANION.parents[3]
sys.path.insert(0, str(COMPANION / "harness"))

DATE_STAMP = datetime.now(UTC).strftime("%Y-%m-%d")
PORT = 8124
BASE = f"http://127.0.0.1:{PORT}"

GENERIC_PAYLOAD = "<script>console.log('XSS_CONFIRMED')</script>"
BREAKOUT_PAYLOAD = (
    '" onfocus="console.log(\'ATTR_XSS_FIRED\');'
    'document.body.style.background=\'#7f1d1d\'" autofocus="'
)

BEATS = [
    {
        "id": "generic-payload-inert",
        "narrative": "generic <script> canary reflected raw inside the value attribute",
        "mode": "raw",
        "payload": GENERIC_PAYLOAD,
        "expectConsole": None,
        "expectBackground": "",
        "holdMs": 3000,
    },
    {
        "id": "breakout-executes",
        "narrative": "quote-and-event breakout in the same sink, payload paints the background crimson",
        "mode": "raw",
        "payload": BREAKOUT_PAYLOAD,
        "expectConsole": "ATTR_XSS_FIRED",
        "expectBackground": "rgb(127, 29, 29)",
        "holdMs": 3500,
    },
    {
        "id": "breakout-encoded-inert",
        "narrative": "same breakout payload entity-encoded, inert text inside the attribute",
        "mode": "encoded",
        "payload": BREAKOUT_PAYLOAD,
        "expectConsole": None,
        "expectBackground": "",
        "holdMs": 3000,
    },
]


def start_harness() -> None:
    from http.server import ThreadingHTTPServer

    from xss_harness import HarnessHandler

    server = ThreadingHTTPServer(("127.0.0.1", PORT), HarnessHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    import requests

    for _ in range(50):
        try:
            requests.get(f"{BASE}/no-reflect", timeout=1)
            return
        except requests.ConnectionError:
            time.sleep(0.1)
    raise RuntimeError("harness did not come up")


def run_browser_capture(work_dir: Path) -> tuple[dict, Path]:
    started_at = datetime.now(UTC)
    started_monotonic = time.perf_counter()
    video_dir = work_dir / "raw-video"
    video_dir.mkdir(parents=True, exist_ok=True)

    beats_result = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=str(video_dir),
            record_video_size={"width": 1280, "height": 720},
        )
        page = context.new_page()
        console_events = []
        page.on(
            "console",
            lambda msg: console_events.append({
                "tMs": round((time.perf_counter() - started_monotonic) * 1000),
                "type": msg.type,
                "text": msg.text,
            }),
        )

        for beat in BEATS:
            url = f"{BASE}/attribute-lab?mode={beat['mode']}&q={quote(beat['payload'], safe='')}"
            beat_start = round((time.perf_counter() - started_monotonic) * 1000)
            events_before = len(console_events)
            page.goto(url)
            page.wait_for_timeout(beat["holdMs"])
            background = page.evaluate("document.body.style.background")
            beat_events = console_events[events_before:]
            fired = any(beat["expectConsole"] in e["text"] for e in beat_events) if beat["expectConsole"] else False
            unexpected_fire = any("XSS_CONFIRMED" in e["text"] or "ATTR_XSS_FIRED" in e["text"] for e in beat_events)

            if beat["expectConsole"]:
                passed = fired and background == beat["expectBackground"]
            else:
                passed = (not unexpected_fire) and background == beat["expectBackground"]

            beats_result.append({
                "id": beat["id"],
                "narrative": beat["narrative"],
                "url": url,
                "mode": beat["mode"],
                "payload": beat["payload"],
                "startedMs": beat_start,
                "consoleEvents": beat_events,
                "bodyBackground": background,
                "expectationMet": passed,
            })

        context.close()
        browser.close()

    raw_videos = sorted(video_dir.glob("*.webm"), key=lambda f: f.stat().st_mtime)
    if not raw_videos:
        raise RuntimeError("playwright produced no webm recording")
    raw_webm = raw_videos[-1]

    duration_ms = round((time.perf_counter() - started_monotonic) * 1000)
    manifest = {
        "schemaVersion": 1,
        "artifactType": "browser-capture",
        "capturedAt": started_at.isoformat().replace("+00:00", "Z"),
        "harness": f"harness/xss_harness.py /attribute-lab on {BASE} (local reflection lab)",
        "environment": {
            "python": platform.python_version(),
            "platform": platform.system().lower(),
            "browser": "chromium headless (playwright)",
            "viewport": "1280x720",
        },
        "discrimination": "capture aborts unless beat 1 stays silent, beat 2 fires console+background, beat 3 stays silent",
        "beats": beats_result,
        "allExpectationsMet": all(b["expectationMet"] for b in beats_result),
        "consoleEvents": console_events,
        "durationMs": duration_ms,
        "rawWebmSha256": hashlib.sha256(raw_webm.read_bytes()).hexdigest(),
    }
    return manifest, raw_webm


def convert_to_mp4(raw_webm: Path, mp4_path: Path) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(raw_webm),
            "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "baseline", "-crf", "28", "-preset", "veryslow",
            "-movflags", "+faststart",
            "-an",
            str(mp4_path),
        ],
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture browser evidence")
    parser.add_argument(
        "--web-root",
        default=str(REPO_ROOT.parent / "qa-practices-web"),
        help="path to the qa-practices-web checkout that ships the evidence",
    )
    parser.add_argument("--slug", default="xss-attribute-context-breakout")
    args = parser.parse_args()

    web_root = Path(args.web_root)
    image_dir = web_root / "src" / "assets" / "images" / "evidence" / "cross-site-scripting-xss-testing-guide"
    evidence_dir = web_root / "src" / "assets" / "evidence" / "cross-site-scripting-xss-testing-guide"
    work_dir = web_root / "scratch" / "xss-browser-capture"
    image_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    start_harness()
    manifest, raw_webm = run_browser_capture(work_dir)

    mp4_path = image_dir / f"{args.slug}-{DATE_STAMP}.mp4"
    convert_to_mp4(raw_webm, mp4_path)
    manifest["mp4Sha256"] = hashlib.sha256(mp4_path.read_bytes()).hexdigest()
    manifest["mp4Bytes"] = mp4_path.stat().st_size

    capture_json = evidence_dir / f"{args.slug}-{DATE_STAMP}.json"
    capture_json.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if not manifest["allExpectationsMet"]:
        failed = [b["id"] for b in manifest["beats"] if not b["expectationMet"]]
        raise RuntimeError(f"browser capture failed discrimination on beats {failed}; see {capture_json}")

    print(f"beats {[b['id'] for b in manifest['beats']]} all green | video {mp4_path.stat().st_size} bytes at {mp4_path}")


if __name__ == "__main__":
    main()
