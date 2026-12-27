#!/usr/bin/env python3
"""Validate the public vendor evidence dataset."""

from __future__ import annotations

import csv
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

REQUIRED_COLUMNS = [
    "vendor",
    "service_page",
    "evidence_page",
    "market",
    "verified_on",
    "price_public",
    "price_notes",
    "timeline_public",
    "timeline_notes",
    "sample_report_public",
    "deliverables_public",
    "tools_public",
    "root_cause_observability",
    "scripts_or_raw_data",
    "retest_or_ci",
    "case_or_accreditation",
    "notes",
]

ENUM_COLUMNS = [
    "price_public",
    "timeline_public",
    "sample_report_public",
    "deliverables_public",
    "tools_public",
    "root_cause_observability",
    "scripts_or_raw_data",
    "retest_or_ci",
    "case_or_accreditation",
]

EXCERPT_COLUMNS = [
    "vendor",
    "category",
    "source_url",
    "source_language",
    "exact_excerpt",
    "why_it_matters",
    "capture_file",
    "verified_on",
]

EXCERPT_CATEGORIES = {
    "price",
    "timeline",
    "sample_report",
    "deliverables",
    "scripts_or_raw_data",
    "measurement_evidence",
    "retest_or_ci",
    "accreditation",
}

VALID_ENUMS = {"yes", "partial", "no"}
VALID_LANGUAGES = {"en", "es"}


def valid_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def valid_iso_date(value: str) -> bool:
    try:
        return date.fromisoformat(value) <= date.today()
    except ValueError:
        return False


def read_csv(path: Path) -> tuple[list[str] | None, list[dict[str, str]]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames, list(reader)


def validate_file(path: Path) -> list[str]:
    errors: list[str] = []
    fieldnames, rows = read_csv(path)
    if fieldnames != REQUIRED_COLUMNS:
        errors.append("columns do not match the required schema")
        return errors

    if len(rows) < 10:
        errors.append(f"expected at least 10 vendors, found {len(rows)}")

    vendors: set[str] = set()
    for index, row in enumerate(rows, start=2):
        vendor = row["vendor"].strip()
        prefix = f"row {index} ({vendor or 'missing vendor'})"
        if not vendor:
            errors.append(f"{prefix}: vendor is empty")
        elif vendor in vendors:
            errors.append(f"{prefix}: duplicate vendor")
        vendors.add(vendor)

        for column in ("service_page", "evidence_page"):
            if not valid_url(row[column].strip()):
                errors.append(f"{prefix}: {column} is not a valid https URL")

        if not valid_iso_date(row["verified_on"]):
            errors.append(f"{prefix}: verified_on is not ISO YYYY-MM-DD or is in the future")

        for column in ENUM_COLUMNS:
            if row[column] not in VALID_ENUMS:
                errors.append(f"{prefix}: {column} must be yes, partial or no")

        if row["price_public"] in {"yes", "partial"} and len(row["price_notes"].strip()) < 12:
            errors.append(f"{prefix}: price evidence needs a useful note")
        if row["timeline_public"] in {"yes", "partial"} and len(row["timeline_notes"].strip()) < 12:
            errors.append(f"{prefix}: timeline evidence needs a useful note")
        if len(row["notes"].strip()) < 40:
            errors.append(f"{prefix}: notes must explain the evidence basis")
        if not row["market"].strip():
            errors.append(f"{prefix}: market is empty")

    return errors


def validate_excerpt_file(path: Path, scan_path: Path) -> list[str]:
    errors: list[str] = []
    fieldnames, rows = read_csv(path)
    if fieldnames != EXCERPT_COLUMNS:
        return ["excerpt columns do not match the required schema"]
    scan_errors = validate_file(scan_path)
    if scan_errors:
        return ["scan must be valid before excerpts can be cross-checked"]
    _, scan_rows = read_csv(scan_path)
    scan_by_vendor = {row["vendor"]: row for row in scan_rows}

    if len(rows) < 8:
        errors.append(f"expected at least 8 evidence excerpts, found {len(rows)}")
    if len({row["vendor"] for row in rows}) < 5:
        errors.append("excerpts must cover at least 5 vendors")

    seen: set[tuple[str, str, str]] = set()
    for index, row in enumerate(rows, start=2):
        vendor = row["vendor"].strip()
        prefix = f"excerpt row {index} ({vendor or 'missing vendor'})"
        scan_row = scan_by_vendor.get(vendor)
        if scan_row is None:
            errors.append(f"{prefix}: vendor is not present in the scan")
            continue

        if row["category"] not in EXCERPT_CATEGORIES:
            errors.append(f"{prefix}: category is not controlled")
        source_url = row["source_url"].strip()
        allowed_urls = {scan_row["service_page"], scan_row["evidence_page"]}
        if not valid_url(source_url):
            errors.append(f"{prefix}: source_url is not a valid https URL")
        elif source_url not in allowed_urls:
            errors.append(f"{prefix}: source_url does not match the scan evidence URLs")
        if row["source_language"] not in VALID_LANGUAGES:
            errors.append(f"{prefix}: source_language must be en or es")
        excerpt = row["exact_excerpt"].strip()
        if not 25 <= len(excerpt) <= 320:
            errors.append(f"{prefix}: exact_excerpt must be 25-320 characters")
        if not 30 <= len(row["why_it_matters"].strip()) <= 220:
            errors.append(f"{prefix}: why_it_matters must explain the buying signal")
        if not valid_iso_date(row["verified_on"]):
            errors.append(f"{prefix}: verified_on is not ISO YYYY-MM-DD or is in the future")

        capture = row["capture_file"].strip()
        if capture:
            capture_path = path.parent / capture
            if not capture.startswith("captures/") or not capture.endswith(".webp"):
                errors.append(f"{prefix}: capture_file must be a webp file under captures/")
            elif not capture_path.exists():
                errors.append(f"{prefix}: capture_file does not exist")

        key = (vendor, row["category"], excerpt.lower())
        if key in seen:
            errors.append(f"{prefix}: duplicate excerpt")
        seen.add(key)

    return errors


def main() -> int:
    root = Path(__file__).resolve().parent
    scan_path = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "vendor-evidence-scan.csv"
    errors = validate_file(scan_path)
    excerpt_errors: list[str] = []
    if len(sys.argv) == 1:
        excerpt_errors = validate_excerpt_file(root / "vendor-evidence-excerpts.csv", scan_path)

    if errors or excerpt_errors:
        if errors:
            print(f"FAIL {scan_path.name}: {len(errors)} validation error(s)")
            for error in errors:
                print(f"- {error}")
        if excerpt_errors:
            print(f"FAIL vendor-evidence-excerpts.csv: {len(excerpt_errors)} validation error(s)")
            for error in excerpt_errors:
                print(f"- {error}")
        return 1
    print(f"OK {scan_path.name}: dataset schema, enums, dates, URLs and evidence notes are valid")
    if len(sys.argv) == 1:
        print("OK vendor-evidence-excerpts.csv: exact excerpts, source URLs, captures and dates are valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
