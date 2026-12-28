"""Generate deterministic SVG charts from evidence/backend-timing-data.json.

No external dependencies: the SVG is hand-built so the same JSON always
produces byte-identical output. Run after capture_timing_evidence.py once the
versioned data artifact exists.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "evidence" / "backend-timing-data.json"
OUT_DIR = ROOT / "evidence"

FONT = "font-family='system-ui,Segoe UI,Arial,sans-serif'"
MONO = "font-family='ui-monospace,Consolas,monospace'"
INK = "#1f2937"
MUTED = "#6b7280"
GRID = "#e5e7eb"
EXISTING = "#2563eb"
UNKNOWN = "#d97706"
GOOD = "#15803d"
BAD = "#b91c1c"


def fmt(value: float) -> str:
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return text if text else "0"


def strip_plot(panel_x: int, panel_y: int, panel_w: int, panel_h: int, title: str,
               existing: list[float], unknown: list[float], median_ex: float, median_un: float,
               y_max: float) -> str:
    parts = []
    n = len(existing)
    pad_l, pad_r, pad_t, pad_b = 44, 34, 26, 26
    plot_w = panel_w - pad_l - pad_r
    plot_h = panel_h - pad_t - pad_b
    x0, y0 = panel_x + pad_l, panel_y + pad_t

    def px(i: int) -> float:
        return x0 + (i + 0.5) / n * plot_w

    def py(ms: float) -> float:
        return y0 + plot_h - min(ms / y_max, 1.0) * plot_h

    parts.append(f"<text x='{panel_x + 8}' y='{panel_y + 16}' font-size='13' font-weight='600' fill='{INK}' {FONT}>{title}</text>")
    for frac in (0, 0.5, 1.0):
        gy = y0 + plot_h - frac * plot_h
        parts.append(f"<line x1='{x0}' y1='{fmt(gy)}' x2='{x0 + plot_w}' y2='{fmt(gy)}' stroke='{GRID}' stroke-width='1'/>")
        parts.append(f"<text x='{x0 - 6}' y='{fmt(gy + 4)}' font-size='10' text-anchor='end' fill='{MUTED}' {FONT}>{fmt(y_max * frac)}</text>")
    parts.append(f"<line x1='{x0}' y1='{y0 + plot_h}' x2='{x0 + plot_w}' y2='{y0 + plot_h}' stroke='{MUTED}' stroke-width='1'/>")

    for series, color, dx in ((existing, EXISTING, -2.5), (unknown, UNKNOWN, 2.5)):
        for i, ms in enumerate(series):
            parts.append(f"<circle cx='{fmt(px(i) + dx)}' cy='{fmt(py(ms))}' r='3' fill='{color}' fill-opacity='0.7'/>")

    for median, color in ((median_ex, EXISTING), (median_un, UNKNOWN)):
        my = py(median)
        parts.append(f"<line x1='{x0}' y1='{fmt(my)}' x2='{x0 + plot_w}' y2='{fmt(my)}' stroke='{color}' stroke-width='1.5' stroke-dasharray='5 3'/>")
        parts.append(f"<text x='{x0 + plot_w + 3}' y='{fmt(my + 3)}' font-size='9' fill='{color}' {FONT}>{fmt(median)}</text>")

    parts.append(f"<text x='{fmt(x0 + plot_w / 2)}' y='{fmt(y0 + plot_h + 18)}' font-size='10' text-anchor='middle' fill='{MUTED}' {FONT}>alternating attempts</text>")
    return "".join(parts)


def generate_enumeration_chart(data: dict) -> str:
    secure = data["enumeration"]["secure"]
    vuln = data["enumeration"]["vulnerable"]
    import math
    peak = max(
        max(secure["existingUserMs"] + secure["unknownUserMs"]),
        max(vuln["existingUserMs"] + vuln["unknownUserMs"]),
    )
    y_max = float(math.ceil(peak * 1.08 / 5) * 5)
    panel_w, panel_h = 470, 220
    width, height = 980, 300
    parts = [
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>",
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>",
        f"<text x='16' y='24' font-size='15' font-weight='700' fill='{INK}' {FONT}>Authentication timing per attempt - secure fixture vs vulnerable fixture</text>",
        f"<text x='16' y='42' font-size='11' fill='{MUTED}' {FONT}>Measured with the companion harness (httpx 0.28, 20 alternating wrong-password attempts per user). Dashed lines are medians.</text>",
        strip_plot(0, 52, panel_w, panel_h, "Secure mode: overlapping distributions (pass)", secure["existingUserMs"], secure["unknownUserMs"], secure["medianExistingMs"], secure["medianUnknownMs"], y_max),
        strip_plot(panel_w + 20, 52, panel_w, panel_h, "Vulnerable mode: separated medians (fail)", vuln["existingUserMs"], vuln["unknownUserMs"], vuln["medianExistingMs"], vuln["medianUnknownMs"], y_max),
        f"<circle cx='16' cy='{height - 14}' r='4' fill='{EXISTING}' fill-opacity='0.75'/><text x='26' y='{height - 10}' font-size='11' fill='{INK}' {FONT}>existing user, wrong password</text>",
        f"<circle cx='280' cy='{height - 14}' r='4' fill='{UNKNOWN}' fill-opacity='0.75'/><text x='290' y='{height - 10}' font-size='11' fill='{INK}' {FONT}>unknown user</text>",
        "</svg>",
    ]
    return "".join(parts) + "\n"


def generate_throttling_chart(data: dict) -> str:
    width, height = 1010, 260
    cell_w, cell_h = 46, 34
    x0, row_gap = 150, 26
    y_secure, y_vuln = 92, 92 + cell_h + row_gap

    def cell_color(status: int, probe: bool) -> str:
        if probe:
            return GOOD if status in {423, 429} else BAD
        return "#9ca3af" if status == 401 else GOOD

    def row(y: int, label: str, block: dict) -> str:
        parts = [f"<text x='16' y='{y + 21}' font-size='12' font-weight='600' fill='{INK}' {FONT}>{label}</text>"]
        for a in block["attempts"]:
            x = x0 + (a["attempt"] - 1) * (cell_w + 4)
            color = cell_color(a["status"], False)
            parts.append(f"<rect x='{x}' y='{y}' width='{cell_w}' height='{cell_h}' rx='4' fill='{color}'/>")
            parts.append(f"<text x='{fmt(x + cell_w / 2)}' y='{y + 15}' font-size='10' text-anchor='middle' fill='#ffffff' {MONO}>{a['status']}</text>")
            parts.append(f"<text x='{fmt(x + cell_w / 2)}' y='{y + 28}' font-size='9' text-anchor='middle' fill='#f3f4f6' {MONO}>#{a['attempt']}</text>")
        probe = block["correctPasswordProbe"]
        x = x0 + 15 * (cell_w + 4) + 18
        color = cell_color(probe["status"], True)
        parts.append(f"<rect x='{x}' y='{y}' width='{cell_w + 30}' height='{cell_h}' rx='4' fill='{color}'/>")
        parts.append(f"<text x='{fmt(x + (cell_w + 30) / 2)}' y='{y + 15}' font-size='10' text-anchor='middle' fill='#ffffff' {MONO}>{probe['status']}</text>")
        parts.append(f"<text x='{fmt(x + (cell_w + 30) / 2)}' y='{y + 28}' font-size='9' text-anchor='middle' fill='#f3f4f6' {MONO}>probe</text>")
        return "".join(parts)

    first = data["throttling"]["secure"]["firstProtectedAttempt"]
    parts = [
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>",
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>",
        f"<text x='16' y='24' font-size='15' font-weight='700' fill='{INK}' {FONT}>Throttling engagement - 15 consecutive wrong passwords, then one correct-password probe</text>",
        f"<text x='16' y='42' font-size='11' fill='{MUTED}' {FONT}>Secure fixture blocks attempt #{first} onward and keeps blocking the correct password; the vulnerable fixture never engages and the probe signs in.</text>",
        f"<text x='{x0}' y='76' font-size='10' fill='{MUTED}' {FONT}>wrong-password attempts 1-15</text>",
        f"<text x='{width - 16}' y='76' font-size='10' text-anchor='end' fill='{MUTED}' {FONT}>correct password</text>",
        row(y_secure, "Secure (pass)", data["throttling"]["secure"]),
        row(y_vuln, "Vulnerable (fail)", data["throttling"]["vulnerable"]),
        f"<rect x='16' y='{height - 30}' width='12' height='12' rx='2' fill='#9ca3af'/><text x='34' y='{height - 20}' font-size='11' fill='{INK}' {FONT}>401 normal failure</text>",
        f"<rect x='170' y='{height - 30}' width='12' height='12' rx='2' fill='{GOOD}'/><text x='188' y='{height - 20}' font-size='11' fill='{INK}' {FONT}>429 protection active / probe blocked</text>",
        f"<rect x='440' y='{height - 30}' width='12' height='12' rx='2' fill='{BAD}'/><text x='458' y='{height - 20}' font-size='11' fill='{INK}' {FONT}>200 probe signed in - protection absent</text>",
        "</svg>",
    ]
    return "".join(parts) + "\n"


def main() -> None:
    import sys

    from evidence_output import compare_with_canonical, resolve_evidence_dir

    out_dir = resolve_evidence_dir("--write-canonical" in sys.argv)
    out_dir.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    outputs = {
        "enumeration-timing.svg": generate_enumeration_chart(data),
        "throttling-ramp.svg": generate_throttling_chart(data),
    }
    for name, svg in outputs.items():
        (out_dir / name).write_text(svg, encoding="utf-8", newline="")
        print(f"wrote {out_dir / name} ({len(svg)} chars)")
    compare_with_canonical(out_dir, list(outputs))


if __name__ == "__main__":
    main()
