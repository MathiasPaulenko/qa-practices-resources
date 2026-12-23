#!/usr/bin/env python3
"""Render the device-cloud break-even chart as a deterministic SVG.

All rates come from data/device-cloud-pricing.json; the crossover annotations
are computed, never hardcoded, so a pricing edit changes the chart.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PRICING = ROOT / "data" / "device-cloud-pricing.json"
DEFAULT_OUTPUT = ROOT / "assets" / "device-cloud-breakeven.svg"
DEFAULT_MOBILE_OUTPUT = ROOT / "assets" / "device-cloud-breakeven-mobile.svg"

AWS_COLOR = "#b45309"
BROWSERSTACK_COLOR = "#2563eb"
AWS_SLOT_COLOR = "#7c3aed"
GRID_COLOR = "#e8edf3"
TEXT_COLOR = "#172033"
MUTED_COLOR = "#526071"

MAX_MINUTES = 3000
MAX_DOLLARS = 540


def crossovers(pricing: dict[str, Any]) -> dict[str, float]:
    aws_rate = pricing["awsDeviceFarm"]["meteredRatePerDeviceMinute"]
    aws_slot = pricing["awsDeviceFarm"]["unmeteredSlotPerMonth"]
    browserstack_flat = pricing["browserStackAppAutomate"]["deviceCloudPerParallelPerMonthAnnualBilling"]
    return {
        "awsVsBrowserstack": browserstack_flat / aws_rate,
        "awsVsUnmeteredSlot": aws_slot / aws_rate,
        "browserstackFlat": browserstack_flat,
        "awsSlot": aws_slot,
        "awsRate": aws_rate,
    }


def render(width: int, height: int, mobile: bool, pricing: dict[str, Any]) -> str:
    data = crossovers(pricing)
    left = 58 if not mobile else 46
    right = width - (170 if not mobile else 16)
    top = 108 if not mobile else 128
    bottom = height - (64 if not mobile else 82)

    def mx(minutes: float) -> float:
        return left + (right - left) * minutes / MAX_MINUTES

    def my(dollars: float) -> float:
        return bottom - (bottom - top) * dollars / MAX_DOLLARS

    end_x = mx(MAX_MINUTES)
    aws_end_y = my(MAX_MINUTES * data["awsRate"])

    grid = []
    for dollars in range(0, MAX_DOLLARS + 1, 100):
        y = round(my(dollars), 1)
        grid.append(f'<line x1="{left}" y1="{y}" x2="{right}" y2="{y}" stroke="{GRID_COLOR}" stroke-width="1"/>')
        grid.append(f'<text x="{left - 8}" y="{y + 4}" class="tick" text-anchor="end">${dollars}</text>')
    for minutes in range(0, MAX_MINUTES + 1, 500):
        x = round(mx(minutes), 1)
        grid.append(f'<text x="{x}" y="{bottom + 20}" class="tick" text-anchor="middle">{minutes:,}</text>')

    bx = round(mx(data["awsVsBrowserstack"]), 1)
    sx = round(mx(data["awsVsUnmeteredSlot"]), 1)
    annotations = f'''
  <line x1="{bx}" y1="{round(my(data["browserstackFlat"]), 1)}" x2="{bx}" y2="{bottom}" stroke="{AWS_COLOR}" stroke-width="1" stroke-dasharray="4 4"/>
  <circle cx="{bx}" cy="{round(my(data["browserstackFlat"]), 1)}" r="5" fill="{AWS_COLOR}"/>
  <text x="{bx - 6}" y="{bottom + 38}" class="cross" text-anchor="end">{data["awsVsBrowserstack"]:,.0f} device-min</text>
  <line x1="{sx}" y1="{round(my(data["awsSlot"]), 1)}" x2="{sx}" y2="{bottom}" stroke="{AWS_SLOT_COLOR}" stroke-width="1" stroke-dasharray="4 4"/>
  <circle cx="{sx}" cy="{round(my(data["awsSlot"]), 1)}" r="5" fill="{AWS_SLOT_COLOR}"/>
  <text x="{sx + 6}" y="{bottom + 38}" class="cross" text-anchor="start">{data["awsVsUnmeteredSlot"]:,.0f} device-min</text>'''

    if mobile:
        title = '<text x="20" y="34" class="title">Where metered device minutes</text>\n  <text x="20" y="58" class="title">stop being cheap</text>'
        subtitle = f'<text x="20" y="84" class="subtitle">Monthly cost vs device-minutes · AWS metered</text>\n  <text x="20" y="103" class="subtitle">${data["awsRate"]:.2f}/min vs flat subscriptions, 1 parallel</text>'
        labels = f'''
  <text x="{end_x - 4}" y="{aws_end_y - 8}" class="series" fill="{AWS_COLOR}" text-anchor="end">AWS metered</text>
  <text x="{left + 4}" y="{round(my(data["browserstackFlat"]), 1) - 6}" class="series" fill="{BROWSERSTACK_COLOR}">BrowserStack</text>
  <text x="{left + 4}" y="{round(my(data["awsSlot"]), 1) - 6}" class="series" fill="{AWS_SLOT_COLOR}">AWS unmetered</text>'''
        note = '<text x="20" y="{}" class="note">Crossovers from data/device-cloud-pricing.json</text>'.format(height - 12)
    else:
        title = '<text x="42" y="40" class="title">Where metered device minutes stop being cheap</text>'
        subtitle = f'<text x="42" y="66" class="subtitle">Monthly cost vs device-minutes per month · AWS metered at ${data["awsRate"]:.2f}/device-minute against flat subscriptions with one parallel</text>'
        labels = f'''
  <text x="{end_x + 8}" y="{aws_end_y + 4}" class="series" fill="{AWS_COLOR}">AWS metered</text>
  <text x="{end_x + 8}" y="{round(my(data["browserstackFlat"]), 1) + 4}" class="series" fill="{BROWSERSTACK_COLOR}">BrowserStack 1 parallel</text>
  <text x="{end_x + 8}" y="{round(my(data["awsSlot"]), 1) + 4}" class="series" fill="{AWS_SLOT_COLOR}">AWS unmetered slot</text>'''
        note = '<text x="42" y="{}" class="note">Crossovers computed from data/device-cloud-pricing.json (checked {}); excludes free trial minutes and taxes.</text>'.format(height - 12, pricing["checked"])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">Device cloud break-even: metered minutes versus flat subscriptions</title>
  <desc id="desc">AWS Device Farm metered at {data["awsRate"]:.2f} dollars per device-minute crosses the {data["browserstackFlat"]:.0f} dollar BrowserStack parallel at {data["awsVsBrowserstack"]:,.0f} device-minutes per month and the {data["awsSlot"]:.0f} dollar AWS unmetered slot at {data["awsVsUnmeteredSlot"]:,.0f} device-minutes per month.</desc>
  <style>
    text {{ font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; fill: {TEXT_COLOR}; }}
    .title {{ font-size: {"22" if mobile else "24"}px; font-weight: 700; }}
    .subtitle {{ font-size: {"13" if mobile else "14"}px; fill: {MUTED_COLOR}; }}
    .tick {{ font-size: 12px; fill: {MUTED_COLOR}; }}
    .cross {{ font-size: 12px; font-weight: 600; fill: {TEXT_COLOR}; }}
    .series {{ font-size: {"12" if mobile else "13"}px; font-weight: 600; }}
    .note {{ font-size: {"11" if mobile else "13"}px; fill: {MUTED_COLOR}; }}
  </style>
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  {title}
  {subtitle}
  {chr(10).join(grid)}
  <line x1="{left}" y1="{bottom}" x2="{end_x}" y2="{round(aws_end_y, 1)}" stroke="{AWS_COLOR}" stroke-width="3"/>
  <line x1="{left}" y1="{round(my(data["browserstackFlat"]), 1)}" x2="{end_x}" y2="{round(my(data["browserstackFlat"]), 1)}" stroke="{BROWSERSTACK_COLOR}" stroke-width="3"/>
  <line x1="{left}" y1="{round(my(data["awsSlot"]), 1)}" x2="{end_x}" y2="{round(my(data["awsSlot"]), 1)}" stroke="{AWS_SLOT_COLOR}" stroke-width="3"/>
  {annotations}
  {labels}
  {note}
</svg>
'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pricing", type=Path, default=DEFAULT_PRICING)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--mobile-output", type=Path, default=DEFAULT_MOBILE_OUTPUT)
    args = parser.parse_args()
    pricing = json.loads(args.pricing.read_text(encoding="utf-8"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.mobile_output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(980, 480, False, pricing))
    with args.mobile_output.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(380, 452, True, pricing))
    print(args.output)
    print(args.mobile_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
