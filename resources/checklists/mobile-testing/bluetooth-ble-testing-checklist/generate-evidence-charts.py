#!/usr/bin/env python3
"""Generate deterministic SVG evidence charts from the versioned measurement artifact.

Reads only `throughput-results.json` — the chart is a measurement rendered, not
an illustration. Regeneration is byte-identical between runs because every value
comes from the artifact and no wall-clock data is involved.

Usage: python generate-evidence-charts.py
"""
import json
from html import escape
from pathlib import Path

FONT = "system-ui,Segoe UI,Arial,sans-serif"
ROOT = Path(__file__).resolve().parent
ARTIFACT = ROOT / "throughput-results.json"


def text(x, y, value, size=11, fill="#1f2937", anchor="start", weight="400"):
    return (
        f"<text x='{x}' y='{y}' font-size='{size}' text-anchor='{anchor}' "
        f"font-weight='{weight}' fill='{fill}' font-family='{FONT}'>{escape(str(value))}</text>"
    )


def line(x1, y1, x2, y2, stroke="#e5e7eb", width=1, dash=None):
    dash_attr = f" stroke-dasharray='{dash}'" if dash else ""
    return f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{stroke}' stroke-width='{width}'{dash_attr}/>"


def fmt(value):
    return f"{value:,.0f}".replace(",", " ") if value >= 1000 else f"{value:.0f}"


def write_svg(path, width, height, parts):
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>"
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>"
        + "".join(parts)
        + "</svg>"
    )
    path.write_text(svg + "\n", encoding="utf-8", newline="\n")


def throughput_chart(rows, output, width, height, compact=False):
    """Vertical bars: effective notification throughput per negotiated ATT MTU.

    The mechanism the chart teaches: notifications per second drop as MTU grows,
    but payload per notification grows faster — the fixed 3-byte ATT header is
    amortized over more payload bytes.
    """
    left, right, top, bottom = (56, 16, 78, 124) if not compact else (48, 10, 74, 120)
    plot_w = width - left - right
    plot_h = height - top - bottom
    y_max = 9000

    def y(kbps):
        return top + plot_h - kbps / y_max * plot_h

    slot = plot_w / len(rows)
    bar_w = min(slot * 0.52, 92 if not compact else 56)

    parts = [
        text(16, 24, "Measured BLE notification throughput by ATT MTU", 15, weight="700"),
        text(
            16,
            42,
            "Two virtual bumble controllers, ideal link: numbers are protocol-stack cost,",
        ),
        text(16, 58, "not radio performance — the scaling shape is what transfers to hardware."),
    ]

    for step in range(4):
        value = y_max * step / 3
        yy = y(value)
        parts.append(line(left, yy, width - right, yy))
        label = f"{int(value / 1000)}k" if value else "0"
        parts.append(text(left - 8, yy + 4, label, 10, "#6b7280", "end"))
    parts.append(line(left, top + plot_h, width - right, top + plot_h, "#6b7280"))
    parts.append(text(left, top - 8, "kbps", 10, "#6b7280"))

    max_kbps = max(row["effective_throughput_kbps"] for row in rows)
    for index, row in enumerate(rows):
        cx = left + slot * index + slot / 2
        x0 = cx - bar_w / 2
        kbps = row["effective_throughput_kbps"]
        yy = y(kbps)
        intensity = 0.55 + 0.45 * (kbps / max_kbps)
        parts.append(
            f"<rect x='{x0:.1f}' y='{yy:.1f}' width='{bar_w:.1f}' height='{top + plot_h - yy:.1f}' rx='4' "
            f"fill='#2563eb' fill-opacity='{intensity:.2f}'/>"
        )
        parts.append(text(cx, yy - 8, fmt(kbps), 12 if not compact else 11, "#1e3a8a", "middle", "700"))

        mtu_label = f"MTU {row['negotiated_mtu']}"
        parts.append(text(cx, top + plot_h + 18, mtu_label, 11 if not compact else 10, "#374151", "middle", "600"))
        parts.append(
            text(cx, top + plot_h + 34, f"{row['payload_bytes']} B payload", 10, "#6b7280", "middle")
        )
        per_s = round(row["notifications"] / row["duration_s"])
        parts.append(
            text(cx, top + plot_h + 50, f"{per_s:,} notif/s".replace(",", " "), 10, "#6b7280", "middle")
        )

    first = rows[0]["effective_throughput_kbps"]
    last = rows[-1]["effective_throughput_kbps"]
    ratio = last / first
    caption = [
        f"{fmt(first)} → {fmt(last)} kbps ({ratio:.1f}×) purely from MTU negotiation — same link,",
        "same code, larger ATT payload per notification.",
    ] if not compact else [
        f"{fmt(first)} → {fmt(last)} kbps ({ratio:.1f}×) purely from MTU",
        "negotiation — same link, same code, larger ATT",
        "payload per notification.",
    ]
    y_source = height - 12
    parts.append(
        text(16, y_source, "Source: throughput-results.json · regenerate: generate-evidence-charts.py", 9, "#9ca3af")
    )
    for index, caption_line in enumerate(reversed(caption)):
        parts.append(text(16, y_source - 17 - 15 * index, caption_line, 11, "#374151"))
    write_svg(output, width, height, parts)


def main():
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    rows = artifact["scenarios"]["throughput_by_mtu"]
    throughput_chart(rows, ROOT / "ble-throughput-mtu-scaling.svg", 560, 430)
    throughput_chart(rows, ROOT / "ble-throughput-mtu-scaling-mobile.svg", 380, 410, compact=True)
    print("charts regenerated from", ARTIFACT.name)


if __name__ == "__main__":
    main()
