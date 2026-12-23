#!/usr/bin/env python3
"""Tests for deterministic SVG rendering."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RenderCiSvgTests(unittest.TestCase):
    def test_svg_outputs_use_stable_lf_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            desktop = Path(tmp) / "desktop.svg"
            mobile = Path(tmp) / "mobile.svg"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "render_ci_svg.py"),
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
