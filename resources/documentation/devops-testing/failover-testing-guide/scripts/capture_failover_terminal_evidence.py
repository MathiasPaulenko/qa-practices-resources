#!/usr/bin/env python3
# Requires: Python 3.11+, Pillow 10+, ffmpeg/ffprobe on PATH, Docker
"""Capture a fresh failover drill reproduction as timestamped terminal evidence.

The script runs the real PostgreSQL and HAProxy drills for a new evidence date,
records timestamped stdout, renders a compact mp4 terminal playback, and writes
a JSON manifest with command exit codes and video probe metadata. The capture
aborts when a command exit code diverges from the expected green run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
import sys as _sys

_sys.path.insert(0, str(ROOT / "scripts"))
from evidence_output import resolve_subdir  # noqa: E402

# canonical outputs live in evidence/; reproduction runs write to runs/<timestamp>/evidence
# unless --write-canonical explicitly requests the maintenance overwrite
EVIDENCE_DIR = resolve_subdir("evidence", "--write-canonical" in _sys.argv)
ARTIFACTS_DIR = resolve_subdir("artifacts", "--write-canonical" in _sys.argv)
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def command_specs(datestamp: str) -> list[dict[str, object]]:
    return [
        {
            "argv": ["scripts/postgres_failover_drill.py", "--date", datestamp],
            "expectExit": 0,
            "note": "PostgreSQL reproduction drill must pass and write its evidence bundle",
        },
        {
            "argv": ["scripts/lb_failover_drill.py", "--date", datestamp],
            "expectExit": 0,
            "note": "HAProxy reproduction drill must pass and write its evidence bundle",
        },
        {
            "argv": ["-m", "pytest", "-q", "tests/test_artifact_contracts.py"],
            "expectExit": 0,
            "note": "artifact contract suite must pass after the reproduction run",
        },
    ]


def display_command(argv: list[str]) -> str:
    return "python " + " ".join(argv)


def run_capture(datestamp: str) -> dict[str, object]:
    started_at = datetime.now(UTC)
    started_monotonic = time.perf_counter()
    lines: list[dict[str, object]] = []
    segments: list[dict[str, object]] = []
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}

    def append(text: str) -> None:
        lines.append({"tMs": round((time.perf_counter() - started_monotonic) * 1000), "text": text})

    for spec in command_specs(datestamp):
        argv = [str(part) for part in spec["argv"]]
        display = display_command(argv)
        append("$ " + display)
        process = subprocess.Popen(
            [sys.executable] + argv,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=env,
        )
        seg_lines: list[dict[str, object]] = []
        assert process.stdout is not None
        for raw_line in process.stdout:
            clean = ANSI_RE.sub("", raw_line).rstrip("\r\n")
            entry = {"tMs": round((time.perf_counter() - started_monotonic) * 1000), "text": clean}
            lines.append(entry)
            seg_lines.append(entry)
        exit_code = process.wait()
        expected = int(spec["expectExit"])
        append(f"[capture] exit {exit_code} (expected {expected})")
        segments.append(
            {
                "command": display,
                "exitCode": exit_code,
                "expectedExitCode": expected,
                "note": spec["note"],
                "lineCount": len(seg_lines),
            }
        )

    duration_ms = round((time.perf_counter() - started_monotonic) * 1000)
    output = "\n".join(str(line["text"]) for line in lines) + "\n"
    mismatches = [segment for segment in segments if segment["exitCode"] != segment["expectedExitCode"]]
    return {
        "schemaVersion": 1,
        "artifactType": "failover-terminal-capture",
        "captureDate": datestamp,
        "commands": [segment["command"] for segment in segments],
        "workingDirectory": "resources/documentation/devops-testing/failover-testing-guide",
        "capturedAt": started_at.isoformat().replace("+00:00", "Z"),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.system().lower(),
            "arch": platform.machine(),
        },
        "evidenceFiles": [
            f"evidence/postgres-failover-drill-{datestamp}.json",
            f"evidence/postgres-failover-probes-{datestamp}.csv",
            f"evidence/postgres-read-probes-{datestamp}.csv",
            f"evidence/lb-failover-drill-{datestamp}.json",
            f"evidence/lb-failover-probes-{datestamp}.csv",
        ],
        "discrimination": "every command carries the exit code the companion promises; capture aborts on mismatch",
        "segments": segments,
        "exitCodesMatchExpectations": not mismatches,
        "durationMs": duration_ms,
        "outputSha256": hashlib.sha256(output.encode("utf-8")).hexdigest(),
        "lineCount": len(lines),
        "lines": lines,
    }


def terminal_font(size: int) -> ImageFont.ImageFont:
    for candidate in ("consola.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def line_color(line: str) -> str:
    lowered = line.lower()
    if line.startswith("$"):
        return "#7dd3fc"
    if "[capture] exit 0" in line or " passed" in lowered or '"standby_rejoin_verified": true' in line:
        return "#4ade80"
    if "[capture] exit" in line or "failed" in lowered or "traceback" in lowered:
        return "#f87171"
    if "timeout" in lowered or "warning" in lowered:
        return "#fbbf24"
    if line.startswith("[") and " event " in line:
        return "#93c5fd"
    if line.startswith("wrote "):
        return "#4ade80"
    return "#e5e7eb"


def render_terminal_frame(lines: list[str], path: Path, title: str) -> None:
    width, height = 960, 540
    image = Image.new("RGB", (width, height), "#0b1020")
    draw = ImageDraw.Draw(image)
    font = terminal_font(14)
    small_font = terminal_font(11)

    draw.rectangle((0, 0, width, 38), fill="#111827")
    draw.ellipse((15, 12, 26, 23), fill="#ef4444")
    draw.ellipse((33, 12, 44, 23), fill="#f59e0b")
    draw.ellipse((51, 12, 62, 23), fill="#22c55e")
    draw.text((76, 11), title, font=small_font, fill="#94a3b8")

    max_chars = 102
    max_rows = 22
    visible = [line for line in lines if line.strip()][-max_rows:]
    y = 50
    for line in visible:
        rendered = line if len(line) <= max_chars else line[: max_chars - 1] + "…"
        draw.text((20, y), rendered, font=font, fill=line_color(line))
        y += 21

    draw.rectangle((0, height - 26, width, height), fill="#111827")
    draw.text(
        (20, height - 20),
        "Rendered from timestamped stdout; the JSON capture manifest keeps exact timings and exit codes.",
        font=small_font,
        fill="#64748b",
    )
    image.save(path)


def generate_terminal_video(capture: dict[str, object], frame_dir: Path, mp4_path: Path, title: str) -> None:
    state: list[str] = []
    events: list[dict[str, object]] = []
    for line in capture["lines"]:
        text = str(line["text"])
        state.append(text)
        if text.strip():
            events.append({"tMs": int(line["tMs"]), "lines": list(state)})
    if not events:
        raise RuntimeError("capture has no printable output")

    frame_paths: list[tuple[Path, float]] = []
    previous_t = 0
    for index, event in enumerate(events, start=1):
        frame = frame_dir / f"frame{index:03d}.png"
        render_terminal_frame([str(line) for line in event["lines"]], frame, title)
        real_gap = (int(event["tMs"]) - previous_t) / 1000
        gap = max(0.20, min(1.10, real_gap))
        frame_paths.append((frame, gap))
        previous_t = int(event["tMs"])

    final_frame, _ = frame_paths[-1]
    concat_path = frame_dir / "concat.txt"
    concat_lines: list[str] = []
    for frame, duration in frame_paths:
        concat_lines.append(f"file '{frame.name}'")
        concat_lines.append(f"duration {duration:.2f}")
    concat_lines.append(f"file '{final_frame.name}'")
    concat_lines.append("duration 2.50")
    concat_lines.append(f"file '{final_frame.name}'")
    concat_path.write_text("\n".join(concat_lines) + "\n", encoding="utf-8", newline="\n")

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_path.name,
            "-vf",
            "scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
            "-c:v",
            "libx264",
            "-profile:v",
            "baseline",
            "-crf",
            "28",
            "-preset",
            "veryslow",
            "-movflags",
            "+faststart",
            "-an",
            str(mp4_path),
        ],
        cwd=frame_dir,
        check=True,
    )


def probe_video(mp4_path: Path) -> dict[str, object]:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,width,height,pix_fmt,duration",
            "-show_entries",
            "format=duration,size",
            "-of",
            "json",
            str(mp4_path),
        ],
        text=True,
        capture_output=True,
        check=True,
    )
    raw = json.loads(result.stdout)
    stream = raw["streams"][0]
    return {
        "codec": stream["codec_name"],
        "width": int(stream["width"]),
        "height": int(stream["height"]),
        "pixFmt": stream["pix_fmt"],
        "durationSeconds": round(float(raw["format"]["duration"]), 3),
        "bytes": int(raw["format"]["size"]),
        "sha256": hashlib.sha256(mp4_path.read_bytes()).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture failover drill terminal evidence")
    parser.add_argument("--date", default=datetime.now(UTC).date().isoformat())
    args = parser.parse_args()

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    capture_path = EVIDENCE_DIR / f"failover-terminal-capture-{args.date}.json"
    mp4_path = ARTIFACTS_DIR / f"failover-terminal-run-{args.date}.mp4"

    capture = run_capture(args.date)
    capture_path.write_text(json.dumps(capture, indent=2) + "\n", encoding="utf-8", newline="\n")
    if not capture["exitCodesMatchExpectations"]:
        raise RuntimeError(f"exit codes diverged from the green drill contract; see {capture_path}")

    with tempfile.TemporaryDirectory(prefix="failover-terminal-frames-") as temp_dir:
        generate_terminal_video(
            capture,
            Path(temp_dir),
            mp4_path,
            "postgres_failover_drill.py + lb_failover_drill.py + pytest — captured stdout",
        )
    capture["video"] = probe_video(mp4_path)
    capture["video"]["path"] = f"artifacts/{mp4_path.name}"
    capture_path.write_text(json.dumps(capture, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"capture {capture['lineCount']} lines | video {mp4_path.stat().st_size} bytes at {mp4_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
