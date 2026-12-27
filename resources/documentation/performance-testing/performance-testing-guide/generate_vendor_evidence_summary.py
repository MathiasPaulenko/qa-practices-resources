#!/usr/bin/env python3
"""Generate deterministic aggregate SVGs from vendor-evidence-scan.csv."""

from __future__ import annotations

import csv
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "vendor-evidence-scan.csv"
CATEGORIES = [
    ("price_public", "Price"),
    ("timeline_public", "Timeline"),
    ("sample_report_public", "Sample report"),
    ("deliverables_public", "Deliverables"),
    ("tools_public", "Tools"),
    ("root_cause_observability", "Root cause"),
    ("scripts_or_raw_data", "Scripts/data"),
    ("retest_or_ci", "Retest/CI"),
    ("case_or_accreditation", "Proof"),
]
COLORS = {"yes": "#0f6b3f", "partial": "#d99a22", "no": "#d0d5dd"}
INK = {"yes": "#ffffff", "partial": "#202939", "no": "#202939"}


def read_rows() -> list[dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def svg_text(x: int, y: int, content: str, size: int = 12, weight: int = 400, fill: str = "#202939", anchor: str = "start") -> str:
    return f'<text x="{x}" y="{y}" font-family="Inter, Arial, sans-serif" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(content)}</text>'


def counts(rows: list[dict[str, str]], column: str) -> dict[str, int]:
    return {status: sum(1 for row in rows if row[column] == status) for status in ("yes", "partial", "no")}


def bar_parts(x: int, y: int, width: int, height: int, total: int, values: dict[str, int], minimum_label_width: int) -> list[str]:
    parts: list[str] = []
    cursor = x
    for status in ("yes", "partial", "no"):
        segment = round(width * values[status] / total)
        if values[status] and segment < 8:
            segment = 8
        if values[status] == 0:
            continue
        parts.append(f'<rect x="{cursor}" y="{y}" width="{segment}" height="{height}" fill="{COLORS[status]}"/>')
        if segment >= minimum_label_width:
            parts.append(svg_text(cursor + segment // 2, y + height // 2 + 4, str(values[status]), 12, 700, INK[status], "middle"))
        cursor += segment
    parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="7" fill="none" stroke="#c8d0dc"/>')
    return parts


def render_desktop(rows: list[dict[str, str]]) -> str:
    width = 800
    height = 548
    left = 178
    bar_x = 190
    bar_w = 500
    row_h = 38
    top = 128
    total = len(rows)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">What performance testing providers publish before the sales call</title>',
        '<desc id="desc">Aggregate counts of public, partial and missing evidence across thirteen providers and nine evidence categories.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        svg_text(28, 34, "What vendors publish before the sales call", 22, 700),
        svg_text(28, 56, "Aggregate of the 13-provider public evidence scan verified on 2026-12-27.", 13, 400, "#526071"),
        svg_text(28, 78, "Commercial terms are the least visible: price and sample reports are usually absent.", 13, 400, "#526071"),
    ]
    for index, (column, label) in enumerate(CATEGORIES):
        y = top + index * row_h
        values = counts(rows, column)
        if index % 2 == 0:
            parts.append(f'<rect x="20" y="{y - 4}" width="760" height="{row_h}" rx="6" fill="#f8fafc"/>')
        parts.append(svg_text(30, y + 19, label, 14, 650))
        parts.extend(bar_parts(bar_x, y + 3, bar_w, 22, total, values, 22))
        parts.append(svg_text(708, y + 19, f"{values['yes']} public", 12, 650, "#364152"))
    legend_y = top + row_h * len(CATEGORIES) + 34
    parts.append(svg_text(28, legend_y, "Legend:", 12, 700))
    for idx, (status, label) in enumerate([("yes", "public"), ("partial", "partial"), ("no", "not found")]):
        x = 92 + idx * 135
        parts.append(f'<rect x="{x}" y="{legend_y - 13}" width="18" height="18" rx="4" fill="{COLORS[status]}"/>')
        parts.append(svg_text(x + 25, legend_y + 1, label, 12, 400, "#526071"))
    parts.append(svg_text(28, legend_y + 34, "Numbers inside bars count providers. A missing cell is a question for the first call, not proof of incapacity.", 12, 400, "#526071"))
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def render_mobile(rows: list[dict[str, str]]) -> str:
    width = 300
    row_h = 48
    top = 112
    height = top + row_h * len(CATEGORIES) + 100
    bar_x = 16
    bar_w = 268
    total = len(rows)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Mobile aggregate of public vendor evidence</title>',
        '<desc id="desc">Compact aggregate counts of public, partial and missing evidence across thirteen providers.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        svg_text(14, 28, "Public evidence gaps", 20, 700),
        svg_text(14, 48, "13 providers · verified 2026-12-27", 12, 400, "#526071"),
        svg_text(14, 68, "Price and sample reports are usually", 11, 400, "#526071"),
        svg_text(14, 83, "missing before the first sales call.", 11, 400, "#526071"),
    ]
    for index, (column, label) in enumerate(CATEGORIES):
        y = top + index * row_h
        values = counts(rows, column)
        if index % 2 == 0:
            parts.append(f'<rect x="6" y="{y - 4}" width="288" height="{row_h}" rx="6" fill="#f8fafc"/>')
        parts.append(svg_text(14, y + 13, label, 13, 650))
        parts.append(svg_text(286, y + 13, f"{values['yes']}Y · {values['partial']}P · {values['no']}N", 11, 650, "#526071", "end"))
        parts.extend(bar_parts(bar_x, y + 21, bar_w, 16, total, values, 18))
    legend_y = top + row_h * len(CATEGORIES) + 34
    for idx, (status, label) in enumerate([("yes", "Y public"), ("partial", "P partial"), ("no", "N not found")]):
        x = 14 + idx * 94
        parts.append(f'<rect x="{x}" y="{legend_y - 13}" width="14" height="14" rx="4" fill="{COLORS[status]}"/>')
        parts.append(svg_text(x + 19, legend_y, label, 11, 400, "#526071"))
    parts.append(svg_text(14, legend_y + 32, "Missing means not verifiable before sales.", 11, 400, "#526071"))
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main() -> None:
    rows = read_rows()
    (ROOT / "vendor-evidence-summary.svg").write_text(render_desktop(rows), encoding="utf-8")
    (ROOT / "vendor-evidence-summary-mobile.svg").write_text(render_mobile(rows), encoding="utf-8")
    print("generated vendor-evidence-summary.svg and vendor-evidence-summary-mobile.svg")


if __name__ == "__main__":
    main()
