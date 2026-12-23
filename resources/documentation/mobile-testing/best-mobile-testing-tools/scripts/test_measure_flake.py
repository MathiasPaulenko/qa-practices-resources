#!/usr/bin/env python3
"""Tests for the repeated-run flake summarizer."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from measure_flake import load_rows, summarize_rows, write_csv


class MeasureFlakeTests(unittest.TestCase):
    def test_mixed_outcomes_are_reported_as_flaky(self) -> None:
        rows = [
            {"runIndex": "1", "durationSeconds": "2.0", "exitCode": "0", "timedOut": "false"},
            {"runIndex": "2", "durationSeconds": "4.0", "exitCode": "1", "timedOut": "false"},
        ]
        summary = summarize_rows(rows)
        self.assertEqual(summary["failureRate"], 0.5)
        self.assertTrue(summary["outcomeChangedAcrossRuns"])
        self.assertEqual(summary["medianSeconds"], 3.0)

    def test_all_green_is_not_flaky(self) -> None:
        rows = [
            {"runIndex": str(i), "durationSeconds": "2.0", "exitCode": "0", "timedOut": "false"}
            for i in range(1, 31)
        ]
        summary = summarize_rows(rows)
        self.assertEqual(summary["failureRate"], 0.0)
        self.assertFalse(summary["outcomeChangedAcrossRuns"])

    def test_empty_matrix_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "empty"):
            summarize_rows([])

    def test_wrong_columns_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            path.write_text("runIndex,exitCode\n1,0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "columns"):
                load_rows(path)

    def test_csv_roundtrip(self) -> None:
        rows = [{"runIndex": "1", "durationSeconds": "1.5", "exitCode": "0", "timedOut": "false"}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "flake-runs.csv"
            write_csv(rows, path)
            self.assertNotIn(b"\r", path.read_bytes())
            self.assertEqual(load_rows(path), rows)


if __name__ == "__main__":
    unittest.main()
