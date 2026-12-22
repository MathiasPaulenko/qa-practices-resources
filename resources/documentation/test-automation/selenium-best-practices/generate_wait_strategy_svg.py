#!/usr/bin/env python3
"""Generate deterministic SVG charts from the versioned wait benchmark CSV."""
import argparse
import csv
import statistics
from html import escape
from pathlib import Path

FONT = "system-ui,Segoe UI,Arial,sans-serif"
ROOT = Path(__file__).resolve().parent
ARTIFACT = ROOT / "artifacts" / "wait-strategy-runs.csv"
X_MAX = 3200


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


def load_rows():
    with ARTIFACT.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def values(rows, strategy):
    return [int(row["elapsed_ms"]) for row in rows if row["strategy"] == strategy]


def chart(rows, output, width, height, compact=False):
    fixed = values(rows, "fixed_sleep_3000")
    explicit = values(rows, "explicit_wait_default")
    fixed_median = round(statistics.median(fixed))
    explicit_median = round(statistics.median(explicit))
    nominal = int(rows[0]["nominal_delay_ms"])
    ratio = fixed_median / explicit_median

    left = 158 if not compact else 92
    right = 34 if not compact else 18
    top = 104 if not compact else 112
    bottom = 100 if not compact else 126
    plot_w = width - left - right
    plot_h = height - top - bottom

    def x(ms):
        return left + ms / X_MAX * plot_w

    lane_explicit = top + plot_h * 0.28
    lane_fixed = top + plot_h * 0.72
    lanes = [
        ("explicit_wait_default", explicit, explicit_median, lane_explicit, "#047857", "explicit wait"),
        ("fixed_sleep_3000", fixed, fixed_median, lane_fixed, "#dc2626", "sleep 3000ms"),
    ]

    parts = []
    if compact:
        parts.extend([
            text(16, 25, "Fixed sleep vs explicit wait", 15, weight="700"),
            text(16, 43, "20 runs per strategy · seed 42 · latency 300", 10.5, "#4b5563"),
            text(16, 59, f"nominal render delay {nominal}ms · medians from the CSV", 10.5, "#4b5563"),
        ])
    else:
        parts.extend([
            text(20, 28, "Measured cost of fixed sleep vs explicit wait", 17, weight="700"),
            text(
                20,
                49,
                f"20 runs per strategy · dynamic-loading/basic-loads · seed 42 · latency 300 · nominal render delay {nominal}ms",
                11,
                "#4b5563",
            ),
            text(20, 69, "The timer starts at the click and stops when #dyn-content1 is visible.", 11, "#4b5563"),
        ])

    grid_values = [0, 1000, 2000, 3000] if compact else [0, 500, 1000, 1500, 2000, 2500, 3000]
    axis_y = top + plot_h
    for value in grid_values:
        xx = x(value)
        parts.append(line(xx, top, xx, axis_y))
        parts.append(text(xx, axis_y + 18, str(value), 10, "#6b7280", "middle"))
    parts.append(line(left, axis_y, width - right, axis_y, "#6b7280"))
    parts.append(text(width - right, axis_y + 36, "milliseconds since click", 10, "#6b7280", "end"))

    nominal_x = x(nominal)
    parts.append(line(nominal_x, top - 8, nominal_x, axis_y, "#2563eb", 1.5, "5 4"))
    parts.append(text(nominal_x + 5, top - 12, f"content ready at {nominal}ms", 10, "#2563eb"))

    for strategy, measurements, median, lane_y, color, label in lanes:
        parts.append(text(left - 12, lane_y - 8, label, 11 if not compact else 9.5, "#111827", "end", "700"))
        parts.append(text(left - 12, lane_y + 9, strategy, 8.5 if not compact else 7.5, "#6b7280", "end"))
        parts.append(line(left, lane_y, width - right, lane_y, "#f3f4f6", 7))
        for index, measurement in enumerate(measurements):
            jitter = ((index % 5) - 2) * (5 if not compact else 4)
            parts.append(
                f"<circle cx='{x(measurement):.1f}' cy='{lane_y + jitter:.1f}' r='4' fill='{color}' fill-opacity='0.58'/>"
            )
        median_x = x(median)
        parts.append(line(median_x, lane_y - 21, median_x, lane_y + 21, color, 2.5))
        if strategy == "fixed_sleep_3000":
            parts.append(text(median_x - 7, lane_y - 27, f"median {median}ms", 10.5, color, "end", "700"))
        else:
            parts.append(text(median_x + 7, lane_y - 27, f"median {median}ms", 10.5, color, "start", "700"))

    caption_y = axis_y + (58 if compact else 52)
    caption = [
        f"Median explicit wait: {explicit_median}ms; median fixed sleep: {fixed_median}ms — {ratio:.2f}× longer.",
        "The fixed sleep does not fail here; it simply pays dead time after the page is already ready.",
    ]
    if compact:
        caption = [
            f"Median explicit {explicit_median}ms; fixed sleep {fixed_median}ms.",
            f"The fixed sleep takes {ratio:.2f}× longer.",
            "It does not fail here; it pays dead time",
            "after the page is already ready.",
        ]
    for index, caption_line in enumerate(caption):
        parts.append(text(20 if not compact else 16, caption_y + index * 15, caption_line, 10.5 if not compact else 9.5, "#374151"))

    parts.append(
        text(
            20 if not compact else 16,
            height - 12,
            "Source: artifacts/wait-strategy-runs.csv · Selenium 4.53.0 · Chrome 159 headless",
            8.5,
            "#9ca3af",
        )
    )
    write_svg(output, width, height, parts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT / "artifacts")
    args = parser.parse_args()
    rows = load_rows()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    chart(rows, args.output_dir / "selenium-wait-strategy-distribution.svg", 760, 420)
    chart(rows, args.output_dir / "selenium-wait-strategy-distribution-mobile.svg", 380, 520, compact=True)
    print(f"charts regenerated in {args.output_dir}")


if __name__ == "__main__":
    main()
