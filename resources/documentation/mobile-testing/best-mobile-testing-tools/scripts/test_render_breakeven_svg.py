#!/usr/bin/env python3
"""Tests for the break-even SVG renderer."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from render_breakeven_svg import crossovers, render  # noqa: E402


def load_pricing() -> dict:
    return json.loads((ROOT / "data" / "device-cloud-pricing.json").read_text(encoding="utf-8"))


class CrossoverTests(unittest.TestCase):
    def test_crossovers_are_derived_from_pricing(self) -> None:
        pricing = load_pricing()
        data = crossovers(pricing)
        expected_browserstack = 199.0 / 0.17
        expected_slot = 250.0 / 0.17
        self.assertAlmostEqual(data["awsVsBrowserstack"], expected_browserstack)
        self.assertAlmostEqual(data["awsVsUnmeteredSlot"], expected_slot)

    def test_rendered_svg_contains_computed_crossover_annotations(self) -> None:
        pricing = load_pricing()
        svg = render(980, 480, False, pricing)
        data = crossovers(pricing)
        self.assertIn(f"{data['awsVsBrowserstack']:,.0f} device-min", svg)
        self.assertIn(f"{data['awsVsUnmeteredSlot']:,.0f} device-min", svg)
        self.assertIn("1,171 device-min", svg)

    def test_svg_changes_when_pricing_changes(self) -> None:
        pricing = load_pricing()
        svg = render(980, 480, False, pricing)
        sabotaged = json.loads(json.dumps(pricing))
        sabotaged["awsDeviceFarm"]["meteredRatePerDeviceMinute"] = 0.25
        svg_sabotaged = render(980, 480, False, sabotaged)
        self.assertNotEqual(svg, svg_sabotaged)
        self.assertNotIn("1,171 device-min", svg_sabotaged)


class RenderOutputTests(unittest.TestCase):
    def test_svg_outputs_use_stable_lf_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            desktop = Path(tmp) / "desktop.svg"
            mobile = Path(tmp) / "mobile.svg"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "render_breakeven_svg.py"),
                    "--output",
                    str(desktop),
                    "--mobile-output",
                    str(mobile),
                ],
                check=True,
                capture_output=True,
            )
            for path in (desktop, mobile):
                data = path.read_bytes()
                self.assertNotIn(b"\r", data)
                self.assertTrue(data.endswith(b"</svg>\n"))


if __name__ == "__main__":
    unittest.main()
