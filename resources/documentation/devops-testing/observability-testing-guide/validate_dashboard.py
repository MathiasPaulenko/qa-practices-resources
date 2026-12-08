#!/usr/bin/env python3
"""Structural smoke test for an exported Grafana dashboard. Requires Python 3.12."""

import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable

VARIABLE_RE = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?")


def iter_panels(panels: Iterable[dict[str, Any]]) -> Iterable[dict[str, Any]]:
    for panel in panels:
        yield panel
        yield from iter_panels(panel.get("panels", []))


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("checkout-dashboard.json")
    dashboard = json.loads(path.read_text(encoding="utf-8"))
    templating = dashboard.get("templating", {}).get("list", [])
    variables = {item.get("name") for item in templating if item.get("name")}
    errors: list[str] = []

    for panel in iter_panels(dashboard.get("panels", [])):
        title = panel.get("title", "untitled")
        if panel.get("type") == "row":
            continue
        if not panel.get("datasource"):
            errors.append(f"panel {title!r}: missing datasource")
        for target in panel.get("targets", []):
            expression = target.get("expr", "")
            for variable in VARIABLE_RE.findall(expression):
                if variable not in variables and not variable.startswith("__"):
                    errors.append(f"panel {title!r}: unknown variable ${variable}")

    for error in errors:
        print(error)
    print(f"validated dashboard: {path}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
