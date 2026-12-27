#!/usr/bin/env python3
"""Generate deterministic SVG heatmaps from vendor-evidence-scan.csv."""

from __future__ import annotations

import csv
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "vendor-evidence-scan.csv"
STATUS_COLUMNS = [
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
TEXT = {"yes": "yes", "partial": "part", "no": "no"}


def read_rows() -> list[dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def svg_text(x: int, y: int, content: str, size: int = 12, weight: int = 400, fill: str = "#202939", anchor: str = "start") -> str:
    return f'<text x="{x}" y="{y}" font-family="Inter, Arial, sans-serif" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(content)}</text>'


def status_ink(status: str) -> str:
    return "#ffffff" if status == "yes" else "#202939"


def render_desktop(rows: list[dict[str, str]]) -> str:
    width = 800
    left = 178
    col_w = 64
    row_h = 38
    top = 118
    height = top + row_h * len(rows) + 96
    abbrev = ["P", "T", "R", "D", "Tl", "C", "S", "V", "E"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Public evidence scan of performance testing providers</title>',
        '<desc id="desc">Heatmap showing whether each provider publishes price, timeline, sample report, deliverables, tools, root-cause analysis, scripts or raw data, retest or CI support, and public proof.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        svg_text(28, 34, "Performance testing providers: public evidence scan", 22, 700),
        svg_text(28, 56, "Snapshot verified on 2026-12-27. Cells describe only what was visible on the cited public service page.", 13, 400, "#526071"),
        svg_text(28, 78, "P price · T timeline · R sample report · D deliverables · Tl tools", 12, 400, "#526071"),
        svg_text(28, 95, "C root cause · S scripts/data · V retest/CI · E proof", 12, 400, "#526071"),
    ]
    for col_index, label in enumerate(abbrev):
        x = left + col_index * col_w + col_w // 2
        parts.append(svg_text(x, 110, label, 13, 700, "#364152", "middle"))
    for row_index, row in enumerate(rows):
        y = top + row_index * row_h
        center = y + 25
        if row_index % 2 == 0:
            parts.append(f'<rect x="20" y="{y}" width="760" height="{row_h}" rx="6" fill="#f8fafc"/>')
        parts.append(svg_text(30, center, row["vendor"], 15, 650))
        for col_index, (column, _) in enumerate(STATUS_COLUMNS):
            status = row[column]
            x = left + col_index * col_w + 10
            parts.append(f'<rect x="{x}" y="{y + 7}" width="44" height="24" rx="12" fill="{COLORS[status]}"/>')
            parts.append(svg_text(x + 22, center, TEXT[status], 12, 700, status_ink(status), "middle"))
    legend_y = top + row_h * len(rows) + 34
    parts.append(svg_text(28, legend_y, "Legend:", 12, 700))
    for idx, (status, label) in enumerate([("yes", "public evidence"), ("partial", "partial or indirect"), ("no", "not found publicly")]):
        x = 92 + idx * 190
        parts.append(f'<rect x="{x}" y="{legend_y - 13}" width="18" height="18" rx="4" fill="{COLORS[status]}"/>')
        parts.append(svg_text(x + 25, legend_y + 1, label, 12, 400, "#526071"))
    parts.append(svg_text(28, legend_y + 34, "Not public does not mean the provider lacks the capability; it means a buyer cannot verify it before the sales call.", 12, 400, "#526071"))
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def render_mobile(rows: list[dict[str, str]]) -> str:
    width = 300
    col_w = 30
    row_h = 50
    top = 128
    height = top + row_h * len(rows) + 98
    abbrev = ["P", "T", "R", "D", "Tl", "C", "S", "V", "E"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Mobile public evidence scan of performance testing providers</title>',
        '<desc id="desc">Compact heatmap of public evidence categories for performance testing providers.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        svg_text(14, 28, "Provider evidence scan", 20, 700),
        svg_text(14, 48, "Verified 2026-12-27", 12, 400, "#526071"),
        svg_text(14, 70, "P price · T timeline · R report", 11, 400, "#526071"),
        svg_text(14, 85, "D deliverables · Tl tools · C cause", 11, 400, "#526071"),
        svg_text(14, 100, "S scripts/data · V retest/CI · E proof", 11, 400, "#526071"),
    ]
    for col_index, label in enumerate(abbrev):
        x = 16 + col_index * col_w + col_w // 2
        parts.append(svg_text(x, 118, label, 12, 700, "#364152", "middle"))
    for row_index, row in enumerate(rows):
        y = top + row_index * row_h
        if row_index % 2 == 0:
            parts.append(f'<rect x="6" y="{y}" width="288" height="{row_h}" rx="6" fill="#f8fafc"/>')
        parts.append(svg_text(14, y + 18, row["vendor"], 15, 650))
        for col_index, (column, _) in enumerate(STATUS_COLUMNS):
            status = row[column]
            x = 16 + col_index * col_w + 4
            parts.append(f'<rect x="{x}" y="{y + 25}" width="22" height="20" rx="10" fill="{COLORS[status]}"/>')
            marker = "Y" if status == "yes" else ("½" if status == "partial" else "—")
            parts.append(svg_text(x + 11, y + 39, marker, 13, 700, status_ink(status), "middle"))
    legend_y = top + row_h * len(rows) + 34
    for idx, (status, label) in enumerate([("yes", "Y public"), ("partial", "½ partial"), ("no", "— not public")]):
        x = 14 + idx * 96
        parts.append(f'<rect x="{x}" y="{legend_y - 13}" width="14" height="14" rx="4" fill="{COLORS[status]}"/>')
        parts.append(svg_text(x + 19, legend_y, label, 11, 400, "#526071"))
    parts.append(svg_text(14, legend_y + 32, "Absence means not verifiable before the sales call.", 11, 400, "#526071"))
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main() -> None:
    rows = read_rows()
    (ROOT / "vendor-evidence-heatmap.svg").write_text(render_desktop(rows), encoding="utf-8")
    (ROOT / "vendor-evidence-heatmap-mobile.svg").write_text(render_mobile(rows), encoding="utf-8")
    print("generated vendor-evidence-heatmap.svg and vendor-evidence-heatmap-mobile.svg")


if __name__ == "__main__":
    main()
