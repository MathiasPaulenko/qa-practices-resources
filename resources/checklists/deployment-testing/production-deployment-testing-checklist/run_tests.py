"""Run the regression suite for the executable verification scripts."""
import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent
    return subprocess.call([sys.executable, "-m", "pytest", "-q", "tests"], cwd=root)


if __name__ == "__main__":
    raise SystemExit(main())
