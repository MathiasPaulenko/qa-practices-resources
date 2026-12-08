import csv
import re
from pathlib import Path

PATTERNS = {
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "phone": re.compile(r"\b(?:\+?\d[\d(). -]{7,}\d)\b"),
    "government_id": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "card_number": re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
}


def read_rows(filename):
    with Path(filename).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def scan_rows(rows):
    findings = []
    for row_number, row in enumerate(rows, start=2):
        for field, value in row.items():
            for pattern_name, pattern in PATTERNS.items():
                if value and pattern.search(value):
                    findings.append(f"row {row_number}, field {field}: {pattern_name}")
    return findings


def test_control_fixture_detects_pii():
    assert scan_rows(read_rows("control-fixture.csv")), "the control fixture must trigger detections"


def test_masked_export_has_no_plain_pii():
    findings = scan_rows(read_rows("masked-export.csv"))
    assert not findings, "Plain PII found:\n" + "\n".join(findings[:10])
