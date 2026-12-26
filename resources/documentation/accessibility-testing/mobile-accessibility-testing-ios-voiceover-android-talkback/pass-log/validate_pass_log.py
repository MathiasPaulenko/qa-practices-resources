#!/usr/bin/env python3
"""Validate a screen-reader pass CSV against the companion schema contract."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = ROOT / "screen-reader-pass.schema.json"
DEFAULT_CSV = ROOT / "screen-reader-pass-template.csv"


def load_contract() -> tuple[list[str], dict[str, set[str]], dict[str, str], dict[str, int]]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    headers = schema["required"]
    enums = {
        name: set(prop["enum"])
        for name, prop in schema["properties"].items()
        if "enum" in prop
    }
    patterns = {
        name: prop["pattern"]
        for name, prop in schema["properties"].items()
        if "pattern" in prop
    }
    min_lengths = {
        name: prop["minLength"]
        for name, prop in schema["properties"].items()
        if "minLength" in prop
    }
    return headers, enums, patterns, min_lengths


def validate_row(row: dict[str, str], row_number: int, enums: dict[str, set[str]], patterns: dict[str, str], min_lengths: dict[str, int]) -> list[str]:
    errors: list[str] = []
    for field, allowed in enums.items():
        if row.get(field, "") not in allowed:
            errors.append(f"row {row_number}: {field} must be one of {sorted(allowed)}")
    for field, pattern in patterns.items():
        if not re.fullmatch(pattern, row.get(field, "")):
            errors.append(f"row {row_number}: {field} does not match /{pattern}/")
    for field, min_length in min_lengths.items():
        if len(row.get(field, "")) < min_length:
            unit = "character" if min_length == 1 else "characters"
            errors.append(f"row {row_number}: {field} must have at least {min_length} {unit}")

    verdict = row.get("verdict")
    if verdict in {"pass", "fail"}:
        for field in [
            "device",
            "os_version",
            "screen_reader_version",
            "app_build",
            "observed_announcement",
            "swipe_count",
            "action_count",
            "elapsed_seconds",
            "evidence_uri",
        ]:
            if not row.get(field, "").strip():
                errors.append(f"row {row_number}: {field} is required when verdict is {verdict}")
    if verdict == "fail":
        if row.get("severity") not in {"blocker", "critical", "major", "minor"}:
            errors.append(f"row {row_number}: fail rows need blocker/critical/major/minor severity")
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", row.get("wcag_criterion", "")):
            errors.append(f"row {row_number}: fail rows need a WCAG criterion such as 4.1.3")
    return errors


def validate(path: Path) -> list[str]:
    headers, enums, patterns, min_lengths = load_contract()
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        errors: list[str] = []
        if reader.fieldnames != headers:
            errors.append(f"header mismatch: expected {headers}, got {reader.fieldnames}")
            return errors
        for row_number, row in enumerate(reader, start=2):
            errors.extend(validate_row(row, row_number, enums, patterns, min_lengths))
        return errors


def self_test() -> int:
    headers, _, _, _ = load_contract()
    valid = {header: "" for header in headers}
    valid.update(
        {
            "journey_id": "login-critical",
            "step": "1",
            "platform": "ios",
            "user_goal": "Sign in",
            "action": "Move focus to the email field",
            "expected_announcement": "Email address, text field",
            "verdict": "pass",
            "wcag_criterion": "4.1.2",
        }
    )
    with tempfile.TemporaryDirectory() as tmp:
        invalid_path = Path(tmp) / "invalid.csv"
        with invalid_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers)
            writer.writeheader()
            writer.writerow(valid)
        errors = validate(invalid_path)
        if not any("device is required" in error for error in errors):
            print("self-test failed: missing pass-run metadata was not rejected")
            return 1
    print("self-test passed: incomplete pass-run rows are rejected")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", nargs="?", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    errors = validate(args.csv_path)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print(f"valid: {args.csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
