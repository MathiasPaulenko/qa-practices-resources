"""Capture a stable pytest transcript for the article evidence block."""

import os
import re
import subprocess
import sys
from pathlib import Path

env = os.environ.copy()
env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-q", "tests/"],
    check=True,
    capture_output=True,
    text=True,
    env=env,
)
clean = re.sub(r"in \d+(?:\.\d+)?s", "in (duration)", result.stdout)
with Path("evidence/pytest-lifecycle-run.txt").open("w", encoding="utf-8", newline="\n") as handle:
    handle.write(clean)
print("wrote evidence/pytest-lifecycle-run.txt")
