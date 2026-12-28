#!/usr/bin/env python3
"""Render the password-reset retest state timelines from the capture manifest."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

RESOURCE_DIR = Path(__file__).resolve().parents[1]
MANIFEST_PATH = RESOURCE_DIR / "evidence" / "retest-password-reset-seed-42.json"
import sys as _sys

sys_path = str(TESTS_DIR) if (TESTS_DIR := Path(__file__).resolve().parent) else ""
if sys_path not in _sys.path:
    _sys.path.insert(0, sys_path)
from evidence_output import compare_with_canonical, resolve_evidence_dir  # noqa: E402

_WRITE_CANONICAL = "--write-canonical" in _sys.argv
_OUT_DIR = resolve_evidence_dir(_WRITE_CANONICAL)
OUTPUT_PATH = _OUT_DIR / "retest-password-reset-seed-42-timeline.svg"
MOBILE_OUTPUT_PATH = _OUT_DIR / "retest-password-reset-seed-42-timeline-mobile.svg"

EXPECTED_ACTIONS = [
    "clean-seed-42-state",
    "existing-session-active",
    "first-token-issued",
    "first-token-valid",
    "reset-completed",
    "session-invalidated-on-next-sync",
    "first-token-replay-consumed",
    "second-token-issued",
    "second-token-expired",
]

LABELS = {
    "clean-seed-42-state": "Clean seed state",
    "existing-session-active": "Existing session active",
    "first-token-issued": "First token issued",
    "first-token-valid": "First token valid",
    "reset-completed": "Reset completed",
    "session-invalidated-on-next-sync": "Session invalidated on sync",
    "first-token-replay-consumed": "Replay returns consumed",
    "second-token-issued": "Second token issued",
    "second-token-expired": "Replacement token expired",
}

PASS_ACTIONS = {
    "reset-completed",
    "session-invalidated-on-next-sync",
    "first-token-replay-consumed",
    "second-token-expired",
}

STYLE = "text{font-family:Inter,Segoe UI,Arial,sans-serif;fill:#0f172a}.eyebrow{font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;fill:#2563eb}.headline{font-size:22px;font-weight:750}.subtitle{font-size:13px;fill:#475569}.time{font-size:12px;font-weight:700;fill:#2563eb}.action-label{font-size:16px;font-weight:700}.raw-action{font-size:11px;font-family:Consolas,Menlo,monospace;fill:#64748b}.state{font-size:12px;fill:#334155}.footer{font-size:11px;fill:#64748b}"
MOBILE_STYLE = "text{font-family:Inter,Segoe UI,Arial,sans-serif;fill:#0f172a}.eyebrow{font-size:11px;font-weight:700;letter-spacing:.11em;text-transform:uppercase;fill:#2563eb}.headline{font-size:18px;font-weight:750}.subtitle{font-size:11px;fill:#475569}.time{font-size:11px;font-weight:700;fill:#2563eb}.action-label{font-size:15px;font-weight:700}.raw-action{font-size:10px;font-family:Consolas,Menlo,monospace;fill:#64748b}.state{font-size:11px;fill:#334155}.footer{font-size:10px;fill:#64748b}"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text(x: int, y: int, value: str, css_class: str) -> str:
    return f'<text x="{x}" y="{y}" class="{css_class}">{escape(value)}</text>'


def validate_manifest(manifest: dict) -> list[dict]:
    events = manifest.get("sequence")
    if not isinstance(events, list) or len(events) != len(EXPECTED_ACTIONS):
        raise ValueError("manifest does not contain the expected nine retest events")

    actions = [event.get("action") for event in events]
    if actions != EXPECTED_ACTIONS:
        raise ValueError(f"unexpected retest action sequence: {actions}")

    required = {"resetState", "sessionState", "passwordVersion", "tokenCount", "mailCount"}
    for event in events:
        observed = event.get("observed")
        if not isinstance(observed, dict) or not required.issubset(observed):
            raise ValueError(f"event lacks required observed state: {event.get('action')}")
        if not isinstance(event.get("tMs"), int):
            raise ValueError(f"event lacks integer tMs: {event.get('action')}")
    return events


def state_lines(observed: dict) -> list[str]:
    token = observed.get("tokenResult")
    if token is None and observed.get("firstMailToken"):
        token = f"mailbox {observed['firstMailToken']}"
    token = token or "—"
    return [
        f"reset {observed['resetState']} · session {observed['sessionState']}",
        f"token {token}",
        (
            f"password v{observed['passwordVersion']} · "
            f"tokens {observed['tokenCount']} · mail {observed['mailCount']}"
        ),
    ]


def svg_header(width: int, height: int, style: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Password-reset retest state timeline</title>',
        '<desc id="desc">Nine deterministic retest actions with the observed reset, session, token, password and mailbox states.</desc>',
        "<style>",
        style,
        "</style>",
        f'<rect width="{width}" height="100%" fill="#ffffff"/>',
    ]


def marker_parts(x: int, center_y: int, passed: bool) -> list[str]:
    dot_fill = "#16a34a" if passed else "#2563eb"
    dot_bg = "#dcfce7" if passed else "#dbeafe"
    return [
        f'<circle cx="{x}" cy="{center_y}" r="13" fill="{dot_bg}"/>',
        f'<circle cx="{x}" cy="{center_y}" r="6" fill="{dot_fill}"/>',
    ]


def render(events: list[dict], manifest_digest: str) -> str:
    width = 760
    row_height = 74
    rows_top = 104
    rows_height = row_height * len(events)
    height = rows_top + rows_height + 54
    last_ms = max(event["tMs"] for event in events)

    parts = svg_header(width, height, STYLE)
    parts.extend(
        [
            text(24, 31, "Reproducible evidence · seed 42", "eyebrow"),
            text(24, 59, "Password-reset retest state timeline", "headline"),
            text(24, 81, f"{len(events)} observed actions · {last_ms / 1000:.3f}s sequence window · manifest sha256 {manifest_digest[:12]}", "subtitle"),
            f'<rect x="16" y="94" width="728" height="{rows_height + 18}" rx="18" fill="#f8fafc" stroke="#cbd5e1"/>',
            f'<line x1="390" y1="112" x2="390" y2="{rows_top + rows_height - 10}" stroke="#dbe3ec"/>',
        ]
    )

    for index, event in enumerate(events):
        action = event["action"]
        observed = event["observed"]
        y = rows_top + index * row_height
        center_y = y + 29
        if index < len(events) - 1:
            parts.append(f'<line x1="42" y1="{center_y + 14}" x2="42" y2="{center_y + row_height - 12}" stroke="#94a3b8" stroke-width="2"/>')
        parts.extend(marker_parts(42, center_y, action in PASS_ACTIONS))
        parts.extend(
            [
                text(66, y + 17, f"+{event['tMs'] / 1000:.3f}s", "time"),
                text(66, y + 38, f"{index + 1}. {LABELS[action]}", "action-label"),
                text(66, y + 57, action, "raw-action"),
            ]
        )
        for line_index, line in enumerate(state_lines(observed)):
            parts.append(text(410, y + 20 + line_index * 17, line, "state"))

    footer_y = rows_top + rows_height + 30
    parts.extend(
        [
            text(24, footer_y, "Generated directly from retest-password-reset-seed-42.json; timings are capture-relative.", "footer"),
            text(24, footer_y + 16, "Green markers are the closure oracles: completion, invalidation, replay rejection and expiry.", "footer"),
            "</svg>",
        ]
    )
    return "\n".join(parts) + "\n"


def render_mobile(events: list[dict], manifest_digest: str) -> str:
    width = 380
    row_height = 114
    rows_top = 108
    rows_height = row_height * len(events)
    height = rows_top + rows_height + 50
    last_ms = max(event["tMs"] for event in events)

    parts = svg_header(width, height, MOBILE_STYLE)
    parts.extend(
        [
            text(20, 26, "Reproducible evidence · seed 42", "eyebrow"),
            text(20, 51, "Password-reset retest state timeline", "headline"),
            text(20, 73, f"{len(events)} observed actions · {last_ms / 1000:.3f}s sequence window", "subtitle"),
            text(20, 89, f"manifest sha256 {manifest_digest[:12]}", "subtitle"),
            f'<rect x="10" y="100" width="360" height="{rows_height + 14}" rx="16" fill="#f8fafc" stroke="#cbd5e1"/>',
        ]
    )

    for index, event in enumerate(events):
        action = event["action"]
        observed = event["observed"]
        y = rows_top + index * row_height
        center_y = y + 28
        if index < len(events) - 1:
            parts.append(f'<line x1="30" y1="{center_y + 14}" x2="30" y2="{center_y + row_height - 12}" stroke="#94a3b8" stroke-width="2"/>')
        parts.extend(marker_parts(30, center_y, action in PASS_ACTIONS))
        parts.extend(
            [
                text(52, y + 17, f"+{event['tMs'] / 1000:.3f}s", "time"),
                text(52, y + 38, f"{index + 1}. {LABELS[action]}", "action-label"),
                text(52, y + 56, action, "raw-action"),
            ]
        )
        for line_index, line in enumerate(state_lines(observed)):
            parts.append(text(52, y + 75 + line_index * 16, line, "state"))

    footer_y = rows_top + rows_height + 27
    parts.extend(
        [
            text(20, footer_y, "Generated from retest-password-reset-seed-42.json; timings are capture-relative.", "footer"),
            text(20, footer_y + 15, "Green markers are the closure oracles.", "footer"),
            "</svg>",
        ]
    )
    return "\n".join(parts) + "\n"


def main() -> int:
    manifest_bytes = MANIFEST_PATH.read_bytes()
    manifest = json.loads(manifest_bytes)
    events = validate_manifest(manifest)
    digest = hashlib.sha256(manifest_bytes).hexdigest()
    OUTPUT_PATH.write_text(render(events, digest), encoding="utf-8", newline="\n")
    MOBILE_OUTPUT_PATH.write_text(render_mobile(events, digest), encoding="utf-8", newline="\n")
    print(f"wrote {OUTPUT_PATH} sha256={sha256(OUTPUT_PATH)}")
    print(f"wrote {MOBILE_OUTPUT_PATH} sha256={sha256(MOBILE_OUTPUT_PATH)}")
    compare_with_canonical(_OUT_DIR, ["retest-password-reset-seed-42-timeline.svg", "retest-password-reset-seed-42-timeline-mobile.svg"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
