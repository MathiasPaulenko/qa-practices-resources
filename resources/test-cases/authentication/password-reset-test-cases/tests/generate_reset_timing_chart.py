"""Generate a deterministic SVG chart from evidence/reset-timing-data.json."""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "evidence" / "reset-timing-data.json"
OUT_PATH = ROOT / "evidence" / "enumeration-timing.svg"

FONT = "font-family='system-ui,Segoe UI,Arial,sans-serif'"
INK = "#1f2937"
MUTED = "#6b7280"
GRID = "#e5e7eb"
REGISTERED = "#2563eb"
UNKNOWN = "#d97706"


def fmt(value: float) -> str:
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return text if text else "0"


def strip_plot(panel_x: int, panel_y: int, panel_w: int, panel_h: int, title: str,
               registered: list[float], unknown: list[float], median_reg: float, median_un: float,
               y_max: float) -> str:
    parts = []
    n = len(registered)
    pad_l, pad_r, pad_t, pad_b = 44, 38, 26, 26
    plot_w = panel_w - pad_l - pad_r
    plot_h = panel_h - pad_t - pad_b
    x0, y0 = panel_x + pad_l, panel_y + pad_t

    def px(index: int) -> float:
        return x0 + (index + 0.5) / n * plot_w

    def py(ms: float) -> float:
        return y0 + plot_h - min(ms / y_max, 1.0) * plot_h

    parts.append(f"<text x='{panel_x + 8}' y='{panel_y + 16}' font-size='13' font-weight='600' fill='{INK}' {FONT}>{title}</text>")
    for frac in (0, 0.5, 1.0):
        gy = y0 + plot_h - frac * plot_h
        parts.append(f"<line x1='{x0}' y1='{fmt(gy)}' x2='{x0 + plot_w}' y2='{fmt(gy)}' stroke='{GRID}' stroke-width='1'/>")
        parts.append(f"<text x='{x0 - 6}' y='{fmt(gy + 4)}' font-size='10' text-anchor='end' fill='{MUTED}' {FONT}>{fmt(y_max * frac)}</text>")
    parts.append(f"<line x1='{x0}' y1='{y0 + plot_h}' x2='{x0 + plot_w}' y2='{y0 + plot_h}' stroke='{MUTED}' stroke-width='1'/>")

    for series, color, dx in ((registered, REGISTERED, -2.5), (unknown, UNKNOWN, 2.5)):
        for index, ms in enumerate(series):
            parts.append(f"<circle cx='{fmt(px(index) + dx)}' cy='{fmt(py(ms))}' r='3' fill='{color}' fill-opacity='0.72'/>")

    for median, color in ((median_reg, REGISTERED), (median_un, UNKNOWN)):
        my = py(median)
        parts.append(f"<line x1='{x0}' y1='{fmt(my)}' x2='{x0 + plot_w}' y2='{fmt(my)}' stroke='{color}' stroke-width='1.5' stroke-dasharray='5 3'/>")
        parts.append(f"<text x='{x0 + plot_w + 3}' y='{fmt(my + 3)}' font-size='9' fill='{color}' {FONT}>{fmt(median)}</text>")

    parts.append(f"<text x='{fmt(x0 + plot_w / 2)}' y='{fmt(y0 + plot_h + 18)}' font-size='10' text-anchor='middle' fill='{MUTED}' {FONT}>alternating reset requests</text>")
    return "".join(parts)


def generate_chart(data: dict) -> str:
    secure = data["enumeration"]["secure"]
    vulnerable = data["enumeration"]["vulnerable"]
    peak = max(
        max(secure["registeredMs"] + secure["unknownMs"]),
        max(vulnerable["registeredMs"] + vulnerable["unknownMs"]),
    )
    y_max = float(math.ceil(peak * 1.08 / 5) * 5)
    panel_w, panel_h = 470, 220
    width, height = 980, 300
    parts = [
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>",
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>",
        f"<text x='16' y='24' font-size='15' font-weight='700' fill='{INK}' {FONT}>Password-reset request timing - secure fixture vs vulnerable fixture</text>",
        f"<text x='16' y='42' font-size='11' fill='{MUTED}' {FONT}>Measured with the companion harness (httpx 0.28, 20 alternating requests per group). Dashed lines are medians.</text>",
        strip_plot(0, 52, panel_w, panel_h, "Secure mode: overlapping distributions (pass)", secure["registeredMs"], secure["unknownMs"], secure["medianRegisteredMs"], secure["medianUnknownMs"], y_max),
        strip_plot(panel_w + 20, 52, panel_w, panel_h, "Vulnerable mode: separated medians (fail)", vulnerable["registeredMs"], vulnerable["unknownMs"], vulnerable["medianRegisteredMs"], vulnerable["medianUnknownMs"], y_max),
        f"<circle cx='16' cy='{height - 14}' r='4' fill='{REGISTERED}' fill-opacity='0.75'/><text x='26' y='{height - 10}' font-size='11' fill='{INK}' {FONT}>registered email</text>",
        f"<circle cx='180' cy='{height - 14}' r='4' fill='{UNKNOWN}' fill-opacity='0.75'/><text x='190' y='{height - 10}' font-size='11' fill='{INK}' {FONT}>unknown email</text>",
        "</svg>",
    ]
    return "".join(parts) + "\n"


def main() -> None:
    import sys

    from evidence_output import compare_with_canonical, resolve_evidence_dir

    out_dir = resolve_evidence_dir("--write-canonical" in sys.argv)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / OUT_PATH.name
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    svg = generate_chart(data)
    out_path.write_text(svg, encoding="utf-8", newline="")
    print(f"wrote {OUT_PATH} ({len(svg)} chars)")


if __name__ == "__main__":
    main()
    compare_with_canonical(out_dir, ["enumeration-timing.svg"])
