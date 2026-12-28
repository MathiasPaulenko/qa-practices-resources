#!/usr/bin/env python3
"""Render committed-write versus replica-visibility evidence as SVG charts."""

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


def event_times(summary: dict[str, object]) -> dict[str, float]:
    return {str(item["name"]): float(item["ts_epoch"]) for item in summary["events"]}


def render(
    write_rows: list[dict[str, str]],
    read_rows: list[dict[str, str]],
    summary: dict[str, object],
    *,
    width: int,
    height: int,
    mobile: bool,
) -> str:
    events = event_times(summary)
    partition = events["replication_partition_started"]
    failure = events["failure_injected"] - partition
    promotion = events["promotion_completed"] - partition
    first_correct = next(
        row
        for row in write_rows
        if row["status"] == "success" and float(row["ts_epoch"]) >= events["promotion_completed"]
    )
    first_correct_rel = float(first_correct["ts_epoch"]) - partition
    end_seconds = max(18.0, first_correct_rel + 2.2)

    left = 60 if not mobile else 44
    right = 28 if not mobile else 18
    top = 126 if not mobile else 176
    bottom = 124 if not mobile else 142
    plot_w = width - left - right
    plot_h = height - top - bottom

    successful_sequences = [int(row["probe_seq"]) for row in write_rows if row["status"] == "success" and row.get("probe_seq")]
    max_seq = max(successful_sequences) + 2
    lost_sequences = {int(seq) for seq in summary["data_loss"]["lost_probe_sequences"]}
    first_stale = next((float(row["ts_epoch"]) - partition for row in read_rows if row.get("stale") == "true"), None)

    def x_rel(seconds: float) -> float:
        return left + (seconds / end_seconds) * plot_w

    def x_ts(ts_epoch: float) -> float:
        return x_rel(ts_epoch - partition)

    def y_seq(seq: float) -> float:
        return top + plot_h - (seq / max_seq) * plot_h

    parts: list[str] = []
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">')
    parts.append('<title id="title">PostgreSQL replication consistency evidence</title>')
    parts.append('<desc id="desc">Committed write probes and newest visible replica sequence during a measured failover drill.</desc>')
    parts.append('<style>text{font-family:Inter,Segoe UI,Arial,sans-serif;fill:#172033}.small{font-size:11px}.label{font-size:12px;font-weight:600}.title{font-size:20px;font-weight:700}.axis{stroke:#64748b;stroke-width:1}.grid{stroke:#dbe4ef;stroke-width:1}.event{stroke:#7c3aed;stroke-width:1.4;stroke-dasharray:5 4}.note{fill:#475569}.write{fill:#0f9f6e}.writeLost{fill:#0f9f6e;stroke:#dc2626;stroke-width:1.8}.writeError{stroke:#dc2626;stroke-width:2}.read{fill:#2563eb}.readStale{fill:#f59e0b}.readLine{stroke:#2563eb;stroke-width:1.7;fill:none}.readError{stroke:#94a3b8;stroke-width:1.7}</style>')
    parts.append(f'<rect width="{width}" height="{height}" fill="#ffffff"/>')
    parts.append(f'<text class="title" x="{left}" y="30">Replication consistency evidence</text>')
    subtitle = "Committed probe writes versus the newest write visible through the replica read probe."
    parts.append(f'<text class="small note" x="{left}" y="51">{esc(subtitle)}</text>')

    if first_stale is not None:
        x0 = x_rel(first_stale)
        x1 = x_rel(promotion)
        parts.append(f'<rect x="{x0:.1f}" y="{top}" width="{x1-x0:.1f}" height="{plot_h}" fill="#f59e0b" opacity="0.10"/>')

    for seq_tick in range(0, max_seq + 1, 10):
        yy = y_seq(seq_tick)
        parts.append(f'<line class="grid" x1="{left}" x2="{width-right}" y1="{yy:.1f}" y2="{yy:.1f}"/>')
        parts.append(f'<text class="small note" x="{left-8}" y="{yy+4:.1f}" text-anchor="end">{seq_tick}</text>')
    zero_y = y_seq(0)
    parts.append(f'<line class="axis" x1="{left}" x2="{width-right}" y1="{zero_y:.1f}" y2="{zero_y:.1f}"/>')
    parts.append(f'<line class="axis" x1="{left}" x2="{left}" y1="{top}" y2="{top+plot_h}"/>')
    parts.append(f'<text class="small note" x="{left-8}" y="{top-8}" text-anchor="end">seq</text>')

    markers = [
        (failure, "failure" if mobile else "failure injected"),
        (promotion, "promoted" if mobile else "promotion completed"),
        (first_correct_rel, "first write" if mobile else "first correct write"),
    ]
    label_slots = [top - 12, top + 13, top - 28]
    for index, (rel, label) in enumerate(markers):
        xx = x_rel(rel)
        parts.append(f'<line class="event" x1="{xx:.1f}" x2="{xx:.1f}" y1="{top-4}" y2="{top+plot_h}"/>')
        anchor = "end" if xx > width - 92 else "start"
        dx = -4 if anchor == "end" else 4
        parts.append(f'<text class="small" x="{xx+dx:.1f}" y="{label_slots[index % len(label_slots)]}" text-anchor="{anchor}">{esc(label)}</text>')

    read_points: list[tuple[float, float]] = []
    for row in read_rows:
        if row["status"] != "success" or not row.get("max_visible_seq"):
            continue
        rel = float(row["ts_epoch"]) - partition
        if rel < 0 or rel > end_seconds:
            continue
        point = (x_ts(float(row["ts_epoch"])), y_seq(float(row["max_visible_seq"])))
        read_points.append(point)
    if len(read_points) >= 2:
        points = " ".join(f"{xx:.1f},{yy:.1f}" for xx, yy in read_points)
        parts.append(f'<polyline class="readLine" points="{points}"/>')

    for row in read_rows:
        rel = float(row["ts_epoch"]) - partition
        if rel < 0 or rel > end_seconds:
            continue
        xx = x_ts(float(row["ts_epoch"]))
        if row["status"] == "success" and row.get("max_visible_seq"):
            yy = y_seq(float(row["max_visible_seq"]))
            klass = "readStale" if row.get("stale") == "true" else "read"
            parts.append(f'<circle class="{klass}" cx="{xx:.1f}" cy="{yy:.1f}" r="2.6"><title>read probe {esc(row["seq"])}: visible seq {esc(row["max_visible_seq"])}, stale={esc(row.get("stale", "false"))}</title></circle>')
        elif row["status"] != "success":
            yy = y_seq(0)
            parts.append(f'<line class="readError" x1="{xx-3:.1f}" x2="{xx+3:.1f}" y1="{yy-3:.1f}" y2="{yy+3:.1f}"/><line class="readError" x1="{xx-3:.1f}" x2="{xx+3:.1f}" y1="{yy+3:.1f}" y2="{yy-3:.1f}"><title>read probe {esc(row["seq"])}: error</title></line>')

    for row in write_rows:
        rel = float(row["ts_epoch"]) - partition
        if rel < 0 or rel > end_seconds:
            continue
        xx = x_ts(float(row["ts_epoch"]))
        if row["status"] == "success" and row.get("probe_seq"):
            seq = int(row["probe_seq"])
            yy = y_seq(seq)
            klass = "writeLost" if seq in lost_sequences else "write"
            parts.append(f'<circle class="{klass}" cx="{xx:.1f}" cy="{yy:.1f}" r="3.4"><title>write probe {esc(row["probe_seq"])}: committed on {esc(row["server_host"])}, {row["latency_ms"]} ms</title></circle>')
        elif row["status"] != "success":
            yy = y_seq(0)
            parts.append(f'<line class="writeError" x1="{xx-4:.1f}" x2="{xx+4:.1f}" y1="{yy-4:.1f}" y2="{yy+4:.1f}"/><line class="writeError" x1="{xx-4:.1f}" x2="{xx+4:.1f}" y1="{yy+4:.1f}" y2="{yy-4:.1f}"><title>write attempt {esc(row["seq"])}: {esc(row["error"])}</title></line>')

    metrics = summary["metrics"]
    lost_count = metrics["lost_committed_writes"]
    stale_ms = metrics["stale_read_window_ms"]
    lag = metrics["replication_lag_bytes_at_cutover"]
    if mobile:
        box_y = 64
        parts.append(f'<rect x="{left}" y="{box_y}" width="{plot_w}" height="86" rx="5" fill="#f1f5f9"/>')
        lines = [
            f"{lost_count} committed writes lost (red rings)",
            f"replication lag at cutover {lag:,} bytes",
            f"stale replica reads for {stale_ms/1000:.1f}s",
            "orange reads stayed behind the write log",
        ]
        for index, line in enumerate(lines):
            parts.append(f'<text class="label" x="{left+10}" y="{box_y+18+index*17}">{esc(line)}</text>')
    else:
        box_y = 64
        callout = f"{lost_count} committed writes lost · lag {lag:,} bytes · stale reads {stale_ms/1000:.1f}s"
        parts.append(f'<rect x="{left}" y="{box_y}" width="{min(plot_w, 520)}" height="30" rx="5" fill="#f1f5f9"/>')
        parts.append(f'<text class="label" x="{left+10}" y="{box_y+20}">{esc(callout)}</text>')

    legend_y = top + plot_h + 58
    legend = [
        ("write committed", "write"),
        ("lost write", "writeLost"),
        ("replica visible seq", "read"),
        ("stale read", "readStale"),
    ]
    lx = left
    for label, klass in legend:
        if mobile and label in {"lost write", "stale read"}:
            continue
        parts.append(f'<circle class="{klass}" cx="{lx+5}" cy="{legend_y-4}" r="4"/>')
        parts.append(f'<text class="small note" x="{lx+14}" y="{legend_y}">{esc(label)}</text>')
        lx += 150 if not mobile else 132
    if mobile:
        parts.append(f'<circle class="writeLost" cx="{left+5}" cy="{legend_y+16}" r="4"/>')
        parts.append(f'<text class="small note" x="{left+14}" y="{legend_y+20}">lost write</text>')
        parts.append(f'<circle class="readStale" cx="{left+130}" cy="{legend_y+16}" r="4"/>')
        parts.append(f'<text class="small note" x="{left+139}" y="{legend_y+20}">stale read</text>')

    tick_step = 3 if not mobile else 6
    for tick in range(0, int(end_seconds) + 1, tick_step):
        xx = x_rel(tick)
        parts.append(f'<text class="small note" x="{xx:.1f}" y="{top+plot_h+18}" text-anchor="middle">{tick}s</text>')
    parts.append(f'<text class="small note" x="{left+plot_w/2}" y="{top+plot_h+34}" text-anchor="middle">seconds since replication partition</text>')

    footer = "Source: postgres-failover-probes CSV, postgres-read-probes CSV and postgres-failover-drill JSON. Red rings mark committed probes 13-23 that never reached the promoted replica."
    if mobile:
        footer_lines = [
            "Source: postgres write/read probe CSVs + drill JSON.",
            "Red rings mark committed probes 13-23 lost at cutover.",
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

    summary_path = EVIDENCE_DIR / f"postgres-failover-drill-{args.date}.json"
    write_path = EVIDENCE_DIR / f"postgres-failover-probes-{args.date}.csv"
    read_path = EVIDENCE_DIR / f"postgres-read-probes-{args.date}.csv"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    with write_path.open(newline="", encoding="utf-8") as handle:
        write_rows = list(csv.DictReader(handle))
    with read_path.open(newline="", encoding="utf-8") as handle:
        read_rows = list(csv.DictReader(handle))

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = [
        (ARTIFACTS_DIR / f"postgres-consistency-evidence-{args.date}.svg", 960, 540, False),
        (ARTIFACTS_DIR / f"postgres-consistency-evidence-mobile-{args.date}.svg", 380, 660, True),
    ]
    for path, width, height, mobile in outputs:
        path.write_text(render(write_rows, read_rows, summary, width=width, height=height, mobile=mobile), encoding="utf-8", newline="\n")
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
