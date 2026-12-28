#!/usr/bin/env python3
"""Regenerate the race-condition evidence outputs, CSVs and SVG charts.

No third-party packages are required. The script compiles the Java files into a
temporary directory, runs the unsafe/partial-fix/safe modes, records ten unsafe
repetitions, and renders the variability and mode-comparison charts from the
versioned evidence.
"""
import argparse
import csv
import re
import subprocess
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA_DIR = ROOT / "java"
EVIDENCE_DIR = ROOT / "evidence"


def resolve_output_dir(write_canonical: bool) -> Path:
    """Canonical evidence lives in evidence/; reproduction runs write to runs/<timestamp>/evidence."""
    if write_canonical:
        return EVIDENCE_DIR
    import sys as _sys
    from datetime import datetime, timezone

    return ROOT / "runs" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") / "evidence"


def compare_with_canonical(out_dir: Path, names) -> None:
    """Print the reproduction-vs-canonical comparison for the artifacts just written."""
    if out_dir == EVIDENCE_DIR:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")
        return
    print()
    print(f"reproduction written under {out_dir.relative_to(ROOT)} — canonical evidence untouched")
    print("comparison vs canonical evidence:")
    for name in sorted(names):
        run_file = out_dir / name
        canonical_file = EVIDENCE_DIR / name
        if not canonical_file.exists():
            print(f"  {name}: no canonical counterpart")
            continue
        if run_file.read_bytes() == canonical_file.read_bytes():
            print(f"  {name}: byte-identical to canonical")
            continue
        run_norm = run_file.read_bytes().decode("utf-8").replace(chr(13) + chr(10), chr(10))
        can_norm = canonical_file.read_bytes().decode("utf-8").replace(chr(13) + chr(10), chr(10))
        if run_norm == can_norm:
            print(f"  {name}: identical to canonical up to line endings")
        elif name.endswith(".csv") or name.endswith(".txt"):
            print(f"  {name}: measurement data differs from canonical (expected — race timing is inherently variable)")
        else:
            print(f"  {name}: differs from canonical (inspect run output)")
FONT = "system-ui,Segoe UI,Arial,sans-serif"


def run(command, cwd=ROOT):
    completed = subprocess.run(command, cwd=cwd, check=True, text=True, capture_output=True)
    return completed.stdout


def text(x, y, value, size=11, fill="#1f2937", anchor="start", weight="400"):
    return (
        f"<text x='{x}' y='{y}' font-size='{size}' text-anchor='{anchor}' "
        f"font-weight='{weight}' fill='{fill}' font-family='{FONT}'>{escape(str(value))}</text>"
    )


def line(x1, y1, x2, y2, stroke="#e5e7eb", width=1):
    return f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{stroke}' stroke-width='{width}'/>"


def write_svg(path, width, height, parts):
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>"
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>"
        + "".join(parts)
        + "</svg>\n"
    )
    path.write_text(svg, encoding="utf-8", newline="\n")


def chart(rows, output, width=640, height=360, mobile=False):
    left = 58 if not mobile else 48
    right = 18
    top = 88 if not mobile else 102
    bottom = 72 if not mobile else 86
    plot_w = width - left - right
    plot_h = height - top - bottom
    values = [int(row["lost_updates"]) for row in rows]
    oversells = [int(row["oversells"]) for row in rows]
    maximum = max(values)
    y_max = int((maximum * 1.15 + 9999) // 10000 * 10000)
    bar_gap = 9 if not mobile else 5
    bar_w = max(8, (plot_w - bar_gap * (len(rows) - 1)) / len(rows))

    def y(value):
        return top + plot_h - value / y_max * plot_h

    parts = [
        text(16, 25, "Lost updates vary; the invariant keeps failing", 16, weight="700"),
        text(
            16,
            45,
            "10 unsafe runs · 8 threads × 50k increments" if mobile else "10 unsafe runs · 8 threads × 50,000 increments · expected 400,000",
            14 if mobile else 11,
            "#4b5563",
        ),
        text(
            16,
            63 if mobile else 45 + 22,
            (
                f"min {min(values):,} · max {max(values):,} · oversells {sum(1 for x in oversells if x > 0)}/10"
                if mobile
                else f"lost updates min {min(values):,}, max {max(values):,}; oversells observed in {sum(1 for x in oversells if x > 0)}/10 runs"
            ),
            13 if mobile else 10,
            "#6b7280",
        ),
    ]

    for step in range(5):
        value = y_max * step / 4
        yy = y(value)
        parts.append(line(left, yy, width - right, yy))
        label = f"{int(value / 1000)}k"
        parts.append(text(left - 8, yy + 4, label, 14 if mobile else 9, "#6b7280", "end"))

    for index, value in enumerate(values):
        x = left + index * (bar_w + bar_gap)
        yy = y(value)
        color = "#2563eb" if oversells[index] == 0 else "#dc2626"
        parts.append(
            f"<rect x='{x:.1f}' y='{yy:.1f}' width='{bar_w:.1f}' height='{top + plot_h - yy:.1f}' rx='2' fill='{color}' fill-opacity='0.84'/>"
        )
        if not mobile:
            parts.append(text(x + bar_w / 2, yy - 5, f"{value / 1000:.0f}k", 8, "#374151", "middle"))
        parts.append(text(x + bar_w / 2, top + plot_h + 17, str(index + 1), 13 if mobile else 9, "#6b7280", "middle"))

    parts.append(line(left, top + plot_h, width - right, top + plot_h, "#6b7280"))
    parts.append(text(left + plot_w / 2, top + plot_h + 39, "unsafe run", 13 if mobile else 10, "#6b7280", "middle"))
    parts.append(text(left, top - 10, "lost updates", 13 if mobile else 10, "#6b7280"))

    legend_y = height - 18
    parts.extend([
        f"<rect x='16' y='{legend_y - 10}' width='10' height='10' rx='2' fill='#2563eb' fill-opacity='0.84'/>",
        text(31, legend_y - 1, "no oversell" if mobile else "no oversell in that run", 13 if mobile else 10),
        f"<rect x='{125 if mobile else 160}' y='{legend_y - 10}' width='10' height='10' rx='2' fill='#dc2626' fill-opacity='0.84'/>",
        text((140 if mobile else 175), legend_y - 1, "oversell" if mobile else "oversell also observed", 13 if mobile else 10),
    ])
    write_svg(output, width, height, parts)


def parse_mode_output(mode, output_text):
    counter = re.search(r"Counter: expected (\d+), got (\d+) -> (\d+) lost updates", output_text)
    oversell = re.search(r"Oversell: (\d+) rounds out of (\d+) sold the same unit twice", output_text)
    if not counter or not oversell:
        raise ValueError(f"could not parse {mode} output")
    return {
        "mode": mode,
        "expected": int(counter.group(1)),
        "counter_actual": int(counter.group(2)),
        "lost_updates": int(counter.group(3)),
        "oversells": int(oversell.group(1)),
        "oversell_rounds": int(oversell.group(2)),
    }


def write_mode_csv(records, output):
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["mode", "expected", "counter_actual", "lost_updates", "oversells", "oversell_rounds"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(records)


def mode_bar(parts, record, y, x, width, maximum, label_x, value_x, mobile=False):
    value = record["value"]
    color = "#dc2626" if value else "#059669"
    fill_width = 0 if maximum == 0 else value / maximum * width
    bar_y = y + 15 if mobile else y
    value_y = y + 28 if mobile else y + 13
    parts.extend([
        text(label_x, y + 10 if mobile else y + 12, record["label"], 12 if mobile else 10, "#374151", weight="700"),
        f"<rect x='{x}' y='{bar_y}' width='{width}' height='17' rx='8' fill='#e5e7eb'/>",
    ])
    if fill_width:
        parts.append(f"<rect x='{x}' y='{bar_y}' width='{fill_width:.1f}' height='17' rx='8' fill='{color}' fill-opacity='0.86'/>")
    else:
        parts.append(f"<circle cx='{x + 8}' cy='{bar_y + 8}' r='5' fill='{color}'/>")
    formatted = f"{value:,}"
    suffix = "invariant held" if value == 0 and not mobile else "held" if value == 0 else ""
    parts.append(text(value_x, value_y, f"{formatted} {suffix}".strip(), 12 if mobile else 9, color, weight="700"))


def mode_chart(records, output, width=640, height=410, mobile=False):
    modes = {"unsafe": "unsafe", "inventory-safe": "inventory-safe · partial fix", "safe": "safe"}
    ordered = []
    for record in records:
        ordered.append({**record, "label": modes[record["mode"]]})

    max_lost = max(1, max(row["lost_updates"] for row in ordered))
    max_oversell = max(1, max(row["oversells"] for row in ordered))
    parts = [
        text(16, 25, "Same workload, three outcomes" if mobile else "Same workload, three different oracle outcomes", 16, weight="700"),
        text(
            16,
            45,
            "8 × 50k increments · 20k buyer rounds" if mobile else "8 threads × 50,000 increments · 20,000 two-buyer inventory rounds",
            12 if mobile else 11,
            "#4b5563",
        ),
        text(
            16,
            64 if mobile else 66,
            "Versioned stdout · independent panel scales" if mobile else "Generated from the versioned stdout files; the two panels use independent scales.",
            11 if mobile else 10,
            "#6b7280",
        ),
    ]

    section_y = 91 if mobile else 88
    parts.append(text(16, section_y, "Lost counter updates", 14 if mobile else 12, "#111827", weight="700"))
    row_gap = 45 if mobile else 34
    first_row = section_y + (17 if mobile else 15)
    for index, record in enumerate(ordered):
        y = first_row + index * row_gap
        mode_bar(
            parts,
            {**record, "value": record["lost_updates"]},
            y,
            16 if mobile else 178,
            238 if mobile else 292,
            max_lost,
            16 if mobile else 16,
            263 if mobile else 478,
            mobile,
        )

    second_section = first_row + len(ordered) * row_gap + (19 if mobile else 13)
    parts.append(text(16, second_section, "Oversell rounds", 14 if mobile else 12, "#111827", weight="700"))
    second_first_row = second_section + (17 if mobile else 15)
    for index, record in enumerate(ordered):
        y = second_first_row + index * row_gap
        mode_bar(
            parts,
            {**record, "value": record["oversells"]},
            y,
            16 if mobile else 178,
            238 if mobile else 292,
            max_oversell,
            16 if mobile else 16,
            263 if mobile else 478,
            mobile,
        )

    footer_y = height - 18
    if mobile:
        parts.extend([
            line(16, footer_y - 46, width - 16, footer_y - 46),
            text(16, footer_y - 25, "red = violated · green = held", 10, "#6b7280"),
            text(16, footer_y, "Sources: unsafe, inventory-safe and safe stdout", 10, "#6b7280"),
        ])
    else:
        parts.extend([
            line(16, footer_y - 13, width - 16, footer_y - 13),
            text(16, footer_y, "unsafe-output.txt · inventory-safe-output.txt · safe-output.txt", 9, "#6b7280"),
            text(width - 16, footer_y, "red = invariant violated · green = held", 9, "#6b7280", "end"),
        ])
    write_svg(output, width, height, parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--render-only",
        action="store_true",
        help="render the SVG charts and mode CSV from versioned evidence without rerunning Java",
    )
    parser.add_argument(
        "--write-canonical",
        action="store_true",
        help="overwrite the versioned canonical evidence (maintenance operation)",
    )
    args = parser.parse_args()

    out_dir = resolve_output_dir(args.write_canonical)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.render_only:
        csv_output = (EVIDENCE_DIR / "variability-runs.csv").read_text(encoding="utf-8")
    else:
        java_files = sorted(str(path) for path in JAVA_DIR.glob("*.java"))
        with tempfile.TemporaryDirectory(prefix="qap-race-evidence-") as tmp:
            run(["javac", "-d", tmp, *java_files], cwd=JAVA_DIR)
            unsafe = run(["java", "-cp", tmp, "RaceDemo", "unsafe"])
            safe = run(["java", "-cp", tmp, "RaceDemo", "safe"])
            inventory_safe = run(["java", "-cp", tmp, "RaceDemo", "inventory-safe"])
            csv_output = run(["java", "-cp", tmp, "RaceDemo", "csv", "10"])

        (out_dir / "unsafe-output.txt").write_text(unsafe, encoding="utf-8", newline="\n")
        (out_dir / "safe-output.txt").write_text(safe, encoding="utf-8", newline="\n")
        (out_dir / "inventory-safe-output.txt").write_text(inventory_safe, encoding="utf-8", newline="\n")
        (out_dir / "variability-runs.csv").write_text(csv_output, encoding="utf-8", newline="\n")

    rows = list(csv.DictReader(csv_output.splitlines()))
    chart(rows, out_dir / "lost-update-variability.svg", 640, 360, mobile=False)
    chart(rows, out_dir / "lost-update-variability-mobile.svg", 360, 360, mobile=True)

    mode_source = EVIDENCE_DIR if args.render_only else out_dir
    mode_records = [
        parse_mode_output(mode, (mode_source / f"{mode}-output.txt").read_text(encoding="utf-8"))
        for mode in ["unsafe", "inventory-safe", "safe"]
    ]
    write_mode_csv(mode_records, out_dir / "mode-comparison.csv")
    mode_chart(mode_records, out_dir / "race-mode-comparison.svg", 640, 410, mobile=False)
    mode_chart(mode_records, out_dir / "race-mode-comparison-mobile.svg", 360, 470, mobile=True)

    artifacts = [
        "unsafe-output.txt",
        "safe-output.txt",
        "inventory-safe-output.txt",
        "variability-runs.csv",
        "lost-update-variability.svg",
        "lost-update-variability-mobile.svg",
        "mode-comparison.csv",
        "race-mode-comparison.svg",
        "race-mode-comparison-mobile.svg",
    ]
    if args.render_only:
        artifacts = [name for name in artifacts if name.endswith((".svg",)) or name == "mode-comparison.csv"]
    compare_with_canonical(out_dir, artifacts)

    if args.render_only:
        print("rendered variability and mode-comparison SVG charts from versioned evidence")
    else:
        print("wrote evidence outputs for unsafe, inventory-safe, safe, mode comparison and 10 variability runs")

if __name__ == "__main__":
    main()
