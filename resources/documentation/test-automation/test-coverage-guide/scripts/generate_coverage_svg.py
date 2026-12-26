#!/usr/bin/env python3
"""Generate deterministic SVG charts from the versioned coverage measurements."""

from __future__ import annotations

import argparse
import csv
import re
from html import escape
from pathlib import Path

FONT = "system-ui,Segoe UI,Arial,sans-serif"
ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"

COLORS = {
    "statement": "#2563eb",
    "branch": "#d97706",
    "mutation": "#059669",
}


def text(x, y, value, size=11, fill="#1f2937", anchor="start", weight="400"):
    return (
        f"<text x='{x}' y='{y}' font-size='{size}' text-anchor='{anchor}' "
        f"font-weight='{weight}' fill='{fill}' font-family='{FONT}'>{escape(str(value))}</text>"
    )


def line(x1, y1, x2, y2, stroke="#e5e7eb", width=1, dash=None):
    dash_attr = f" stroke-dasharray='{dash}'" if dash else ""
    return (
        f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' "
        f"stroke='{stroke}' stroke-width='{width}'{dash_attr}/>"
    )


def rect(x, y, width, height, fill, opacity=1.0, stroke=None):
    stroke_attr = f" stroke='{stroke}'" if stroke else ""
    return (
        f"<rect x='{x:.1f}' y='{y:.1f}' width='{width:.1f}' height='{height:.1f}' "
        f"rx='2' fill='{fill}' fill-opacity='{opacity}'{stroke_attr}/>"
    )


def write_svg(path: Path, width: int, height: int, parts: list[str]) -> None:
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' "
        f"viewBox='0 0 {width} {height}'>"
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>"
        + "".join(parts)
        + "</svg>"
    )
    path.write_text(svg + "\n", encoding="utf-8", newline="\n")


def load_csv(name: str) -> list[dict[str, str]]:
    with (ARTIFACTS / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def diff_pct(name: str) -> str:
    content = (ARTIFACTS / name).read_text(encoding="utf-8")
    match = re.search(r"^Coverage:\s*(\d+)%", content, re.MULTILINE)
    if not match:
        raise RuntimeError(f"coverage percentage not found in {name}")
    return match.group(1)


def load_rows() -> list[dict[str, object]]:
    coverage_rows = {row["suite"]: row for row in load_csv("coverage-metrics.csv")}
    mutation_rows = {row["suite"]: row for row in load_csv("mutation-results.csv")}
    rows = []
    for suite in ["happy_path", "no_assertions", "branch_complete", "risk_based"]:
        coverage = coverage_rows[suite]
        mutation = mutation_rows.get(suite)
        rows.append(
            {
                "suite": suite,
                "statement": float(coverage["statement_coverage_pct"]),
                "branch": float(coverage["branch_coverage_pct"]),
                "mutation": float(mutation["mutation_score_pct"]) if mutation else None,
            }
        )
    return rows


def chart(rows: list[dict[str, object]], output: Path, width: int, height: int, compact=False):
    line_diff = diff_pct("diff-cover-line.txt")
    branch_diff = diff_pct("diff-cover-branch.txt")

    left = 154 if not compact else 103
    right = 42 if not compact else 18
    top = 106 if not compact else 130
    bottom = 118 if not compact else 132
    plot_w = width - left - right
    plot_h = height - top - bottom
    group_h = plot_h / len(rows)
    bar_h = 11 if compact else 13
    bar_gap = 5 if compact else 6

    def x(value: float) -> float:
        return left + value / 100 * plot_w

    parts: list[str] = []
    if compact:
        parts.extend(
            [
                text(16, 25, "Coverage is not one signal", 15, weight="700"),
                text(16, 43, "Same payment module; four suite shapes", 10.5, "#4b5563"),
                text(16, 59, "Mutation is blank where coverage is too low", 10, "#6b7280"),
                text(16, 75, "to make the score meaningful.", 10, "#6b7280"),
            ]
        )
        legend_y = 94
        legend_items = [
            (16, "statement", COLORS["statement"]),
            (100, "branch", COLORS["branch"]),
            (176, "mutation", COLORS["mutation"]),
        ]
    else:
        parts.extend(
            [
                text(20, 28, "Coverage percentages answer different questions", 17, weight="700"),
                text(20, 49, "Same payment module measured with four test-suite shapes", 11, "#4b5563"),
                text(20, 69, "Mutation is blank for happy_path: too much code is unreached for the score to mean anything.", 11, "#4b5563"),
            ]
        )
        legend_y = 88
        legend_items = [
            (20, "statement coverage", COLORS["statement"]),
            (170, "branch coverage", COLORS["branch"]),
            (310, "mutation score", COLORS["mutation"]),
        ]

    for lx, label, color in legend_items:
        parts.append(rect(lx, legend_y - 9, 12, 8, color, 0.9))
        parts.append(text(lx + 17, legend_y, label, 9.5 if compact else 10, "#374151"))

    axis_y = top + plot_h
    for value in [0, 25, 50, 75, 100]:
        xx = x(value)
        parts.append(line(xx, top, xx, axis_y))
        parts.append(text(xx, axis_y + 18, str(value), 9.5, "#6b7280", "middle"))
    parts.append(line(left, axis_y, width - right, axis_y, "#6b7280"))
    parts.append(text(width - right, axis_y + 36, "percent", 9.5, "#6b7280", "end"))

    metrics = [
        ("statement", "statement"),
        ("branch", "branch"),
        ("mutation", "mutation"),
    ]
    for group_index, row in enumerate(rows):
        group_y = top + group_index * group_h
        center_y = group_y + group_h / 2
        suite_label = str(row["suite"]).replace("_", " ")
        if compact:
            parts.append(text(left - 8, center_y - 3, suite_label, 8.5, "#111827", "end", "700"))
        else:
            parts.append(text(left - 12, center_y + 3, suite_label, 10.5, "#111827", "end", "700"))
        for metric_index, (key, label) in enumerate(metrics):
            y = group_y + 12 + metric_index * (bar_h + bar_gap)
            value = row[key]
            if value is None:
                parts.append(rect(left, y, plot_w, bar_h, "#f3f4f6", 1.0, "#d1d5db"))
                parts.append(text(left + 6, y + bar_h - 2, "not meaningful", 8.5 if compact else 9, "#6b7280"))
                continue
            color = COLORS[key]
            parts.append(rect(left, y, plot_w, bar_h, "#f3f4f6"))
            parts.append(rect(left, y, max(1, value / 100 * plot_w), bar_h, color, 0.86))
            label_x = x(value) + 6 if value < 88 else x(value) - 6
            anchor = "start" if value < 88 else "end"
            label_fill = "#111827" if value < 88 else "#ffffff"
            parts.append(text(label_x, y + bar_h - 2, f"{value:.1f}%", 8.5 if compact else 9, label_fill, anchor, "700"))

    note_y = axis_y + (55 if compact else 54)
    if compact:
        note_lines = [
            "The untested FLASH15 change scores 50% on",
            f"line-based diff coverage but {branch_diff}% with",
            "branch awareness enabled. That is the number",
            "the PR gate should use.",
        ]
    else:
        note_lines = [
            f"The untested FLASH15 change scores {line_diff}% on line-based diff coverage but {branch_diff}% with branch awareness enabled.",
            "The first number hides the untested true branch; the second is the one worth blocking on.",
        ]
    for index, note in enumerate(note_lines):
        parts.append(text(16 if compact else 20, note_y + index * 15, note, 9.5 if compact else 10.5, "#374151"))

    source = "Source: artifacts/coverage-metrics.csv · artifacts/mutation-results.csv · artifacts/diff-cover-*.txt"
    if compact:
        source = "Source: versioned CSV and diff-cover artifacts"
    parts.append(text(16 if compact else 20, height - 12, source, 8.2, "#9ca3af"))
    write_svg(output, width, height, parts)


def mobile_chart(rows: list[dict[str, object]], output: Path) -> None:
    """Render the narrow mobile variant without relying on browser downscaling."""

    width = 230
    height = 645
    left = 12
    right = 12
    plot_w = width - left - right
    top = 112
    group_h = 92
    bar_h = 10
    bar_gap = 5
    line_diff = diff_pct("diff-cover-line.txt")
    branch_diff = diff_pct("diff-cover-branch.txt")

    def x(value: float) -> float:
        return left + value / 100 * plot_w

    parts: list[str] = [
        text(12, 22, "Coverage is not one signal", 13.2, weight="700"),
        text(12, 39, "Same payment module; four suite shapes", 9.8, "#4b5563"),
        text(12, 55, "Mutation is blank where coverage is too low", 9.2, "#6b7280"),
        text(12, 70, "to make the score meaningful.", 9.2, "#6b7280"),
    ]

    legend_y = 91
    for lx, label, color in [
        (12, "statement", COLORS["statement"]),
        (82, "branch", COLORS["branch"]),
        (145, "mutation", COLORS["mutation"]),
    ]:
        parts.append(rect(lx, legend_y - 8, 10, 7, color, 0.9))
        parts.append(text(lx + 14, legend_y, label, 8.8, "#374151"))

    axis_y = top + group_h * len(rows)
    for value in [0, 25, 50, 75, 100]:
        xx = x(value)
        parts.append(line(xx, top, xx, axis_y))
        parts.append(text(xx, axis_y + 16, str(value), 8.8, "#6b7280", "middle"))
    parts.append(line(left, axis_y, width - right, axis_y, "#6b7280"))
    parts.append(text(width - right, axis_y + 33, "percent", 8.8, "#6b7280", "end"))

    metrics = [
        ("statement", "statement"),
        ("branch", "branch"),
        ("mutation", "mutation"),
    ]
    for group_index, row in enumerate(rows):
        group_y = top + group_index * group_h
        suite_label = str(row["suite"]).replace("_", " ")
        parts.append(text(left, group_y + 11, suite_label, 10.2, "#111827", "start", "700"))
        for metric_index, (key, _label) in enumerate(metrics):
            y = group_y + 21 + metric_index * (bar_h + bar_gap)
            value = row[key]
            if value is None:
                parts.append(rect(left, y, plot_w, bar_h, "#f3f4f6", 1.0, "#d1d5db"))
                parts.append(text(left + 5, y + bar_h - 1.5, "not meaningful", 8.8, "#6b7280"))
                continue
            color = COLORS[key]
            parts.append(rect(left, y, plot_w, bar_h, "#f3f4f6"))
            parts.append(rect(left, y, max(1, value / 100 * plot_w), bar_h, color, 0.86))
            label_x = x(value) + 5 if value < 88 else x(value) - 5
            anchor = "start" if value < 88 else "end"
            label_fill = "#111827" if value < 88 else "#ffffff"
            parts.append(text(label_x, y + bar_h - 1.5, f"{value:.1f}%", 8.8, label_fill, anchor, "700"))

    note_y = axis_y + 49
    note_lines = [
        f"The untested FLASH15 change scores {line_diff}%",
        f"on line-based diff coverage but {branch_diff}% with",
        "branch awareness enabled. That is the number",
        "the PR gate should use.",
    ]
    for index, note in enumerate(note_lines):
        parts.append(text(12, note_y + index * 14, note, 9.2, "#374151"))

    parts.append(text(12, height - 12, "Source: versioned CSV and diff-cover artifacts", 8.2, "#9ca3af"))
    write_svg(output, width, height, parts)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ARTIFACTS)
    args = parser.parse_args()
    rows = load_rows()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    chart(rows, args.output_dir / "coverage-signals.svg", 760, 470)
    mobile_chart(rows, args.output_dir / "coverage-signals-mobile.svg")
    print(f"coverage charts regenerated in {args.output_dir}")


if __name__ == "__main__":
    main()
