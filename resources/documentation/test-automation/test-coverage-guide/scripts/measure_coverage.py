#!/usr/bin/env python3
"""Measure statement and branch coverage for the four payment test suites."""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
SUITES = ["happy_path", "no_assertions", "branch_complete", "risk_based"]


def run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "coverage measurement failed\n"
            f"command: {' '.join(command)}\n{result.stdout}\n{result.stderr}"
        )
    return result


def pct(value: float) -> str:
    return f"{value:.1f}"


def pricing_file(data: dict) -> tuple[str, dict]:
    for filename, file_data in data["files"].items():
        if filename.replace("\\", "/").endswith("src/payments/pricing.py"):
            return filename, file_data
    raise KeyError("src/payments/pricing.py not found in coverage JSON")


def passed_count(output: str) -> str:
    match = re.search(r"(\d+) passed", output)
    return match.group(1) if match else "unknown"


def measure_suite(suite: str, temp_dir: Path) -> tuple[dict[str, str], str]:
    json_path = temp_dir / f"{suite}.json"
    command = [
        sys.executable,
        "-m",
        "pytest",
        f"suites/{suite}",
        "--cov=payments",
        "--cov-branch",
        "--cov-report=term-missing",
        f"--cov-report=json:{json_path}",
    ]
    result = run_command(command)
    data = json.loads(json_path.read_text(encoding="utf-8"))
    totals = data["totals"]
    filename, file_data = pricing_file(data)
    missing_lines = ",".join(str(line) for line in file_data["missing_lines"]) or "none"
    missing_branches = ",".join(
        f"{source}->{target}" for source, target in file_data["missing_branches"]
    ) or "none"

    row = {
        "suite": suite,
        "tests_passed": passed_count(result.stdout),
        "statement_coverage_pct": pct(totals["percent_statements_covered"]),
        "branch_coverage_pct": pct(totals["percent_branches_covered"]),
        "combined_coverage_pct": pct(totals["percent_covered"]),
        "covered_lines": str(totals["covered_lines"]),
        "num_statements": str(totals["num_statements"]),
        "covered_branches": str(totals["covered_branches"]),
        "num_branches": str(totals["num_branches"]),
        "missing_lines": missing_lines,
        "missing_branches": missing_branches,
    }

    report = "\n".join(
        [
            f"suite: {suite}",
            "command: python -m pytest "
            f"suites/{suite} --cov=payments --cov-branch --cov-report=term-missing",
            f"tests passed: {row['tests_passed']}",
            f"statement coverage: {row['statement_coverage_pct']}% "
            f"({row['covered_lines']}/{row['num_statements']} statements)",
            f"branch coverage: {row['branch_coverage_pct']}% "
            f"({row['covered_branches']}/{row['num_branches']} branches)",
            f"combined coverage.py metric: {row['combined_coverage_pct']}%",
            f"pricing file: {filename.replace(chr(92), '/')}",
            f"missing lines: {missing_lines}",
            f"missing branches (source->target): {missing_branches}",
            "",
        ]
    )
    return row, report


def main() -> None:
    ARTIFACTS.mkdir(exist_ok=True)
    rows: list[dict[str, str]] = []
    reports: list[str] = []
    with tempfile.TemporaryDirectory() as temp_name:
        temp_dir = Path(temp_name)
        for suite in SUITES:
            row, report = measure_suite(suite, temp_dir)
            rows.append(row)
            reports.append(report)
            (ARTIFACTS / f"coverage-report-{suite}.txt").write_text(
                report,
                encoding="utf-8",
                newline="\n",
            )

    fieldnames = list(rows[0])
    with (ARTIFACTS / "coverage-metrics.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    print(f"coverage artifacts written for {len(rows)} suites")


if __name__ == "__main__":
    main()
