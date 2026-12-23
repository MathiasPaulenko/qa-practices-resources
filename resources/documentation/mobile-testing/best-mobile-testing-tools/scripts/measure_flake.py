#!/usr/bin/env python3
"""Repeat one mobile test command and summarize pass/fail stability."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "data" / "flake-runs.csv"


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, round((len(ordered) - 1) * fraction)))
    return round(ordered[index], 3)


def summarize_rows(rows: list[dict[str, str]]) -> dict[str, Any]:
    if not rows:
        raise ValueError("cannot summarize an empty run matrix")
    durations = [float(row["durationSeconds"]) for row in rows]
    exit_codes = [int(row["exitCode"]) for row in rows]
    passed = sum(code == 0 for code in exit_codes)
    failed = len(rows) - passed
    return {
        "schemaVersion": 1,
        "runs": len(rows),
        "passed": passed,
        "failed": failed,
        "failureRate": round(failed / len(rows), 4),
        "outcomeChangedAcrossRuns": passed > 0 and failed > 0,
        "medianSeconds": round(statistics.median(durations), 3),
        "p95Seconds": percentile(durations, 0.95),
    }


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    required = {"runIndex", "durationSeconds", "exitCode", "timedOut"}
    if not rows or set(rows[0]) != required:
        raise ValueError(f"{path} does not have the expected flake-runs.csv columns")
    return rows


def measure(command: str, runs: int, timeout: float) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for index in range(1, runs + 1):
        started = time.monotonic()
        timed_out = False
        try:
            completed = subprocess.run(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=timeout,
                check=False,
            )
            exit_code = completed.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            exit_code = 124
        duration = time.monotonic() - started
        rows.append(
            {
                "runIndex": str(index),
                "durationSeconds": f"{duration:.3f}",
                "exitCode": str(exit_code),
                "timedOut": "true" if timed_out else "false",
            }
        )
    return rows


def write_csv(rows: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["runIndex", "durationSeconds", "exitCode", "timedOut"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--command", help="test command to repeat")
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--summarize", type=Path, help="only summarize an existing CSV")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        if args.summarize:
            rows = load_rows(args.summarize)
        else:
            if not args.command:
                raise ValueError("--command is required unless --summarize is used")
            if args.runs < 1:
                raise ValueError("--runs must be positive")
            rows = measure(args.command, args.runs, args.timeout)
            write_csv(rows, args.output)
        print(json.dumps(summarize_rows(rows), indent=2, sort_keys=True))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
