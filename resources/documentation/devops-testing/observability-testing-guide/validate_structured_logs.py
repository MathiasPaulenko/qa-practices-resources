#!/usr/bin/env python3
"""Validate JSON-lines application logs. Requires Python 3.12."""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

REQUIRED_FIELDS = {"timestamp", "level", "service", "message"}
VALID_LEVELS = {"DEBUG", "INFO", "WARN", "ERROR", "FATAL"}
TRACE_ID_RE = re.compile(r"^[0-9a-f]{32}$")


def validate_event(line_number: int, event: dict) -> list[str]:
    errors: list[str] = []
    missing = REQUIRED_FIELDS - set(event)
    if missing:
        errors.append(f"line {line_number}: missing {sorted(missing)}")

    level = str(event.get("level", "")).upper()
    if level not in VALID_LEVELS:
        errors.append(f"line {line_number}: invalid level {event.get('level')!r}")

    raw_timestamp = str(event.get("timestamp", ""))
    try:
        parsed = datetime.fromisoformat(raw_timestamp.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            errors.append(f"line {line_number}: timestamp has no timezone")
    except ValueError:
        errors.append(f"line {line_number}: timestamp is not ISO 8601")

    trace_id = event.get("trace_id")
    if trace_id is not None and not TRACE_ID_RE.fullmatch(str(trace_id)):
        errors.append(f"line {line_number}: trace_id is not a 32-char hex value")

    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("app.log.jsonl")
    errors: list[str] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"line {line_number}: invalid JSON: {exc.msg}")
                continue
            errors.extend(validate_event(line_number, event))

    for error in errors:
        print(error)
    print(f"validated log file: {path}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
