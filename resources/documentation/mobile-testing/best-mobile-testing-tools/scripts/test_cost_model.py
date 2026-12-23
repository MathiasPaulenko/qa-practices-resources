#!/usr/bin/env python3
"""Unit tests for cost_model.py using only the standard library."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from cost_model import Usage, estimate


def cost(report: dict, option: str) -> float:
    return next(row["monthlyCostUsd"] for row in report["results"] if row["option"] == option)


class CostModelTests(unittest.TestCase):
    def test_light_usage_matches_hand_calculated_runner_cost(self) -> None:
        report = estimate(Usage(android_minutes=300, ios_minutes=120, parallel=1, days_per_month=30, android_virtual_fraction=1.0))
        self.assertEqual(cost(report, "GitHub-hosted emulator/simulator runners"), 9.24)
        self.assertEqual(cost(report, "Firebase Test Lab Blaze"), 0.0)
        self.assertEqual(cost(report, "AWS Device Farm metered"), 71.40)
        self.assertEqual(report["cheapest"], "Firebase Test Lab Blaze")

    def test_heavy_usage_applies_free_allowances_once(self) -> None:
        report = estimate(Usage(android_minutes=3000, ios_minutes=3000, parallel=2, days_per_month=30, android_virtual_fraction=0.5))
        self.assertEqual(cost(report, "Firebase Test Lab Blaze"), 300.0)
        self.assertEqual(cost(report, "AWS Device Farm unmetered"), 1000.0)
        self.assertEqual(cost(report, "BrowserStack App Automate Device Cloud"), 398.0)

    def test_rejects_negative_device_minutes(self) -> None:
        with self.assertRaisesRegex(ValueError, "negative"):
            estimate(Usage(android_minutes=-1, ios_minutes=0, parallel=1, days_per_month=30, android_virtual_fraction=1.0))

    def test_result_order_is_sorted_by_cost(self) -> None:
        report = estimate(Usage(android_minutes=100, ios_minutes=100, parallel=1, days_per_month=30, android_virtual_fraction=1.0))
        costs = [row["monthlyCostUsd"] for row in report["results"]]
        self.assertEqual(costs, sorted(costs))

    def test_versioned_light_example_output_is_byte_stable(self) -> None:
        root = Path(__file__).resolve().parents[1]
        completed = subprocess.run(
            [
                sys.executable,
                str(root / "scripts" / "cost_model.py"),
                "--android-minutes",
                "300",
                "--ios-minutes",
                "120",
                "--format",
                "text",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        expected = (root / "data" / "cost-model-light.txt").read_text(encoding="utf-8")
        self.assertEqual(completed.stdout, expected)


if __name__ == "__main__":
    unittest.main()
