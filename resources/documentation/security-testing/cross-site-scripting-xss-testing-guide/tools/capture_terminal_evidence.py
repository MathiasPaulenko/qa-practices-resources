#!/usr/bin/env python3
# Requires: Python 3.12, requests 2.32, Pillow 10, ffmpeg on PATH
"""Capture the companion probe run as timestamped terminal evidence.

Starts the local harness, runs the exact probe commands the guide documents
against the defended and vulnerable endpoints, records timestamped stdout
into a JSON manifest, and renders an mp4 terminal playback from that capture.

Every command carries its expected exit code: the probe MUST exit 1 on the
vulnerable endpoint and 0 on the defended one. The capture aborts when the
observed exit code diverges, so a green artifact proves discrimination
rather than theatrics.

    python tools/capture_terminal_evidence.py --web-root D:/Proyectos/codigo/qa-practices-web
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, UTC
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

COMPANION = Path(__file__).resolve().parents[1]
REPO_ROOT = COMPANION.parents[3]
sys.path.insert(0, str(COMPANION / "harness"))

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
DATE_STAMP = datetime.now(UTC).strftime("%Y-%m-%d")
PORT = 8123
BASE = f"http://127.0.0.1:{PORT}"

COMMANDS = [
    {
        "argv": ["scripts/reflected_xss_probe.py", "--url", f"{BASE}/search-encoded"],
        "expectExit": 0,
        "note": "defended endpoint escapes the canary, probe passes",
    },
    {
        "argv": ["scripts/reflected_xss_probe.py", "--url", f"{BASE}/search-raw"],
        "expectExit": 1,
        "note": "vulnerable endpoint reflects verbatim, probe must fail the build",
    },
    {
        "argv": ["scripts/csp_verifier.py", "--url", f"{BASE}/loose-csp"],
        "expectExit": 0,
        "note": "loose policy surfaces the unsafe-inline warning",
    },
    {
        "argv": ["scripts/csp_verifier.py", "--url", f"{BASE}/strict-csp"],
        "expectExit": 0,
        "note": "strict policy reports script-src 'self' OK",
    },
    {
        "argv": ["scripts/csp_verifier.py", "--url", f"{BASE}/no-csp"],
        "expectExit": 1,
        "note": "missing header must fail the audit",
    },
]


def start_harness() -> None:
    from http.server import ThreadingHTTPServer

    from xss_harness import HarnessHandler

    server = ThreadingHTTPServer(("127.0.0.1", PORT), HarnessHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    import requests

    for _ in range(50):
        try:
            requests.get(f"{BASE}/no-reflect", timeout=1)
            return
        except requests.ConnectionError:
            time.sleep(0.1)
    raise RuntimeError("harness did not come up")


def run_capture() -> dict:
    started_at = datetime.now(UTC)
    started_monotonic = time.perf_counter()
    lines = []
    segments = []

    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    for spec in COMMANDS:
        display = "python " + " ".join(spec["argv"])
        lines.append({
            "tMs": round((time.perf_counter() - started_monotonic) * 1000),
            "text": "$ " + display,
        })
        # PYTHONUNBUFFERED reproduces what a reader sees in a real terminal:
        # piped stdout is block-buffered by default, which would collapse the
        # whole run's timestamps into the process-exit flush.
        process = subprocess.Popen(
            [sys.executable] + spec["argv"],
            cwd=COMPANION,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )
        seg_lines = []
        assert process.stdout is not None
        for raw_line in process.stdout:
            elapsed_ms = round((time.perf_counter() - started_monotonic) * 1000)
            clean = ANSI_RE.sub("", raw_line).rstrip("\r\n")
            entry = {"tMs": elapsed_ms, "text": clean}
            lines.append(entry)
            seg_lines.append(entry)
        exit_code = process.wait()
        segments.append({
            "command": display,
            "exitCode": exit_code,
            "expectedExitCode": spec["expectExit"],
            "note": spec["note"],
            "lineCount": len(seg_lines),
        })

    duration_ms = round((time.perf_counter() - started_monotonic) * 1000)
    output = "\n".join(line["text"] for line in lines) + "\n"
    mismatches = [s for s in segments if s["exitCode"] != s["expectedExitCode"]]

    return {
        "schemaVersion": 1,
        "artifactType": "terminal-capture",
        "commands": [segment["command"] for segment in segments],
        "workingDirectory": "resources/documentation/security-testing/cross-site-scripting-xss-testing-guide",
        "capturedAt": started_at.isoformat().replace("+00:00", "Z"),
        "harness": f"harness/xss_harness.py on {BASE} (local mock, escaped/verbatim reflection variants)",
        "environment": {
            "python": platform.python_version(),
            "platform": platform.system().lower(),
            "arch": platform.machine(),
        },
        "discrimination": "every command carries the exit code the guide promises; capture aborts on mismatch",
        "segments": segments,
        "exitCodesMatchExpectations": not mismatches,
        "durationMs": duration_ms,
        "outputSha256": hashlib.sha256(output.encode("utf-8")).hexdigest(),
        "lineCount": len(lines),
        "lines": lines,
    }


def terminal_font(size):
    try:
        return ImageFont.truetype("consola.ttf", size)
    except OSError:
        return ImageFont.load_default()


def line_color(line: str) -> str:
    if line.startswith("$"):
        return "#7dd3fc"
    if "REFLECTED_UNENCODED" in line or "NO CSP HEADER" in line:
        return "#f87171"
    if "WARNING" in line:
        return "#fbbf24"
    if "REFLECTED_ENCODED" in line or "OK:" in line:
        return "#4ade80"
    return "#e5e7eb"


def render_terminal_frame(lines, path: Path, title: str) -> None:
    width, height = 1120, 630
    image = Image.new("RGB", (width, height), "#0b1020")
    draw = ImageDraw.Draw(image)
    font = terminal_font(16)
    small_font = terminal_font(12)

    draw.rectangle((0, 0, width, 42), fill="#111827")
    draw.ellipse((18, 14, 30, 26), fill="#ef4444")
    draw.ellipse((38, 14, 50, 26), fill="#f59e0b")
    draw.ellipse((58, 14, 70, 26), fill="#22c55e")
    draw.text((88, 12), title, font=small_font, fill="#94a3b8")

    max_chars = 118
    max_rows = 21
    visible = [line for line in lines if line.strip()][-max_rows:]
    y = 58
    for line in visible:
        rendered = line if len(line) <= max_chars else line[: max_chars - 1] + "…"
        draw.text((24, y), rendered, font=font, fill=line_color(line))
        y += 26

    draw.rectangle((0, height - 28, width, height), fill="#111827")
    draw.text(
        (24, height - 22),
        "Rendered from timestamped stdout; raw capture manifest linked beside the video.",
        font=small_font,
        fill="#64748b",
    )
    image.save(path)


def generate_terminal_video(capture: dict, frame_dir: Path, mp4_path: Path, title: str) -> None:
    shutil.rmtree(frame_dir, ignore_errors=True)
    frame_dir.mkdir(parents=True, exist_ok=True)

    state = []
    events = []
    for line in capture["lines"]:
        state.append(line["text"])
        if line["text"].strip():
            events.append({"tMs": line["tMs"], "lines": list(state)})

    if not events:
        raise RuntimeError("capture has no printable output")

    frame_paths = []
    previous_t = 0
    for index, event in enumerate(events, start=1):
        frame = frame_dir / f"frame{index:03d}.png"
        render_terminal_frame(event["lines"], frame, title)
        # Presentation pacing: real gaps collapse to a readable 0.35-1.6 s per
        # line. The manifest keeps the real tMs timeline; the video pacing is
        # display-only and noted here rather than hidden.
        gap = max(0.35, min(1.6, (event["tMs"] - previous_t) / 1000))
        frame_paths.append((frame, gap))
        previous_t = event["tMs"]

    final_frame, _ = frame_paths[-1]
    concat_path = frame_dir / "concat.txt"
    concat_lines = []
    for frame, duration in frame_paths:
        concat_lines.append(f"file '{frame.name}'")
        concat_lines.append(f"duration {duration:.2f}")
    concat_lines.append(f"file '{final_frame.name}'")
    concat_lines.append("duration 3.00")
    concat_lines.append(f"file '{final_frame.name}'")
    concat_path.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", concat_path.name,
            "-vf", "scale=1120:630:force_original_aspect_ratio=decrease,pad=1120:630:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
            "-c:v", "libx264", "-profile:v", "baseline", "-crf", "28", "-preset", "veryslow",
            "-movflags", "+faststart",
            "-an",
            str(mp4_path),
        ],
        cwd=frame_dir,
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture terminal evidence")
    parser.add_argument(
        "--web-root",
        default=str(REPO_ROOT.parent / "qa-practices-web"),
        help="path to the qa-practices-web checkout that ships the evidence",
    )
    parser.add_argument("--slug", default="xss-probes-terminal-run")
    args = parser.parse_args()

    web_root = Path(args.web_root)
    image_dir = web_root / "src" / "assets" / "images" / "evidence" / "cross-site-scripting-xss-testing-guide"
    evidence_dir = web_root / "src" / "assets" / "evidence" / "cross-site-scripting-xss-testing-guide"
    work_dir = web_root / "scratch" / "xss-terminal-capture" / "frames"
    image_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    start_harness()
    capture = run_capture()

    capture_json = evidence_dir / f"{args.slug}-{DATE_STAMP}.json"
    capture_json.write_text(json.dumps(capture, indent=2) + "\n", encoding="utf-8")
    if not capture["exitCodesMatchExpectations"]:
        raise RuntimeError(
            "exit codes diverged from what the guide promises; capture aborted, see " + str(capture_json)
        )

    mp4_path = image_dir / f"{args.slug}-{DATE_STAMP}.mp4"
    title = "reflected_xss_probe.py + csp_verifier.py vs local harness — captured terminal output"
    generate_terminal_video(capture, work_dir, mp4_path, title)
    print(f"manifest {capture['lineCount']} lines | video {mp4_path.stat().st_size} bytes at {mp4_path}")


if __name__ == "__main__":
    main()
