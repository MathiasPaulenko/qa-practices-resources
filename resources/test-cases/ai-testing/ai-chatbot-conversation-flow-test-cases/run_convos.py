"""Run BotiumScript-shaped convo files against the deterministic simulator.

This is a reference runner for the versioned artifacts. It intentionally does
not replace botium-cli against a real connector; it exists so the companion can
prove that the conversation scripts exercise the same memory/fallback contracts
offline.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from chatbot_simulator import ChatbotSimulator

ROOT = Path(__file__).resolve().parent
CONVO_DIR = ROOT / "botium"


def parse_convo(path: Path) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    role: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer, role
        if role and buffer:
            turns.append((role, "\n".join(buffer).strip()))
        buffer = []

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if line in {"#me", "#bot"}:
            flush()
            role = line[1:]
        elif line.strip() and not line.startswith("#"):
            buffer.append(line)
    flush()
    return turns


def wildcard_match(pattern: str, actual: str) -> bool:
    regex = ".*".join(re.escape(part) for part in pattern.split("*"))
    return re.fullmatch(regex, actual, flags=re.IGNORECASE | re.DOTALL) is not None


def run_file(path: Path) -> list[str]:
    bot = ChatbotSimulator()
    session = path.stem
    failures: list[str] = []
    expected: str | None = None
    for role, text in parse_convo(path):
        if role == "me":
            actual = bot.send(session, text)
        elif role == "bot":
            expected = text
            if not wildcard_match(expected, actual):
                failures.append(f"expected /{expected}/ but got /{actual}/")
    return failures


def main() -> int:
    files = sorted(CONVO_DIR.glob("*.convo.txt"))
    total = len(files)
    failed = 0
    for path in files:
        failures = run_file(path)
        if failures:
            failed += 1
            print(f"FAIL {path.name}")
            for failure in failures:
                print(f"  {failure}")
        else:
            print(f"PASS {path.name}")
    print(f"{total - failed} passed, {failed} failed, {total} convo files")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
