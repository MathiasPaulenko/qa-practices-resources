#!/usr/bin/env python3
"""Generate deterministic SVG evidence charts from the versioned measurement files."""
import argparse
import csv
import json
import math
from html import escape
from pathlib import Path

FONT = "system-ui,Segoe UI,Arial,sans-serif"


def percentile(values, pct):
    ordered = sorted(values)
    pos = (len(ordered) - 1) * pct / 100
    lower = int(pos)
    upper = min(lower + 1, len(ordered) - 1)
    weight = pos - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def text(x, y, value, size=11, fill="#1f2937", anchor="start", weight="400"):
    return (
        f"<text x='{x}' y='{y}' font-size='{size}' text-anchor='{anchor}' "
        f"font-weight='{weight}' fill='{fill}' font-family='{FONT}'>{escape(str(value))}</text>"
    )


def line(x1, y1, x2, y2, stroke="#e5e7eb", width=1, dash=None):
    dash_attr = f" stroke-dasharray='{dash}'" if dash else ""
    return f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{stroke}' stroke-width='{width}'{dash_attr}/>"


def fmt(value):
    return f"{value:.1f}".rstrip("0").rstrip(".")


def shutdown_environment_label(trace):
    measurement = trace.get("measurement", {})
    environment = measurement.get("environment", "")
    version = measurement.get("pythonVersion", "")
    short_version = ".".join(version.split(".")[:2]) if version else "unknown"
    if "python:3.13-slim" in environment and "Docker" in environment:
        return "Docker python:3.13-slim"
    if "Docker" in environment:
        return f"Docker python:{short_version}"
    if environment.startswith("Linux"):
        return f"Linux python:{short_version}"
    if environment.startswith("Darwin") or "macOS" in environment:
        return f"macOS python:{short_version}"
    return environment or "measured environment"


def shutdown_delay_seconds(trace):
    return trace.get("measurement", {}).get("slowRequestDelayMs", 0) / 1000


def write_svg(path, width, height, parts):
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>"
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>"
        + "".join(parts)
        + "</svg>"
    )
    path.write_text(svg + "\n", encoding="utf-8", newline="\n")


def performance_chart(csv_path, meta_path, output):
    rows = []
    with csv_path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append({key: float(value) if key not in ("sample", "http_code", "size_download_bytes") else int(value) for key, value in row.items()})
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    width, height = 560, 380
    left, right, top, bottom = 52, 18, 68, 82
    plot_w = width - left - right
    plot_h = height - top - bottom
    max_value = max(max(row["ttfb_ms"], row["total_ms"]) for row in rows)
    y_max = max(500, math.ceil((max_value * 1.08) / 500) * 500)
    sample_max = len(rows)

    def x(sample):
        return left + (sample - 1) / max(1, sample_max - 1) * plot_w

    def y(ms):
        return top + plot_h - ms / y_max * plot_h

    ttfb = [row["ttfb_ms"] for row in rows]
    total = [row["total_ms"] for row in rows]
    p50 = percentile(ttfb, 50)
    p95 = percentile(ttfb, 95)
    parts = [
        text(16, 24, "Measured production baseline before deployment", 15, weight="700"),
        text(
            16,
            42,
            f"{len(rows)} compressed HTTPS GETs, {meta['measurement']['measuredOn']}; network path included. Dashed lines are TTFB percentiles.",
        ),
    ]
    for step in range(6):
        value = y_max * step / 5
        yy = y(value)
        parts.append(line(left, yy, width - right, yy))
        parts.append(text(46, yy + 4, int(value), 10, "#6b7280", "end"))
    parts.append(line(left, top + plot_h, width - right, top + plot_h, "#6b7280"))

    for row in rows:
        parts.append(f"<circle cx='{x(row['sample']):.1f}' cy='{y(row['total_ms']):.1f}' r='2.5' fill='#9ca3af' fill-opacity='0.65'/>")
    for row in rows:
        parts.append(f"<circle cx='{x(row['sample']):.1f}' cy='{y(row['ttfb_ms']):.1f}' r='2.8' fill='#2563eb' fill-opacity='0.82'/>")

    for value, color, label in ((p50, "#059669", "p50"), (p95, "#dc2626", "p95")):
        yy = y(value)
        parts.append(line(left, yy, width - right, yy, color, 1.5, "5 3"))
        parts.append(text(width - right - 2, yy - 4, f"{label} {fmt(value)} ms", 9, color, "end", "600"))

    for sample in (1, 10, 20, 30, 40):
        xx = x(sample)
        parts.append(line(xx, top + plot_h, xx, top + plot_h + 4, "#6b7280"))
        parts.append(text(xx, top + plot_h + 17, sample, 10, "#6b7280", "middle"))
    parts.append(text(left + plot_w / 2, top + plot_h + 36, "sequential sample", 10, "#6b7280", "middle"))
    parts.append(text(left, top - 8, "ms", 10, "#6b7280"))

    legend_y = height - 20
    parts.extend([
        f"<circle cx='18' cy='{legend_y - 4}' r='4' fill='#2563eb' fill-opacity='0.82'/>",
        text(28, legend_y, "TTFB", 11),
        f"<circle cx='82' cy='{legend_y - 4}' r='4' fill='#9ca3af' fill-opacity='0.65'/>",
        text(92, legend_y, "full response", 11),
        text(width - 18, legend_y, f"TTFB p50 {fmt(p50)} ms · p95 {fmt(p95)} ms · max {fmt(max(ttfb))} ms", 11, "#374151", "end", "600"),
    ])
    write_svg(output, width, height, parts)


def shutdown_chart(trace_path, output):
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    events = {event["event"]: event for event in trace["timeline"]}
    width, height = 560, 330
    left, right = 76, 26
    plot_w = width - left - right
    x_max = math.ceil((events["process_exited"]["ms"] + 120) / 500) * 500

    def x(ms):
        return left + ms / x_max * plot_w

    slow_start = events["slow_start"]["ms"]
    slow_end = events["slow_client_complete"]["ms"]
    sigterm = events["sigterm_sent"]["ms"]
    probe = events["new_probe_after_sigterm"]
    process_exit = events["process_exited"]["ms"]
    drain = trace["summary"]["drainAfterSigtermMs"]

    parts = [
        text(16, 24, "Measured SIGTERM graceful-shutdown trace", 15, weight="700"),
        text(16, 42, f"{shutdown_environment_label(trace)}, one {shutdown_delay_seconds(trace):.1f} s in-flight request; times relative to request start."),
    ]

    axis_y = 236
    for ms in range(0, int(x_max) + 1, 500):
        xx = x(ms)
        parts.append(line(xx, 64, xx, axis_y, "#f3f4f6"))
        parts.append(line(xx, axis_y, xx, axis_y + 4, "#6b7280"))
        parts.append(text(xx, axis_y + 18, ms, 10, "#6b7280", "middle"))
    parts.append(line(left, axis_y, width - right, axis_y, "#6b7280"))
    parts.append(text((left + width - right) / 2, axis_y + 36, "milliseconds after slow request starts", 10, "#6b7280", "middle"))

    bar_y = 92
    parts.append(text(16, bar_y + 15, "in-flight", 11, "#374151"))
    parts.append(text(16, bar_y + 29, "/slow", 11, "#374151"))
    parts.append(
        f"<rect x='{x(slow_start):.1f}' y='{bar_y}' width='{x(slow_end)-x(slow_start):.1f}' height='24' rx='4' fill='#2563eb' fill-opacity='0.84'/>"
    )
    parts.append(text((x(slow_start) + x(slow_end)) / 2, bar_y + 16, f"completes 200 at {fmt(slow_end)} ms", 11, "#ffffff", "middle", "600"))

    sx = x(sigterm)
    parts.append(line(sx, 66, sx, 220, "#dc2626", 2, "6 4"))
    parts.append(text(sx + 5, 74, f"SIGTERM {fmt(sigterm)} ms", 10, "#dc2626", "start", "600"))

    probe_y = 146
    px = x(probe["ms"])
    probe_label = "connection refused" if probe.get("status") is None else f"HTTP {probe['status']}"
    parts.append(f"<circle cx='{px:.1f}' cy='{probe_y}' r='5' fill='#d97706'/>")
    parts.append(line(px, probe_y + 5, px, probe_y + 24, "#d97706"))
    parts.append(text(16, probe_y + 4, "new /health", 11, "#374151"))
    parts.append(text(px + 8, probe_y + 4, f"{fmt(probe['ms'])} ms: {probe_label}", 10, "#92400e", "start", "600"))

    exit_y = 190
    ex = x(process_exit)
    parts.append(text(16, exit_y + 4, "process", 11, "#374151"))
    parts.append(f"<circle cx='{ex:.1f}' cy='{exit_y}' r='5' fill='#059669'/>")
    parts.append(text(ex - 8, exit_y + 4, f"exit 0 at {fmt(process_exit)} ms", 10, "#047857", "end", "600"))

    bracket_y = 220
    parts.append(line(sx, bracket_y, ex, bracket_y, "#059669", 2))
    parts.append(line(sx, bracket_y - 5, sx, bracket_y + 5, "#059669", 2))
    parts.append(line(ex, bracket_y - 5, ex, bracket_y + 5, "#059669", 2))
    parts.append(text((sx + ex) / 2, bracket_y - 7, f"drain window {fmt(drain)} ms", 10, "#047857", "middle", "700"))

    result = "new traffic rejected while the in-flight request finished before exit 0"
    parts.append(text(16, height - 18, result, 11, "#374151"))
    write_svg(output, width, height, parts)


def performance_chart_mobile(csv_path, meta_path, output):
    rows = []
    with csv_path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append({key: float(value) if key not in ("sample", "http_code", "size_download_bytes") else int(value) for key, value in row.items()})
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    width, height = 280, 430
    left, right, top, bottom = 38, 10, 82, 104
    plot_w = width - left - right
    plot_h = height - top - bottom
    max_value = max(max(row["ttfb_ms"], row["total_ms"]) for row in rows)
    y_max = max(500, math.ceil((max_value * 1.08) / 500) * 500)
    sample_max = len(rows)

    def x(sample):
        return left + (sample - 1) / max(1, sample_max - 1) * plot_w

    def y(ms):
        return top + plot_h - ms / y_max * plot_h

    ttfb = [row["ttfb_ms"] for row in rows]
    p50 = percentile(ttfb, 50)
    p95 = percentile(ttfb, 95)
    parts = [
        text(12, 22, "Measured production baseline", 15, weight="700"),
        text(12, 41, f"{len(rows)} compressed HTTPS GETs, {meta['measurement']['measuredOn']}.", 10.5, "#4b5563"),
        text(12, 56, "Network path included; dashed lines are TTFB percentiles.", 10.5, "#4b5563"),
    ]
    for step in range(6):
        value = y_max * step / 5
        yy = y(value)
        parts.append(line(left, yy, width - right, yy))
        parts.append(text(34, yy + 3, int(value), 9, "#6b7280", "end"))
    parts.append(line(left, top + plot_h, width - right, top + plot_h, "#6b7280"))

    for row in rows:
        parts.append(f"<circle cx='{x(row['sample']):.1f}' cy='{y(row['total_ms']):.1f}' r='1.8' fill='#9ca3af' fill-opacity='0.65'/>")
    for row in rows:
        parts.append(f"<circle cx='{x(row['sample']):.1f}' cy='{y(row['ttfb_ms']):.1f}' r='2.1' fill='#2563eb' fill-opacity='0.84'/>")

    for value, color, label in ((p50, "#059669", "p50"), (p95, "#dc2626", "p95")):
        yy = y(value)
        parts.append(line(left, yy, width - right, yy, color, 1.5, "5 3"))
        parts.append(text(width - right - 2, yy - 4, label, 9, color, "end", "700"))

    for sample in (1, 10, 20, 30, 40):
        xx = x(sample)
        parts.append(line(xx, top + plot_h, xx, top + plot_h + 4, "#6b7280"))
        parts.append(text(xx, top + plot_h + 15, sample, 9, "#6b7280", "middle"))
    parts.append(text(left, top - 7, "ms", 9.5, "#6b7280"))

    legend_y = height - 70
    parts.extend([
        f"<circle cx='15' cy='{legend_y - 4}' r='4' fill='#2563eb' fill-opacity='0.84'/>",
        text(24, legend_y, "TTFB", 10.5),
        f"<circle cx='74' cy='{legend_y - 4}' r='4' fill='#9ca3af' fill-opacity='0.65'/>",
        text(83, legend_y, "full response", 10.5),
        text(14, legend_y + 24, f"TTFB p50 {fmt(p50)} ms", 10.5, "#374151", weight="600"),
        text(14, legend_y + 44, f"p95 {fmt(p95)} ms · max {fmt(max(ttfb))} ms", 10.5, "#374151", weight="600"),
    ])
    write_svg(output, width, height, parts)


def shutdown_chart_mobile(trace_path, output):
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    events = {event["event"]: event for event in trace["timeline"]}
    width, height = 280, 420
    left, right = 48, 10
    plot_w = width - left - right
    x_max = math.ceil((events["process_exited"]["ms"] + 120) / 500) * 500

    def x(ms):
        return left + ms / x_max * plot_w

    slow_start = events["slow_start"]["ms"]
    slow_end = events["slow_client_complete"]["ms"]
    sigterm = events["sigterm_sent"]["ms"]
    probe = events["new_probe_after_sigterm"]
    process_exit = events["process_exited"]["ms"]
    drain = trace["summary"]["drainAfterSigtermMs"]

    parts = [
        text(12, 22, "Measured SIGTERM shutdown trace", 15, weight="700"),
        text(12, 41, f"{shutdown_environment_label(trace)}; one {shutdown_delay_seconds(trace):.1f} s in-flight request.", 10.5, "#4b5563"),
        text(12, 56, "Times are relative to request start.", 10.5, "#4b5563"),
    ]

    axis_y = 246
    for ms in range(0, int(x_max) + 1, 500):
        xx = x(ms)
        parts.append(line(xx, 74, xx, axis_y, "#f3f4f6"))
        parts.append(line(xx, axis_y, xx, axis_y + 4, "#6b7280"))
        parts.append(text(xx, axis_y + 15, ms, 9, "#6b7280", "middle"))
    parts.append(line(left, axis_y, width - right, axis_y, "#6b7280"))
    parts.append(text((left + width - right) / 2, axis_y + 31, "milliseconds", 9.5, "#6b7280", "middle"))

    bar_y = 92
    parts.append(text(8, bar_y + 15, "/slow", 10, "#374151"))
    parts.append(
        f"<rect x='{x(slow_start):.1f}' y='{bar_y}' width='{x(slow_end)-x(slow_start):.1f}' height='24' rx='4' fill='#2563eb' fill-opacity='0.84'/>"
    )
    parts.append(text((x(slow_start) + x(slow_end)) / 2, bar_y + 16, "in-flight request", 10.5, "#ffffff", "middle", "700"))

    sx = x(sigterm)
    parts.append(line(sx, 72, sx, 226, "#dc2626", 2, "6 4"))
    parts.append(text(sx + 4, 80, "SIGTERM", 9.5, "#dc2626", "start", "700"))

    probe_y = 148
    px = x(probe["ms"])
    parts.append(f"<circle cx='{px:.1f}' cy='{probe_y}' r='4.5' fill='#d97706'/>")
    parts.append(line(px, probe_y + 5, px, probe_y + 20, "#d97706"))
    parts.append(text(8, probe_y + 4, "probe", 10, "#374151"))
    parts.append(text(px + 6, probe_y + 4, "refused", 9.5, "#92400e", "start", "700"))

    exit_y = 190
    ex = x(process_exit)
    parts.append(text(8, exit_y + 4, "process", 10, "#374151"))
    parts.append(f"<circle cx='{ex:.1f}' cy='{exit_y}' r='4.5' fill='#059669'/>")
    parts.append(text(ex - 6, exit_y + 4, "exit 0", 9.5, "#047857", "end", "700"))

    bracket_y = 224
    parts.append(line(sx, bracket_y, ex, bracket_y, "#059669", 2))
    parts.append(line(sx, bracket_y - 4, sx, bracket_y + 4, "#059669", 2))
    parts.append(line(ex, bracket_y - 4, ex, bracket_y + 4, "#059669", 2))
    parts.append(text((sx + ex) / 2, bracket_y - 7, "drain window", 9.5, "#047857", "middle", "700"))

    result_y = height - 88
    parts.extend([
        text(14, result_y, f"SIGTERM {fmt(sigterm)} ms · probe refused {fmt(probe['ms'])} ms", 10.5, "#374151", weight="600"),
        text(14, result_y + 22, f"in-flight request completed 200 at {fmt(slow_end)} ms", 10.5, "#374151", weight="600"),
        text(14, result_y + 44, f"process exit 0 at {fmt(process_exit)} ms", 10.5, "#374151", weight="600"),
        text(14, result_y + 66, f"drain window {fmt(drain)} ms", 10.5, "#047857", weight="700"),
    ])
    write_svg(output, width, height, parts)


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, default=root / "evidence", help="directory the measurement inputs are read from")
    parser.add_argument("--write-canonical", action="store_true", help="write the SVGs into the evidence dir itself (maintenance operation)")
    args = parser.parse_args()
    from evidence_compare import compare_with_canonical, default_run_dir

    evidence = args.evidence_dir
    # inputs come from --evidence-dir (canonical by default); the SVG outputs land
    # in a reproduction run dir unless --write-canonical explicitly targets the
    # canonical evidence dir, keeping versioned artifacts untouched on rerenders
    out_dir = args.evidence_dir if args.write_canonical else default_run_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    performance_chart(
        evidence / "performance-baseline-qapractices.csv",
        evidence / "performance-baseline-qapractices.json",
        out_dir / "production-performance-baseline.svg",
    )
    shutdown_chart(
        evidence / "graceful-shutdown-trace.json",
        out_dir / "graceful-shutdown-trace.svg",
    )
    performance_chart_mobile(
        evidence / "performance-baseline-qapractices.csv",
        evidence / "performance-baseline-qapractices.json",
        out_dir / "production-performance-baseline-mobile.svg",
    )
    shutdown_chart_mobile(
        evidence / "graceful-shutdown-trace.json",
        out_dir / "graceful-shutdown-trace-mobile.svg",
    )
    for name in (
        "production-performance-baseline.svg",
        "graceful-shutdown-trace.svg",
        "production-performance-baseline-mobile.svg",
        "graceful-shutdown-trace-mobile.svg",
    ):
        print(f"wrote {out_dir / name}")
    if not args.write_canonical:
        compare_with_canonical(out_dir, [
            "production-performance-baseline.svg",
            "graceful-shutdown-trace.svg",
            "production-performance-baseline-mobile.svg",
            "graceful-shutdown-trace-mobile.svg",
        ])
    else:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")


if __name__ == "__main__":
    main()
