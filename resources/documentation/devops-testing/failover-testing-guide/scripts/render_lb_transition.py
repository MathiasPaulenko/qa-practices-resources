#!/usr/bin/env python3
"""Render the measured HAProxy active/passive transition as SVG evidence."""

from __future__ import annotations

import argparse
import csv
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence"
import sys as _sys

_sys.path.insert(0, str(ROOT / "scripts"))
from evidence_output import resolve_subdir  # noqa: E402

# canonical outputs live in artifacts/; reproduction runs write to runs/<timestamp>/artifacts
# unless --write-canonical explicitly requests the maintenance overwrite
ARTIFACTS_DIR = resolve_subdir("artifacts", "--write-canonical" in _sys.argv)


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def render(rows: list[dict[str, str]], summary: dict[str, object], *, width: int, height: int, mobile: bool) -> str:
    left = 72 if not mobile else 58
    right = 30 if not mobile else 18
    top = 122 if not mobile else 174
    bottom = 118 if not mobile else 138
    plot_w = width - left - right
    plot_h = height - top - bottom

    first_ts = min(float(row["ts_epoch"]) for row in rows)
    last_ts = max(float(row["ts_epoch"]) for row in rows)
    span = max(1.0, last_ts - first_ts)
    events = {str(item["name"]): float(item["ts_epoch"]) for item in summary["events"]}
    failure = events["backend_a_failure_injected"]
    restart = events["backend_a_restart_started"]

    first_error = next(row for row in rows if float(row["ts_epoch"]) >= failure and row["status"] != "200")
    first_backup = next(
        row for row in rows if float(row["ts_epoch"]) >= failure and row["status"] == "200" and row["backend"] == "backend-b"
    )
    first_return = next(
        row for row in rows if float(row["ts_epoch"]) >= restart and row["status"] == "200" and row["backend"] == "backend-a"
    )

    def x(ts_epoch: float) -> float:
        return left + ((ts_epoch - first_ts) / span) * plot_w

    lanes = {
        "backend-a": top + plot_h * 0.18,
        "backend-b": top + plot_h * 0.50,
        "error": top + plot_h * 0.82,
    }

    parts: list[str] = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">')
    parts.append('<title id="title">Measured HAProxy active/passive failover transition</title>')
    parts.append('<desc id="desc">HTTP probe rows showing backend A, temporary 503 errors, backup B and failback to backend A.</desc>')
    parts.append('<style>text{font-family:Inter,Segoe UI,Arial,sans-serif;fill:#172033}.small{font-size:11px}.label{font-size:12px;font-weight:600}.title{font-size:20px;font-weight:700}.lane{stroke:#cbd5e1;stroke-width:1}.event{stroke:#7c3aed;stroke-width:1.4;stroke-dasharray:5 4}.note{fill:#475569}.backendA{fill:#2563eb}.backendB{fill:#7c3aed}.error{fill:#dc2626}.highlight{fill:none;stroke:#f59e0b;stroke-width:2.3}</style>')
    parts.append(f'<rect width="{width}" height="{height}" fill="#ffffff"/>')
    parts.append(f'<text class="title" x="{left}" y="30">HAProxy backend transition evidence</text>')
    subtitle = "Every dot is a real HTTP probe row; the lane shows which backend answered, or whether the user saw a 503."
    parts.append(f'<text class="small note" x="{left}" y="51">{esc(subtitle)}</text>')

    lane_labels = [("backend-a", "backend A"), ("backend-b", "backend B"), ("error", "HTTP error")]
    for key, label in lane_labels:
        yy = lanes[key]
        parts.append(f'<line class="lane" x1="{left}" x2="{width-right}" y1="{yy:.1f}" y2="{yy:.1f}"/>')
        parts.append(f'<text class="small note" x="{left-9}" y="{yy+4:.1f}" text-anchor="end">{esc(label)}</text>')

    event_labels = [
        (failure, "backend A stopped" if not mobile else "A stopped"),
        (restart, "backend A restarted" if not mobile else "A restarted"),
    ]
    for index, (ts, label) in enumerate(event_labels):
        xx = x(ts)
        parts.append(f'<line class="event" x1="{xx:.1f}" x2="{xx:.1f}" y1="{top-6}" y2="{top+plot_h}"/>')
        anchor = "end" if xx > width - 120 else "start"
        dx = -4 if anchor == "end" else 4
        parts.append(f'<text class="small" x="{xx+dx:.1f}" y="{top-12+index*15}" text-anchor="{anchor}">{esc(label)}</text>')

    for row in rows:
        xx = x(float(row["ts_epoch"]))
        if row["status"] == "200" and row["backend"] in {"backend-a", "backend-b"}:
            key = row["backend"]
            klass = "backendA" if key == "backend-a" else "backendB"
            yy = lanes[key]
            parts.append(f'<circle class="{klass}" cx="{xx:.1f}" cy="{yy:.1f}" r="2.4"><title>probe {esc(row["seq"])}: HTTP 200 from {esc(key)}, {esc(row["latency_ms"])} ms</title></circle>')
        else:
            yy = lanes["error"]
            parts.append(f'<rect class="error" x="{xx-2.7:.1f}" y="{yy-2.7:.1f}" width="5.4" height="5.4"><title>probe {esc(row["seq"])}: HTTP {esc(row["status"])}, {esc(row["latency_ms"])} ms</title></rect>')

    highlighted = [
        (first_error, "first 503"),
        (first_backup, "first backup 200"),
        (first_return, "primary returns"),
    ]
    for row, label in highlighted:
        xx = x(float(row["ts_epoch"]))
        if row["status"] == "200" and row["backend"] in lanes:
            yy = lanes[row["backend"]]
        else:
            yy = lanes["error"]
        parts.append(f'<circle class="highlight" cx="{xx:.1f}" cy="{yy:.1f}" r="7"/>')
        if not mobile:
            parts.append(f'<text class="small" x="{xx+8:.1f}" y="{yy-8:.1f}">{esc(label)} probe {esc(row["seq"])}</text>')

    metrics = summary["metrics"]
    first_error_ms = metrics["failure_to_first_error_ms"]
    backup_ms = metrics["failure_to_first_backup_success_ms"]
    return_ms = metrics["failback_to_primary_success_ms"]
    errors = metrics["user_visible_errors"]
    if mobile:
        box_y = 65
        parts.append(f'<rect x="{left}" y="{box_y}" width="{plot_w}" height="88" rx="5" fill="#f1f5f9"/>')
        lines = [
            f"first 503 after {first_error_ms} ms",
            f"backup serving after {backup_ms/1000:.1f}s",
            f"primary back after {return_ms} ms",
            f"user-visible HTTP errors: {errors}",
        ]
        for index, line in enumerate(lines):
            parts.append(f'<text class="label" x="{left+10}" y="{box_y+18+index*17}">{esc(line)}</text>')
    else:
        box_y = 65
        callout = f"first 503 {first_error_ms} ms · first backup success {backup_ms/1000:.1f}s · failback {return_ms} ms · visible errors {errors}"
        parts.append(f'<rect x="{left}" y="{box_y}" width="{min(plot_w, 650)}" height="30" rx="5" fill="#f1f5f9"/>')
        parts.append(f'<text class="label" x="{left+10}" y="{box_y+20}">{esc(callout)}</text>')

    legend_y = top + plot_h + 56
    legend = [("backend A", "backendA"), ("backend B", "backendB"), ("HTTP error", "error")]
    lx = left
    for label, klass in legend:
        parts.append(f'<circle class="{klass}" cx="{lx+5}" cy="{legend_y-4}" r="4"/>')
        parts.append(f'<text class="small note" x="{lx+14}" y="{legend_y}">{esc(label)}</text>')
        lx += 128 if not mobile else 112

    tick_count = 6 if not mobile else 4
    for tick in range(tick_count):
        ts = first_ts + span * tick / (tick_count - 1)
        xx = x(ts)
        seconds = ts - first_ts
        parts.append(f'<text class="small note" x="{xx:.1f}" y="{top+plot_h+18}" text-anchor="middle">{seconds:.0f}s</text>')
    parts.append(f'<text class="small note" x="{left+plot_w/2}" y="{top+plot_h+34}" text-anchor="middle">seconds since HTTP probe start</text>')

    footer = "Source: lb-failover-probes CSV and lb-failover-drill JSON, generated by scripts/lb_failover_drill.py. Orange rings mark the first visible error, first backup success and return to primary."
    if mobile:
        footer_lines = [
            "Source: lb-failover-probes CSV + lb-failover-drill JSON.",
            "Orange rings mark first error, backup success and failback.",
        ]
        for index, line in enumerate(footer_lines):
            parts.append(f'<text class="small note" x="{left}" y="{height-30+index*16}">{esc(line)}</text>')
    else:
        parts.append(f'<text class="small note" x="{left}" y="{height-10}">{esc(footer)}</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True)
    args = parser.parse_args()

    summary_path = EVIDENCE_DIR / f"lb-failover-drill-{args.date}.json"
    probes_path = EVIDENCE_DIR / f"lb-failover-probes-{args.date}.csv"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    with probes_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = [
        (ARTIFACTS_DIR / f"lb-backend-transition-{args.date}.svg", 960, 470, False),
        (ARTIFACTS_DIR / f"lb-backend-transition-mobile-{args.date}.svg", 380, 610, True),
    ]
    for path, width, height, mobile in outputs:
        path.write_text(render(rows, summary, width=width, height=height, mobile=mobile), encoding="utf-8", newline="\n")
        print(f"wrote {path}")

    if not "--write-canonical" in _sys.argv:
        print()
        print(f"reproduction written under {ARTIFACTS_DIR.relative_to(ROOT)} — canonical evidence untouched")
        print("comparison vs canonical evidence:")
        canonical_artifacts = ROOT / "artifacts"
        for path, *_rest in outputs:
            canonical_file = canonical_artifacts / path.name
            if not canonical_file.exists():
                print(f"  {path.name}: no canonical counterpart")
                continue
            run_bytes = path.read_bytes()
            if run_bytes == canonical_file.read_bytes():
                print(f"  {path.name}: byte-identical to canonical")
            elif run_bytes.decode("utf-8").replace(chr(13) + chr(10), chr(10)) == canonical_file.read_bytes().decode("utf-8").replace(chr(13) + chr(10), chr(10)):
                print(f"  {path.name}: identical to canonical up to line endings")
            else:
                print(f"  {path.name}: differs from canonical (inspect run output)")
    else:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
