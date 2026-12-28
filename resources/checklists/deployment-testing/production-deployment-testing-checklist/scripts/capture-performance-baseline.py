#!/usr/bin/env python3
"""Capture a reproducible HTTP baseline snapshot with curl and write raw CSV plus fixed-methodology JSON."""
import argparse
import csv
import json
import os
import subprocess
import time
from datetime import date
from pathlib import Path

FIELDS = [
    "sample",
    "http_code",
    "size_download_bytes",
    "dns_ms",
    "tcp_connect_ms",
    "tls_handshake_ms",
    "ttfb_ms",
    "total_ms",
]

CURL_FIELDS = [
    ("http_code", "http_code"),
    ("size_download_bytes", "size_download"),
    ("dns_ms", "time_namelookup"),
    ("tcp_connect_ms", "time_connect"),
    ("tls_handshake_ms", "time_appconnect"),
    ("ttfb_ms", "time_starttransfer"),
    ("total_ms", "time_total"),
]


def percentile(values, pct):
    if not values:
        raise ValueError("percentile requires at least one value")
    ordered = sorted(values)
    pos = (len(ordered) - 1) * pct / 100
    lower = int(pos)
    upper = min(lower + 1, len(ordered) - 1)
    weight = pos - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def measure_once(target, timeout):
    output_template = ",".join(f"%{{{curl_field}}}" for _, curl_field in CURL_FIELDS)
    cmd = [
        "curl",
        "--compressed",
        "-o",
        os.devnull,
        "-sS",
        "--max-time",
        str(timeout),
        "-w",
        output_template,
        target,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"curl exited {result.returncode}: {result.stderr.strip()}")
    parts = result.stdout.strip().split(",")
    if len(parts) != len(CURL_FIELDS):
        raise RuntimeError(f"unexpected curl output: {result.stdout!r}")
    row = {}
    for (field, _), raw in zip(CURL_FIELDS, parts):
        if field == "http_code":
            row[field] = int(raw)
        elif field == "size_download_bytes":
            row[field] = int(float(raw))
        else:
            row[field] = round(float(raw) * 1000, 3)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", default="https://qapractices.com/checklists/production-deployment-testing-checklist/")
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--pause-ms", type=int, default=200)
    parser.add_argument("--timeout", type=int, default=20)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--write-canonical", action="store_true", help="overwrite the versioned canonical evidence (maintenance operation)")
    args = parser.parse_args()

    from evidence_compare import compare_with_canonical, resolve_output_dir

    if args.out_dir is None:
        args.out_dir = resolve_output_dir(args.write_canonical)
    elif args.write_canonical:
        raise SystemExit("--out-dir and --write-canonical are mutually exclusive")

    if args.samples < 5:
        raise SystemExit("--samples must be at least 5 for a meaningful baseline")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for _ in range(args.warmups):
        measure_once(args.target, args.timeout)
        time.sleep(args.pause_ms / 1000)

    rows = []
    for sample in range(1, args.samples + 1):
        row = {"sample": sample, **measure_once(args.target, args.timeout)}
        if row["http_code"] != 200:
            raise RuntimeError(f"sample {sample} returned HTTP {row['http_code']}")
        rows.append(row)
        time.sleep(args.pause_ms / 1000)

    csv_path = args.out_dir / "performance-baseline-qapractices.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    ttfb = [row["ttfb_ms"] for row in rows]
    total = [row["total_ms"] for row in rows]
    curl_version = subprocess.run(["curl", "--version"], capture_output=True, text=True, check=True).stdout.splitlines()[0]
    summary = {
        "schemaVersion": 1,
        "measurement": {
            "target": args.target,
            "measuredOn": str(date.today()),
            "tool": curl_version.split("  ")[0],
            "method": "GET with Accept-Encoding compression enabled",
            "sampleCount": len(rows),
            "warmupSamples": args.warmups,
            "pauseMs": args.pause_ms,
            "environment": "Windows workstation; the network path is part of this evidence snapshot, not a portable SLA",
        },
        "summaryMs": {
            "ttfbP50": round(percentile(ttfb, 50), 1),
            "ttfbP95": round(percentile(ttfb, 95), 1),
            "ttfbMax": round(max(ttfb), 1),
            "totalP50": round(percentile(total, 50), 1),
            "totalP95": round(percentile(total, 95), 1),
            "totalMax": round(max(total), 1),
        },
    }
    json_path = args.out_dir / "performance-baseline-qapractices.json"
    json_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {csv_path} ({len(rows)} rows)")
    print(f"wrote {json_path}: ttfb p50={summary['summaryMs']['ttfbP50']}ms p95={summary['summaryMs']['ttfbP95']}ms")
    compare_with_canonical(args.out_dir, ["performance-baseline-qapractices.csv", "performance-baseline-qapractices.json"])


if __name__ == "__main__":
    main()
