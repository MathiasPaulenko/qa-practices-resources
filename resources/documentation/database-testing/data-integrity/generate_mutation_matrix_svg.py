"""Generate desktop and mobile SVGs from the measured mutation matrix."""

import html
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RESULTS = BASE_DIR / "results"

LAYERS = [
    ("targeted_sql", "Targeted SQL"),
    ("row_count", "Row count"),
    ("aggregate_sums", "Aggregate sums"),
    ("checksums", "Checksums"),
    ("golden_diff", "Golden diff"),
    ("gx_suite", "GX suite"),
]

SHORT_LABELS = {
    "duplicate_email": "duplicate customer email",
    "orphan_order": "orphan order",
    "null_total": "null order total",
    "order_total_mismatch": "order total mismatch",
    "consistent_rounding_drift": "consistent rounding drift",
    "missing_rows": "missing order rows",
    "temporal_inversion": "temporal inversion",
}


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def mark(x: float, y: float, caught: bool, size: int = 17) -> str:
    color = "#157f3d" if caught else "#b3261e"
    symbol = "✓" if caught else "—"
    return (
        f'<circle cx="{x}" cy="{y}" r="{size}" fill="{color}" opacity="0.94"/>'
        f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-size="18" font-weight="700" fill="#fff">{symbol}</text>'
    )


def desktop_svg(data: dict) -> str:
    mutations = data["mutations"]
    width = 1080
    left = 310
    cell_w = 118
    top = 112
    row_h = 56
    height = top + row_h * len(mutations) + 92
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Measured mutation matrix for data integrity checks</title>',
        '<desc id="desc">Seven seeded data defects compared against six detection layers in the PostgreSQL companion lab.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="32" y="38" font-size="25" font-weight="700" fill="#17202a">Which control catches which silent corruption?</text>',
        '<text x="32" y="64" font-size="14" fill="#52606d">Measured in the companion lab: PostgreSQL 16.16, deterministic seed, seven target-side mutations</text>',
    ]
    parts.append(f'<text x="32" y="98" font-size="13" font-weight="700" fill="#52606d">SEEDED DEFECT</text>')
    for index, (_, label) in enumerate(LAYERS):
        x = left + index * cell_w + cell_w / 2
        words = label.split()
        if len(words) > 1:
            parts.append(f'<text x="{x}" y="86" text-anchor="middle" font-size="12" font-weight="700" fill="#52606d">{esc(words[0])}</text>')
            parts.append(f'<text x="{x}" y="102" text-anchor="middle" font-size="12" font-weight="700" fill="#52606d">{esc(" ".join(words[1:]))}</text>')
        else:
            parts.append(f'<text x="{x}" y="98" text-anchor="middle" font-size="12" font-weight="700" fill="#52606d">{esc(label)}</text>')

    for row_index, mutation in enumerate(mutations):
        y = top + row_index * row_h
        center = y + row_h / 2
        if row_index % 2 == 0:
            parts.append(f'<rect x="24" y="{y}" width="{width - 48}" height="{row_h}" fill="#f6f8fa"/>')
        label = SHORT_LABELS.get(mutation["id"], mutation["id"].replace("_", " "))
        parts.append(f'<text x="36" y="{center - 2}" font-size="15" font-weight="650" fill="#17202a">{esc(label)}</text>')
        parts.append(f'<text x="36" y="{center + 17}" font-size="11" fill="#687684">{esc(mutation["file"])}</text>')
        for index, (layer, _) in enumerate(LAYERS):
            x = left + index * cell_w + cell_w / 2
            parts.append(mark(x, center, bool(mutation["layers"][layer])))
    footer_y = top + row_h * len(mutations) + 34
    parts.append(f'<circle cx="42" cy="{footer_y}" r="8" fill="#157f3d"/><text x="58" y="{footer_y + 5}" font-size="13" fill="#52606d">caught</text>')
    parts.append(f'<circle cx="132" cy="{footer_y}" r="8" fill="#b3261e"/><text x="148" y="{footer_y + 5}" font-size="13" fill="#52606d">escaped that layer</text>')
    parts.append(f'<text x="32" y="{footer_y + 34}" font-size="12" fill="#687684">Source: results/mutation-matrix.json. Golden diff catches every static-fixture mutation; the operational trade-off is explained in the guide.</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def mobile_svg(data: dict) -> str:
    mutations = data["mutations"]
    width = 420
    block_h = 96
    top = 86
    height = top + block_h * len(mutations) + 54
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Measured mutation matrix for data integrity checks</title>',
        '<desc id="desc">Seven seeded defects compared against six detection layers.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="20" y="32" font-size="20" font-weight="700" fill="#17202a">Mutation × control matrix</text>',
        '<text x="20" y="56" font-size="12" fill="#52606d">Measured in the PostgreSQL companion lab</text>',
    ]
    for row_index, mutation in enumerate(mutations):
        y = top + row_index * block_h
        if row_index % 2 == 0:
            parts.append(f'<rect x="10" y="{y}" width="{width - 20}" height="{block_h - 6}" rx="8" fill="#f6f8fa"/>')
        label = SHORT_LABELS.get(mutation["id"], mutation["id"].replace("_", " "))
        parts.append(f'<text x="22" y="{y + 22}" font-size="14" font-weight="700" fill="#17202a">{esc(label)}</text>')
        for index, (layer, layer_label) in enumerate(LAYERS):
            col = index % 2
            line = index // 2
            x_text = 22 + col * 200
            y_text = y + 43 + line * 18
            caught = bool(mutation["layers"][layer])
            color = "#157f3d" if caught else "#b3261e"
            symbol = "✓" if caught else "—"
            parts.append(f'<text x="{x_text}" y="{y_text}" font-size="12" fill="{color}" font-weight="700">{symbol}</text>')
            parts.append(f'<text x="{x_text + 18}" y="{y_text}" font-size="12" fill="#40505f">{esc(layer_label)}</text>')
    parts.append(f'<text x="20" y="{height - 20}" font-size="11" fill="#687684">✓ caught · — escaped that layer</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def cents(value: str) -> str:
    return f"{int(value):,}"


def rounding_evidence(data: dict) -> dict:
    mutation = next(
        item for item in data["mutations"] if item["id"] == "consistent_rounding_drift"
    )
    details = mutation["evidence"]["golden_diff_details"]
    return {
        "mutation": mutation,
        "items": details["order_items"]["changed"],
        "orders": details["orders"]["changed"],
        "reconciliation": mutation["reconciliation"],
        "aggregates": mutation["evidence"]["aggregate_mismatches"],
    }


def unit_price_change(row: dict) -> dict:
    change = next(item for item in row["changes"] if item["column"] == "unit_price_cents")
    order_id, line_no = row["key"].split("|")
    return {
        "order": order_id,
        "line": line_no,
        "golden": int(change["golden"]),
        "target": int(change["target"]),
        "delta": int(change["target"]) - int(change["golden"]),
    }


def total_change(row: dict) -> dict:
    change = next(item for item in row["changes"] if item["column"] == "total_cents")
    return {
        "order": row["key"],
        "golden": int(change["golden"]),
        "target": int(change["target"]),
        "delta": int(change["target"]) - int(change["golden"]),
    }


def rounding_desktop_svg(data: dict) -> str:
    evidence = rounding_evidence(data)
    items = [unit_price_change(row) for row in evidence["items"]]
    orders = [total_change(row) for row in evidence["orders"]]
    recon = evidence["reconciliation"]
    order_aggregate = next(
        item for item in evidence["aggregates"] if item["metric"] == "orders.total_cents"
    )
    width = 1080
    height = 580
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Measured row-level diff for consistent rounding drift</title>',
        '<desc id="desc">The exact order-item and order-total changes measured in the PostgreSQL companion lab.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="32" y="38" font-size="25" font-weight="700" fill="#17202a">What consistent rounding drift changed</text>',
        '<text x="32" y="64" font-size="14" fill="#52606d">Row-level golden diff measured by the companion; not a redrawn illustration</text>',
    ]
    cards = [
        ("ORDER ROWS", f"{recon['orders']['source_rows']} / {recon['orders']['target_rows']}", "source / target — unchanged"),
        ("LINE ROWS", f"{recon['order_items']['source_rows']} / {recon['order_items']['target_rows']}", "source / target — unchanged"),
        ("ORDER SUM", f"{cents(str(order_aggregate['source']))} → {cents(str(order_aggregate['target']))}", f"{order_aggregate['difference']} cents"),
        ("TARGET-ONLY INVARIANT", "PASS", "target still agrees with itself"),
    ]
    for index, (label, value, note) in enumerate(cards):
        x = 32 + index * 258
        parts.append(f'<rect x="{x}" y="88" width="240" height="76" rx="10" fill="#f6f8fa" stroke="#d9e2ec"/>')
        parts.append(f'<text x="{x + 16}" y="112" font-size="11" font-weight="700" fill="#687684">{esc(label)}</text>')
        parts.append(f'<text x="{x + 16}" y="137" font-size="19" font-weight="700" fill="#17202a">{esc(value)}</text>')
        parts.append(f'<text x="{x + 16}" y="155" font-size="11" fill="#687684">{esc(note)}</text>')

    left_x = 32
    table_y = 196
    parts.append(f'<text x="{left_x}" y="{table_y}" font-size="17" font-weight="700" fill="#17202a">Line prices rewritten down by one cent</text>')
    header_y = table_y + 34
    columns = [(left_x, "ORDER"), (left_x + 82, "LINE"), (left_x + 142, "GOLDEN"), (left_x + 252, "TARGET"), (left_x + 362, "Δ")]
    for x, label in columns:
        parts.append(f'<text x="{x}" y="{header_y}" font-size="11" font-weight="700" fill="#687684">{label}</text>')
    for row_index, row in enumerate(items):
        y = header_y + 18 + row_index * 31
        if row_index % 2 == 0:
            parts.append(f'<rect x="{left_x - 8}" y="{y - 17}" width="500" height="31" fill="#f6f8fa"/>')
        values = [row["order"], row["line"], cents(str(row["golden"])), cents(str(row["target"])), str(row["delta"])]
        for (x, _), value in zip(columns, values):
            fill = "#b3261e" if value == str(row["delta"]) else "#263645"
            parts.append(f'<text x="{x}" y="{y}" font-size="14" fill="{fill}">{esc(str(value))}</text>')

    right_x = 620
    parts.append(f'<text x="{right_x}" y="{table_y}" font-size="17" font-weight="700" fill="#17202a">Totals recomputed consistently</text>')
    header_y = table_y + 34
    right_columns = [(right_x, "ORDER"), (right_x + 100, "GOLDEN"), (right_x + 210, "TARGET"), (right_x + 320, "Δ")]
    for x, label in right_columns:
        parts.append(f'<text x="{x}" y="{header_y}" font-size="11" font-weight="700" fill="#687684">{label}</text>')
    for row_index, row in enumerate(orders):
        y = header_y + 18 + row_index * 35
        if row_index % 2 == 0:
            parts.append(f'<rect x="{right_x - 8}" y="{y - 18}" width="420" height="35" fill="#f6f8fa"/>')
        values = [row["order"], cents(str(row["golden"])), cents(str(row["target"])), str(row["delta"])]
        for (x, _), value in zip(right_columns, values):
            fill = "#b3261e" if value == str(row["delta"]) else "#263645"
            parts.append(f'<text x="{x}" y="{y}" font-size="14" fill="{fill}">{esc(str(value))}</text>')
    parts.append(f'<text x="{right_x}" y="{header_y + 152}" font-size="13" fill="#52606d">Quantities did not change. The 9-cent loss comes from</text>')
    parts.append(f'<text x="{right_x}" y="{header_y + 172}" font-size="13" fill="#52606d">multiplied quantities across {len(items)} rewritten lines.</text>')

    box_y = 440
    parts.append(f'<rect x="32" y="{box_y}" width="1016" height="92" rx="10" fill="#fff7ed" stroke="#fdba74"/>')
    parts.append(f'<text x="52" y="{box_y + 30}" font-size="15" font-weight="700" fill="#7c2d12">Why the target-internal check stays green</text>')
    parts.append(f'<text x="52" y="{box_y + 54}" font-size="13" fill="#7c2d12">The mutation rewrites the line prices first, then recomputes the order totals from those changed lines.</text>')
    parts.append(f'<text x="52" y="{box_y + 74}" font-size="13" fill="#7c2d12">Comparing target with itself proves consistency; comparing target with source exposes the −9 cent drift.</text>')
    parts.append(f'<text x="32" y="558" font-size="12" fill="#687684">Source: results/mutation-matrix.json · evidence.golden_diff_details for mutation 05_consistent_rounding_drift</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def rounding_mobile_svg(data: dict) -> str:
    evidence = rounding_evidence(data)
    items = [unit_price_change(row) for row in evidence["items"]]
    orders = [total_change(row) for row in evidence["orders"]]
    order_aggregate = next(
        item for item in evidence["aggregates"] if item["metric"] == "orders.total_cents"
    )
    width = 420
    height = 720
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Measured rounding-drift row diff</title>',
        '<desc id="desc">Exact line-price and order-total changes measured in the companion lab.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="20" y="32" font-size="20" font-weight="700" fill="#17202a">Rounding drift diff</text>',
        '<text x="20" y="55" font-size="12" fill="#52606d">Measured row-level golden diff</text>',
        '<rect x="20" y="76" width="380" height="72" rx="10" fill="#fff7ed" stroke="#fdba74"/>',
        f'<text x="36" y="102" font-size="13" font-weight="700" fill="#7c2d12">Order sum: {cents(str(order_aggregate["source"]))} → {cents(str(order_aggregate["target"]))} cents</text>',
        f'<text x="36" y="126" font-size="13" fill="#7c2d12">Rows unchanged; business total drifted {order_aggregate["difference"]} cents</text>',
    ]
    y = 178
    parts.append(f'<text x="20" y="{y}" font-size="15" font-weight="700" fill="#17202a">Line prices</text>')
    parts.append(f'<text x="20" y="{y + 28}" font-size="10" font-weight="700" fill="#687684">ORDER·LINE</text>')
    parts.append(f'<text x="142" y="{y + 28}" font-size="10" font-weight="700" fill="#687684">GOLDEN → TARGET</text>')
    parts.append(f'<text x="330" y="{y + 28}" font-size="10" font-weight="700" fill="#687684">Δ</text>')
    for index, row in enumerate(items):
        row_y = y + 52 + index * 30
        if index % 2 == 0:
            parts.append(f'<rect x="12" y="{row_y - 17}" width="396" height="30" fill="#f6f8fa"/>')
        parts.append(f'<text x="20" y="{row_y}" font-size="13" fill="#263645">{row["order"]}·{row["line"]}</text>')
        parts.append(f'<text x="142" y="{row_y}" font-size="13" fill="#263645">{cents(str(row["golden"]))} → {cents(str(row["target"]))}</text>')
        parts.append(f'<text x="330" y="{row_y}" font-size="13" fill="#b3261e">{row["delta"]}</text>')
    y2 = y + 52 + len(items) * 30 + 34
    parts.append(f'<text x="20" y="{y2}" font-size="15" font-weight="700" fill="#17202a">Order totals</text>')
    parts.append(f'<text x="20" y="{y2 + 28}" font-size="10" font-weight="700" fill="#687684">ORDER</text>')
    parts.append(f'<text x="112" y="{y2 + 28}" font-size="10" font-weight="700" fill="#687684">GOLDEN → TARGET</text>')
    parts.append(f'<text x="330" y="{y2 + 28}" font-size="10" font-weight="700" fill="#687684">Δ</text>')
    for index, row in enumerate(orders):
        row_y = y2 + 52 + index * 30
        if index % 2 == 0:
            parts.append(f'<rect x="12" y="{row_y - 17}" width="396" height="30" fill="#f6f8fa"/>')
        parts.append(f'<text x="20" y="{row_y}" font-size="13" fill="#263645">{row["order"]}</text>')
        parts.append(f'<text x="112" y="{row_y}" font-size="13" fill="#263645">{cents(str(row["golden"]))} → {cents(str(row["target"]))}</text>')
        parts.append(f'<text x="330" y="{row_y}" font-size="13" fill="#b3261e">{row["delta"]}</text>')
    note_y = y2 + 52 + len(orders) * 30 + 28
    parts.append(f'<rect x="20" y="{note_y}" width="380" height="92" rx="10" fill="#f6f8fa"/>')
    parts.append(f'<text x="34" y="{note_y + 27}" font-size="12" font-weight="700" fill="#40505f">Target-internal invariant: PASS</text>')
    parts.append(f'<text x="34" y="{note_y + 48}" font-size="12" fill="#52606d">The totals were recomputed from the changed lines,</text>')
    parts.append(f'<text x="34" y="{note_y + 68}" font-size="12" fill="#52606d">so target agrees with itself but not with source.</text>')
    parts.append(f'<text x="20" y="{height - 18}" font-size="10" fill="#687684">Source: mutation-matrix.json · 05_consistent_rounding_drift</text>')
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main() -> None:
    data = json.loads((RESULTS / "mutation-matrix.json").read_text(encoding="utf-8"))
    (RESULTS / "mutation-matrix.svg").write_text(desktop_svg(data), encoding="utf-8", newline="\n")
    (RESULTS / "mutation-matrix-mobile.svg").write_text(mobile_svg(data), encoding="utf-8", newline="\n")
    (RESULTS / "rounding-drift-diff.svg").write_text(rounding_desktop_svg(data), encoding="utf-8", newline="\n")
    (RESULTS / "rounding-drift-diff-mobile.svg").write_text(rounding_mobile_svg(data), encoding="utf-8", newline="\n")
    print("wrote mutation-matrix and rounding-drift SVG variants")


if __name__ == "__main__":
    main()
