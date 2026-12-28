#!/usr/bin/env python3
"""Render the measured PostgreSQL failover probe log as SVG timelines."""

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

EVENT_LABELS = {
    "failure_injected": "failure injected",
    "promotion_completed": "promotion completed",
    "failback_started": "failback started",
    "failback_promotion_completed": "failback promoted",
}

MOBILE_EVENT_LABELS = {
    "failure_injected": "failure",
    "promotion_completed": "promoted",
    "failback_started": "failback",
    "failback_promotion_completed": "promoted again",
}


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def render(rows: list[dict[str, str]], summary: dict[str, object], *, width: int, height: int, mobile: bool) -> str:
    left = 58 if not mobile else 42
    right = 34 if not mobile else 20
    top = 112 if not mobile else 174
    bottom = 78 if not mobile else 96
    plot_w = width - left - right
    plot_h = height - top - bottom

    first_ts = min(float(row["ts_epoch"]) for row in rows)
    last_ts = max(float(row["ts_epoch"]) for row in rows)
    span = max(1.0, last_ts - first_ts)
    max_latency = max(4500, max(int(row["latency_ms"] or 0) for row in rows))

    def x(ts: float) -> float:
        return left + ((ts - first_ts) / span) * plot_w

    def y(latency: float) -> float:
        return top + plot_h - (min(latency, max_latency) / max_latency) * plot_h

    parts: list[str] = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">')
    parts.append('<title id="title">Measured PostgreSQL failover write timeline</title>')
    parts.append('<desc id="desc">Write probe latency and errors during a real primary/replica failover and failback drill.</desc>')
    parts.append('<style>text{font-family:Inter,Segoe UI,Arial,sans-serif;fill:#172033}.small{font-size:11px}.label{font-size:12px;font-weight:600}.title{font-size:20px;font-weight:700}.axis{stroke:#64748b;stroke-width:1}.grid{stroke:#dbe4ef;stroke-width:1}.event{stroke:#7c3aed;stroke-width:1.4;stroke-dasharray:5 4}.success{fill:#0f9f6e}.error{fill:#dc2626}.timeout{fill:#f59e0b}.note{fill:#475569}</style>')
    parts.append(f'<rect width="{width}" height="{height}" fill="#ffffff"/>')
    parts.append(f'<text class="title" x="{left}" y="30">PostgreSQL failover write timeline</text>')
    subtitle = "Real Docker drill: promotion finished quickly, but the first correct write arrived much later."
    parts.append(f'<text class="small note" x="{left}" y="51">{esc(subtitle)}</text>')

    for tick in range(0, 5):
        latency = max_latency * tick / 4
        yy = y(latency)
        parts.append(f'<line class="grid" x1="{left}" x2="{width-right}" y1="{yy:.1f}" y2="{yy:.1f}"/>')
        label = f"{latency/1000:.0f}s" if latency >= 1000 else f"{latency:.0f}ms"
        parts.append(f'<text class="small note" x="{left-8}" y="{yy+4:.1f}" text-anchor="end">{label}</text>')

    parts.append(f'<line class="axis" x1="{left}" x2="{width-right}" y1="{top+plot_h}" y2="{top+plot_h}"/>')
    parts.append(f'<line class="axis" x1="{left}" x2="{left}" y1="{top}" y2="{top+plot_h}"/>')

    events = {str(item["name"]): float(item["ts_epoch"]) for item in summary["events"]}
    label_slots = [top - 12, top + 14]
    visible_event_labels = MOBILE_EVENT_LABELS if mobile else EVENT_LABELS
    for index, (name, label) in enumerate(visible_event_labels.items()):
        if name not in events:
            continue
        xx = x(events[name])
        parts.append(f'<line class="event" x1="{xx:.1f}" x2="{xx:.1f}" y1="{top-4}" y2="{top+plot_h}"/>')
        slot = label_slots[index % len(label_slots)]
        anchor = "end" if xx > width - 100 else "start"
        dx = -4 if anchor == "end" else 4
        parts.append(f'<text class="small" x="{xx+dx:.1f}" y="{slot}" text-anchor="{anchor}">{esc(label)}</text>')

    for row in rows:
        ts = float(row["ts_epoch"])
        latency = int(row["latency_ms"] or 0)
        xx = x(ts)
        yy = y(latency)
        if row["status"] == "success":
            klass = "success"
        elif latency >= 4000:
            klass = "timeout"
        else:
            klass = "error"
        parts.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{top+plot_h}" y2="{yy:.1f}" stroke="#cbd5e1" stroke-width="1"/>')
        parts.append(f'<circle class="{klass}" cx="{xx:.1f}" cy="{yy:.1f}" r="3.1"><title>probe {esc(row["seq"])}: {esc(row["status"])}, {latency} ms</title></circle>')

    metrics = summary["metrics"]
    first_write_ms = metrics["failure_to_first_correct_write_ms"]
    promotion_ms = metrics["failure_to_promotion_completed_ms"]
    lost = metrics["lost_committed_writes"]
    if mobile:
        box_y = top - 106
        parts.append(f'<rect x="{left}" y="{box_y}" width="{plot_w}" height="58" rx="5" fill="#f1f5f9"/>')
        mobile_lines = [
            f"promotion {promotion_ms/1000:.1f}s after failure",
            f"first correct write {first_write_ms/1000:.1f}s after failure",
            f"lost committed probes {lost}",
        ]
        for line_index, line in enumerate(mobile_lines):
            parts.append(f'<text class="label" x="{left+10}" y="{box_y+18+line_index*16}">{esc(line)}</text>')
    else:
        box_y = top - 46
        callout = f"promotion {promotion_ms/1000:.1f}s after failure; first correct write {first_write_ms/1000:.1f}s; lost committed probes {lost}"
        parts.append(f'<rect x="{left+8}" y="{box_y}" width="{min(plot_w-16, 620)}" height="30" rx="5" fill="#f1f5f9"/>')
        parts.append(f'<text class="label" x="{left+18}" y="{box_y+20}">{esc(callout)}</text>')

    x_label = "seconds since probe start"
    parts.append(f'<text class="small note" x="{left+plot_w/2}" y="{top+plot_h+48}" text-anchor="middle">{esc(x_label)}</text>')
    for tick in range(0, 6):
        ts = first_ts + span * tick / 5
        xx = x(ts)
        seconds = ts - first_ts
        if mobile and tick % 2:
            continue
        parts.append(f'<text class="small note" x="{xx:.1f}" y="{top+plot_h+18}" text-anchor="middle">{seconds:.0f}s</text>')

    footer = "Source: postgres-failover-probes CSV and postgres-failover-drill JSON, generated by scripts/postgres_failover_drill.py. Green writes are fast; orange probes hit the 4s timeout."
    if mobile:
        footer_lines = ["Source: postgres-failover-probes CSV + drill JSON.", "Green writes are fast; orange probes hit the 4s timeout."]
        for i, line in enumerate(footer_lines):
            parts.append(f'<text class="small note" x="{left}" y="{height-28+i*16}">{esc(line)}</text>')
    else:
        parts.append(f'<text class="small note" x="{left}" y="{height-10}">{esc(footer)}</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True)
    args = parser.parse_args()

    summary_path = EVIDENCE_DIR / f"postgres-failover-drill-{args.date}.json"
    probes_path = EVIDENCE_DIR / f"postgres-failover-probes-{args.date}.csv"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    with probes_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = [
        (ARTIFACTS_DIR / f"postgres-failover-timeline-{args.date}.svg", 960, 430, False),
        (ARTIFACTS_DIR / f"postgres-failover-timeline-mobile-{args.date}.svg", 380, 580, True),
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
