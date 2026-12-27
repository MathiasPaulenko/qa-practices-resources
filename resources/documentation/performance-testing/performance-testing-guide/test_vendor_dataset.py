#!/usr/bin/env python3
"""Negative-control tests for the vendor evidence dataset validator."""

from pathlib import Path
import unittest

from validate_vendor_dataset import validate_excerpt_file, validate_file

ROOT = Path(__file__).resolve().parent
SCAN = ROOT / "vendor-evidence-scan.csv"
EXCERPTS = ROOT / "vendor-evidence-excerpts.csv"


class VendorDatasetValidationTest(unittest.TestCase):
    def test_current_dataset_is_valid(self) -> None:
        self.assertEqual([], validate_file(SCAN))

    def test_current_excerpts_are_valid(self) -> None:
        self.assertEqual([], validate_excerpt_file(EXCERPTS, SCAN))

    def test_broken_dataset_is_rejected(self) -> None:
        errors = validate_file(ROOT / "tests" / "broken-vendor-evidence-scan.csv")
        joined = "\n".join(errors)
        self.assertGreaterEqual(len(errors), 8)
        self.assertIn("not a valid https URL", joined)
        self.assertIn("verified_on", joined)
        self.assertIn("must be yes, partial or no", joined)
        self.assertIn("duplicate vendor", joined)

    def test_broken_excerpts_are_rejected(self) -> None:
        errors = validate_excerpt_file(ROOT / "tests" / "broken-vendor-evidence-excerpts.csv", SCAN)
        joined = "\n".join(errors)
        self.assertGreaterEqual(len(errors), 8)
        self.assertIn("category is not controlled", joined)
        self.assertIn("source_url is not a valid https URL", joined)
        self.assertIn("source_language must be en or es", joined)
        self.assertIn("capture_file does not exist", joined)
        self.assertIn("duplicate excerpt", joined)
        self.assertIn("vendor is not present in the scan", joined)


if __name__ == "__main__":
    unittest.main()
