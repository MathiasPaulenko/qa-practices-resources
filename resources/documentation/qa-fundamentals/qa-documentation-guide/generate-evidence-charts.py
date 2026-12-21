#!/usr/bin/env python3
"""Generate deterministic SVG evidence charts from the versioned audit artifact.

Reads only `inventory.csv` — the chart is the audit output rendered, not an
illustration. Regeneration is byte-identical between runs because every value
comes from the artifact and no wall-clock data is involved.

Usage: python generate-evidence-charts.py
"""
import csv
from html import escape
from pathlib import Path

FONT = "system-ui,Segoe UI,Arial,sans-serif"
ROOT = Path(__file__).resolve().parent
ARTIFACT = ROOT / "inventory.csv"
STALE_DAYS = 90


def text(x, y, value, size=11, fill="#1f2937", anchor="start", weight="400"):
    return (
        f"<text x='{x}' y='{y}' font-size='{size}' text-anchor='{anchor}' "
        f"font-weight='{weight}' fill='{fill}' font-family='{FONT}'>{escape(str(value))}</text>"
    )


def line(x1, y1, x2, y2, stroke="#e5e7eb", width=1, dash=None):
    dash_attr = f" stroke-dasharray='{dash}'" if dash else ""
    return f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{stroke}' stroke-width='{width}'{dash_attr}/>"


def write_svg(path, width, height, parts):
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>"
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>"
        + "".join(parts)
        + "</svg>"
    )
    path.write_text(svg + "\n", encoding="utf-8", newline="\n")


def short_name(document: str, compact: bool) -> str:
    name = document.removesuffix(".md")
    limit = 16 if compact else 22
    return name if len(name) <= limit else name[: limit - 1] + "…"


def review_age_chart(rows, output, width, height, compact=False):
    """Horizontal bars: days since last review for each living document.

    The mechanism the chart teaches: a portfolio is not judged by its average
    but by its tail — the median can look healthy while critical guides rot at
    the far end of the distribution.
    """
    living = sorted(
        (row for row in rows if row["lifetime"] == "living"),
        key=lambda row: int(row["age_days"]),
    )
    ages = [int(row["age_days"]) for row in living]
    median = ages[len(ages) // 2]
    x_max = 240

    label_w = 150 if not compact else 104
    right = 46 if not compact else 34
    top = 92 if not compact else 88
    row_h = 27 if not compact else 25
    bottom = 92
    plot_w = width - label_w - right
    plot_h = row_h * len(living)

    def x(days):
        return label_w + days / x_max * plot_w

    parts = [
        text(16, 24, "Days since last review — living documents", 15, weight="700"),
        text(16, 42, "Fixture audit as of 2026-12-21: the median looks fine,", 11),
        text(16, 58, "the long tail is where the portfolio actually hurts.", 11),
    ]

    for step in range(5):
        value = x_max * step / 4
        xx = x(value)
        parts.append(line(xx, top, xx, top + plot_h, "#f3f4f6"))
        parts.append(text(xx, top + plot_h + 16, f"{int(value)}", 10, "#6b7280", "middle"))
    parts.append(text(label_w + plot_w / 2, top + plot_h + 34, "days since last review", 10, "#6b7280", "middle"))

    for index, row in enumerate(living):
        age = int(row["age_days"])
        stale = age > STALE_DAYS
        yy = top + row_h * index
        bar_h = row_h - 8
        color = "#dc2626" if stale else "#2563eb"
        parts.append(text(label_w - 8, yy + bar_h / 2 + 4, short_name(row["document"], compact), 10, "#374151", "end"))
        parts.append(
            f"<rect x='{label_w}' y='{yy + 4}' width='{max(2.0, x(age) - label_w):.1f}' height='{bar_h}' rx='3' "
            f"fill='{color}' fill-opacity='0.82'/>"
        )
        parts.append(text(x(age) + 6, yy + bar_h / 2 + 4, f"{age}d", 10, "#1f2937", "start", "600"))

    threshold_x = x(STALE_DAYS)
    parts.append(line(threshold_x, top - 6, threshold_x, top + plot_h, "#dc2626", 1.5, "5,3"))
    parts.append(text(threshold_x + 4, top - 10, f"stale beyond {STALE_DAYS}d", 10, "#dc2626"))

    median_x = x(median)
    parts.append(line(median_x, top - 6, median_x, top + plot_h, "#111827", 1.5, "2,3"))
    parts.append(text(median_x - 4, top - 10, f"median {median}d", 10, "#111827", "end"))

    stale_count = sum(1 for age in ages if age > STALE_DAYS)
    caption = [
        f"Median {median}d, tail {max(ages)}d: {stale_count} of {len(ages)} living documents are stale —",
        "the scanner flags the red rows; the ledger decides what happens to them.",
    ] if not compact else [
        f"Median {median}d, tail {max(ages)}d: {stale_count} of {len(ages)}",
        "living documents are stale — the scanner flags",
        "the red rows; the ledger decides.",
    ]
    y_source = height - 12
    parts.append(
        text(16, y_source, "Source: inventory.csv · regenerate: generate-evidence-charts.py", 9, "#9ca3af")
    )
    for index, caption_line in enumerate(reversed(caption)):
        parts.append(text(16, y_source - 17 - 15 * index, caption_line, 11, "#374151"))
    write_svg(output, width, height, parts)


def main():
    with ARTIFACT.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    review_age_chart(rows, ROOT / "documentation-review-age-distribution.svg", 560, 430)
    review_age_chart(rows, ROOT / "documentation-review-age-distribution-mobile.svg", 380, 420, compact=True)
    print("charts regenerated from", ARTIFACT.name)


if __name__ == "__main__":
    main()
