#!/usr/bin/env python3
"""Tests for the FrontRow CI classifier."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from frontrow_ci import classify_run, median, summarize, write_outputs


def run_payload(conclusion: str) -> dict:
    return {
        "id": 123,
        "created_at": "2026-10-05T09:45:17Z",
        "updated_at": "2026-10-05T09:45:27Z",
        "conclusion": conclusion,
    }


def job_payload(steps: list[tuple[str, str]]) -> dict:
    return {
        "started_at": "2026-10-05T09:45:17Z",
        "completed_at": "2026-10-05T09:45:27Z",
        "steps": [{"name": name, "conclusion": conclusion} for name, conclusion in steps],
    }


class FrontRowCiTests(unittest.TestCase):
    def test_browserstack_green_run_with_skipped_test_command_is_not_a_pass(self) -> None:
        row = classify_run(
            "browserstack-appium",
            run_payload("success"),
            job_payload([
                ("Build release APK", "skipped"),
                ("Run Appium suite via BrowserStack", "skipped"),
            ]),
        )
        self.assertEqual(row.classification, "credential-gate-green-skip")
        self.assertFalse(row.testStepReached)
        self.assertEqual(row.durationSeconds, 10)

    def test_maestro_build_gate_failure_is_not_framework_flakiness(self) -> None:
        row = classify_run(
            "maestro-android",
            run_payload("failure"),
            job_payload([
                ("Build release APK", "failure"),
                ("Run Maestro suite", "skipped"),
            ]),
        )
        self.assertEqual(row.classification, "build-gate-failure-before-tests")
        self.assertFalse(row.testStepReached)

    def test_reached_test_command_is_counted(self) -> None:
        row = classify_run(
            "maestro-android",
            run_payload("failure"),
            job_payload([
                ("Build release APK", "success"),
                ("Run Maestro suite", "failure"),
            ]),
        )
        self.assertEqual(row.classification, "test-command-ran")
        self.assertTrue(row.testStepReached)

    def test_summary_uses_reached_count_not_workflow_success_count(self) -> None:
        skipped = classify_run(
            "browserstack-appium",
            run_payload("success"),
            job_payload([
                ("Build release APK", "skipped"),
                ("Run Appium suite via BrowserStack", "skipped"),
            ]),
        )
        report = summarize([skipped])["workflows"]["browserstack-appium"]
        self.assertEqual(report["workflowSuccesses"], 1)
        self.assertEqual(report["testCommandRuns"], 0)

    def test_write_outputs_use_stable_lf_bytes(self) -> None:
        row = classify_run(
            "browserstack-appium",
            run_payload("success"),
            job_payload([
                ("Build release APK", "skipped"),
                ("Run Appium suite via BrowserStack", "skipped"),
            ]),
        )
        with tempfile.TemporaryDirectory() as tmp:
            write_outputs([row], Path(tmp))
            for name in ("frontrow-ci-runs.csv", "frontrow-ci-summary.json"):
                self.assertNotIn(b"\r", (Path(tmp) / name).read_bytes())

    def test_even_median(self) -> None:
        self.assertEqual(median([10, 20]), 15)

    def test_half_second_median_is_not_rounded_away(self) -> None:
        self.assertEqual(median([1030, 1031]), 1030.5)


if __name__ == "__main__":
    unittest.main()
