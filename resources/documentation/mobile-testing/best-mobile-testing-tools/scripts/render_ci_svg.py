#!/usr/bin/env python3
"""Render the FrontRow CI execution funnel as a deterministic SVG."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "frontrow-ci-summary.json"
DEFAULT_OUTPUT = ROOT / "assets" / "frontrow-ci-execution-funnel.svg"
DEFAULT_MOBILE_OUTPUT = ROOT / "assets" / "frontrow-ci-execution-funnel-mobile.svg"


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def bar(x: int, y: int, width: int, label: str, count: int, color: str) -> str:
    bar_width = max(2, round(width * count / 30)) if count else 0
    parts = [
        f'<text x="{x}" y="{y + 15}" class="label">{esc(label)}</text>',
        f'<rect x="{x + 245}" y="{y}" width="{width}" height="22" rx="4" class="track"/>',
    ]
    if count:
        parts.append(f'<rect x="{x + 245}" y="{y}" width="{bar_width}" height="22" rx="4" fill="{color}"/>')
    parts.append(f'<text x="{x + 255 + width}" y="{y + 16}" class="value">{count}</text>')
    return "\n".join(parts)


def render(summary: dict[str, Any]) -> str:
    maestro = summary["workflows"]["maestro-android"]
    browserstack = summary["workflows"]["browserstack-appium"]
    width = 500
    rows = [
        ("Maestro workflow failed", maestro["workflowFailures"], "#b91c1c"),
        ("Maestro test command ran", maestro["testCommandRuns"], "#2563eb"),
        ("Appium workflow succeeded", browserstack["workflowSuccesses"], "#15803d"),
        ("Appium test command ran", browserstack["testCommandRuns"], "#2563eb"),
    ]
    body = "\n".join(bar(42, 112 + index * 52, width, label, count, color) for index, (label, count, color) in enumerate(rows))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="380" viewBox="0 0 900 380" role="img" aria-labelledby="title desc">
  <title id="title">FrontRow mobile CI workflow status versus test execution</title>
  <desc id="desc">Thirty sampled Maestro runs all failed before the test command. Thirty sampled BrowserStack Appium runs were green but all skipped the test command because credentials were absent.</desc>
  <style>
    text {{ font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; fill: #172033; }}
    .title {{ font-size: 24px; font-weight: 700; }}
    .subtitle {{ font-size: 14px; fill: #526071; }}
    .label {{ font-size: 15px; font-weight: 600; }}
    .value {{ font-size: 15px; font-weight: 700; }}
    .track {{ fill: #e8edf3; }}
    .note {{ font-size: 13px; fill: #526071; }}
  </style>
  <rect width="900" height="380" fill="#ffffff"/>
  <text x="42" y="44" class="title">A green or red workflow is not proof that mobile tests ran</text>
  <text x="42" y="70" class="subtitle">Last 30 public runs per workflow in majdukovic/frontrow, 6 September–5 October 2026</text>
  {body}
  <text x="42" y="340" class="note">Source: data/frontrow-ci-runs.csv and data/frontrow-ci-summary.json. “Ran” means the named test step was not skipped.</text>
</svg>
'''


def mobile_bar(x: int, y: int, width: int, label: str, count: int, color: str) -> str:
    bar_width = max(4, round(width * count / 30)) if count else 0
    parts = [
        f'<text x="{x}" y="{y}" class="label">{esc(label)}</text>',
        f'<rect x="{x}" y="{y + 12}" width="{width}" height="24" rx="5" class="track"/>',
    ]
    if count:
        parts.append(f'<rect x="{x}" y="{y + 12}" width="{bar_width}" height="24" rx="5" fill="{color}"/>')
    parts.append(f'<text x="{x + width + 16}" y="{y + 30}" class="value">{count}</text>')
    return "\n".join(parts)


def render_mobile(summary: dict[str, Any]) -> str:
    maestro = summary["workflows"]["maestro-android"]
    browserstack = summary["workflows"]["browserstack-appium"]
    width = 292
    rows = [
        ("Maestro workflow failed", maestro["workflowFailures"], "#b91c1c"),
        ("Maestro test command ran", maestro["testCommandRuns"], "#2563eb"),
        ("Appium workflow succeeded", browserstack["workflowSuccesses"], "#15803d"),
        ("Appium test command ran", browserstack["testCommandRuns"], "#2563eb"),
    ]
    body = "\n".join(mobile_bar(20, 142 + index * 82, width, label, count, color) for index, (label, count, color) in enumerate(rows))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="380" height="540" viewBox="0 0 380 540" role="img" aria-labelledby="title desc">
  <title id="title">FrontRow mobile CI workflow status versus test execution</title>
  <desc id="desc">Thirty sampled Maestro runs all failed before the test command. Thirty sampled BrowserStack Appium runs were green but all skipped the test command because credentials were absent.</desc>
  <style>
    text {{ font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; fill: #172033; }}
    .title {{ font-size: 22px; font-weight: 700; }}
    .subtitle {{ font-size: 15px; fill: #526071; }}
    .label {{ font-size: 17px; font-weight: 600; }}
    .value {{ font-size: 17px; font-weight: 700; }}
    .track {{ fill: #e8edf3; }}
    .note {{ font-size: 14px; fill: #526071; }}
  </style>
  <rect width="380" height="540" fill="#ffffff"/>
  <text x="20" y="36" class="title">A green or red workflow is not</text>
  <text x="20" y="61" class="title">proof that mobile tests ran</text>
  <text x="20" y="88" class="subtitle">Last 30 public runs per workflow in</text>
  <text x="20" y="108" class="subtitle">majdukovic/frontrow · 6 Sep–5 Oct 2026</text>
  {body}
  <text x="20" y="470" class="note">Source: data/frontrow-ci-runs.csv and</text>
  <text x="20" y="492" class="note">data/frontrow-ci-summary.json. “Ran” means</text>
  <text x="20" y="514" class="note">the named test step was not skipped.</text>
</svg>
'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--mobile-output", type=Path, default=DEFAULT_MOBILE_OUTPUT)
    args = parser.parse_args()
    summary = json.loads(args.input.read_text(encoding="utf-8"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.mobile_output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(summary))
    with args.mobile_output.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(render_mobile(summary))
    print(args.output)
    print(args.mobile_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
