"""Generate machine-readable and visual negative-control evidence."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence"
SECURE_JSON = EVIDENCE_DIR / "backend-evidence.json"
VULNERABLE_JSON = EVIDENCE_DIR / "backend-evidence-vulnerable.json"
VULNERABLE_OUTPUT = EVIDENCE_DIR / "backend-evidence-vulnerable-output.txt"
JSON_OUT = EVIDENCE_DIR / "negative-control-matrix.json"
SVG_OUT = EVIDENCE_DIR / "negative-control-matrix.svg"

FONT = "font-family='system-ui,Segoe UI,Arial,sans-serif'"
INK = "#1f2937"
MUTED = "#6b7280"
GRID = "#e5e7eb"
PASS = "#15803d"
PASS_BG = "#dcfce7"
FAIL = "#b91c1c"
FAIL_BG = "#fee2e2"


def test_files() -> dict[str, str]:
    mapping: dict[str, str] = {}
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        for name in re.findall(r"^def (test_\w+)\(", path.read_text(encoding="utf-8"), flags=re.MULTILINE):
            mapping[name] = path.name
    return mapping


def failed_tests(output: str) -> list[str]:
    return re.findall(r"^FAILED \S+::(test_\w+)", output, flags=re.MULTILINE)


def failure_signals(output: str) -> dict[str, str]:
    signals: dict[str, str] = {}
    matches = list(re.finditer(r"^_+ (test_\w+) _+$", output, flags=re.MULTILINE))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else output.find("=========================== short test summary info")
        section = output[match.end():end]
        first_error = next((line.strip()[2:].strip() for line in section.splitlines() if line.startswith("E       ")), "")
        if first_error:
            signals[match.group(1)] = re.sub(r"\s+", " ", first_error)[:180]
    return signals


def xml_escape(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def truncate(value: str, limit: int) -> str:
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def build_matrix() -> dict:
    secure = json.loads(SECURE_JSON.read_text(encoding="utf-8"))
    vulnerable = json.loads(VULNERABLE_JSON.read_text(encoding="utf-8"))
    output = VULNERABLE_OUTPUT.read_text(encoding="utf-8")
    files = test_files()
    failed = set(failed_tests(output))
    signals = failure_signals(output)
    vulnerable_passes = {row["test"] for row in vulnerable["results"]}

    rows = []
    for position, row in enumerate(secure["results"], start=1):
        name = row["test"]
        vulnerable_result = "fail" if name in failed else "pass" if name in vulnerable_passes else "missing"
        rows.append({
            "position": position,
            "file": files.get(name, "unknown"),
            "test": name,
            "oracle": row["oracle"],
            "secureObserved": row["observed"],
            "secureResult": "pass",
            "vulnerableResult": vulnerable_result,
            "vulnerableFailureSignal": signals.get(name),
        })

    counts = {
        "tests": len(rows),
        "securePass": sum(row["secureResult"] == "pass" for row in rows),
        "vulnerablePass": sum(row["vulnerableResult"] == "pass" for row in rows),
        "vulnerableFail": sum(row["vulnerableResult"] == "fail" for row in rows),
        "vulnerableMissing": sum(row["vulnerableResult"] == "missing" for row in rows),
    }
    return {
        "schemaVersion": 1,
        "artifactType": "negative-control-matrix",
        "target": "embedded-mock",
        "sourceFiles": {
            "secureEvidence": "evidence/backend-evidence.json",
            "vulnerableEvidence": "evidence/backend-evidence-vulnerable.json",
            "vulnerableOutput": "evidence/backend-evidence-vulnerable-output.txt",
        },
        "counts": counts,
        "reading": "A red vulnerable cell is the intended negative-control detection: the same contract passes against the secure fixture and fails when the fixture weakens that control.",
        "rows": rows,
    }


def cell(x: int, y: int, width: int, height: int, result: str) -> str:
    if result == "pass":
        color, bg, label = PASS, PASS_BG, "pass"
    elif result == "fail":
        color, bg, label = FAIL, FAIL_BG, "fail"
    else:
        color, bg, label = MUTED, "#f3f4f6", "missing"
    return (
        f"<rect x='{x}' y='{y}' width='{width}' height='{height}' fill='{bg}' stroke='{GRID}'/>"
        f"<text x='{x + width / 2}' y='{y + 16}' font-size='10' font-weight='700' text-anchor='middle' fill='{color}' {FONT}>{label}</text>"
    )


def generate_svg(matrix: dict) -> str:
    rows = sorted(matrix["rows"], key=lambda row: (row["vulnerableResult"] != "fail", row["position"]))
    row_h = 24
    top = 92
    width = 640
    height = top + len(rows) * row_h + 76
    result_x = 442
    result_w = 86
    parts = [
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>",
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>",
        f"<text x='14' y='21' font-size='15' font-weight='700' fill='{INK}' {FONT}>Negative-control matrix - password-reset backend contracts</text>",
        f"<text x='14' y='39' font-size='10.5' fill='{MUTED}' {FONT}>Same 24 pytest contracts against the embedded secure and vulnerable fixtures.</text>",
        f"<text x='14' y='53' font-size='10.5' fill='{MUTED}' {FONT}>Red vulnerable rows are intended detections.</text>",
        f"<text x='14' y='70' font-size='11' font-weight='600' fill='{INK}' {FONT}>secure: {matrix['counts']['securePass']}/24 pass  ·  vulnerable: {matrix['counts']['vulnerablePass']}/24 pass, {matrix['counts']['vulnerableFail']}/24 fail</text>",
        f"<text x='14' y='{top - 10}' font-size='10' font-weight='700' fill='{MUTED}' {FONT}>contract</text>",
        f"<text x='{result_x + result_w / 2}' y='{top - 10}' font-size='10' font-weight='700' text-anchor='middle' fill='{MUTED}' {FONT}>secure</text>",
        f"<text x='{result_x + result_w + result_w / 2}' y='{top - 10}' font-size='10' font-weight='700' text-anchor='middle' fill='{MUTED}' {FONT}>vulnerable</text>",
    ]
    for index, row in enumerate(rows):
        y = top + index * row_h
        if index % 2 == 0:
            parts.append(f"<rect x='6' y='{y}' width='{width - 12}' height='{row_h}' fill='#f8fafc'/>")
        label = truncate(row["test"].removeprefix("test_").replace("_", " "), 70)
        parts.append(f"<text x='14' y='{y + 16}' font-size='10.5' fill='{INK}' {FONT}>{xml_escape(label)}<title>{xml_escape(row['test'])} — {xml_escape(row['oracle'])}</title></text>")
        parts.append(cell(result_x, y, result_w, row_h, row["secureResult"]))
        parts.append(cell(result_x + result_w, y, result_w, row_h, row["vulnerableResult"]))
    footer_y = top + len(rows) * row_h + 18
    parts.extend([
        f"<rect x='14' y='{footer_y - 11}' width='10' height='10' fill='{FAIL_BG}' stroke='{GRID}'/><text x='30' y='{footer_y - 2}' font-size='10' fill='{INK}' {FONT}>intended vulnerable detection</text>",
        f"<rect x='230' y='{footer_y - 11}' width='10' height='10' fill='{PASS_BG}' stroke='{GRID}'/><text x='246' y='{footer_y - 2}' font-size='10' fill='{INK}' {FONT}>pass; policy-independent behavior or a fixture limit</text>",
        f"<text x='14' y='{footer_y + 20}' font-size='9.5' fill='{MUTED}' {FONT}>Generated from backend-evidence.json, backend-evidence-vulnerable.json and the versioned pytest output.</text>",
        "</svg>",
    ])
    return "".join(parts) + "\n"


def main() -> None:
    import sys

    from evidence_output import compare_with_canonical, resolve_evidence_dir

    out_dir = resolve_evidence_dir("--write-canonical" in sys.argv)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_out = out_dir / JSON_OUT.name
    svg_out = out_dir / SVG_OUT.name
    matrix = build_matrix()
    json_out.write_text(json.dumps(matrix, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    svg_out.write_text(generate_svg(matrix), encoding="utf-8", newline="")
    print(f"wrote {json_out} and {svg_out}: {matrix['counts']}")
    compare_with_canonical(out_dir, ["negative-control-matrix.json", "negative-control-matrix.svg"])


if __name__ == "__main__":
    main()
