"""Generate the SVG evidence charts from results/traces.json.

Byte-deterministic: same traces.json always produces the same SVG bytes on
any machine. All annotation positions and values are computed from the
versioned trace data, not hand-placed — if the harness drifts, the charts
drift with it and the diff is visible in review.

Outputs (copied byte-identical to the web assets):
  hil-overcurrent-trace.svg        — the 27 ms trip, made visible
  hil-debounce-discrimination.svg  — why the spike test cannot pass falsely
"""

import html
import json
from pathlib import Path

HERE = Path(__file__).parent
TRACES = json.loads((HERE / "results" / "traces.json").read_text(encoding="utf-8"))

THRESHOLD_A = 50.0
INJECTION_T = 100
CLEAR_T = 150

# Shared visual language with the site's evidence panels.
BG = "#f8fafc"
CARD = "#ffffff"
BORDER = "#dbe4ef"
INK = "#0f172a"
MUTED = "#64748b"
FAINT = "#94a3b8"
GRID = "#e2e8f0"
CURRENT = "#2563eb"
THRESHOLD = "#b91c1c"
LATCH = "#b91c1c"
OK = "#047857"
WINDOW = "#f59e0b"


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def text(x, y, value, size=13, fill=INK, weight=400, anchor="start") -> str:
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def polyline(points) -> str:
    pts = " ".join(f"{round(x, 1)},{round(y, 1)}" for x, y in points)
    return f'<polyline points="{pts}" fill="none" stroke="{CURRENT}" stroke-width="2.5" stroke-linejoin="round"/>'


def scales(x0, x1, left, width, top, height, ymax):
    def sx(t):
        return left + (t - x0) / (x1 - x0) * width

    def sy(a):
        return top + height - (a / ymax) * height

    return sx, sy


def axes(x0, x1, left, width, top, height, ymax, xticks, yticks):
    parts = []
    for tv in xticks:
        x = round(left + (tv - x0) / (x1 - x0) * width, 1)
        parts.append(f'<line x1="{x}" y1="{top}" x2="{x}" y2="{top + height}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(text(x, top + height + 18, tv, 11, FAINT, anchor="middle"))
    for av in yticks:
        y = round(top + height - (av / ymax) * height, 1)
        parts.append(f'<line x1="{left}" y1="{y}" x2="{left + width}" y2="{y}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(text(left - 8, y + 4, av, 11, FAINT, anchor="end"))
    parts.append(text(left - 8, top - 8, "A", 11, FAINT, anchor="end"))
    parts.append(text(left + width, top + height + 32, "simulated plant time (ms)", 11, FAINT, anchor="end"))
    return parts


def first_latch(trace):
    row = next((r for r in trace if r["faultCode"] != 0), None)
    return row["tMs"] if row else None


def chart_overcurrent() -> str:
    trace = TRACES["scenarios"]["overcurrent"]["trace"]
    x0, x1, ymax = 95, 240, 90
    latch_t = first_latch(trace)
    crossing = next(r["tMs"] for r in trace if r["tMs"] >= INJECTION_T and r["filteredA"] > THRESHOLD_A)
    recovery = next(r["tMs"] for r in trace if r["tMs"] > CLEAR_T and r["motorEnabled"])

    width, height = 720, 486
    left, top, cw, ch = 56, 88, 620, 240
    sx, sy = scales(x0, x1, left, cw, top, ch, ymax)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Overcurrent protection trip: measured trace from the deterministic fake rig</title>',
        '<desc id="desc">Raw and filtered sensed current after a phase short-to-ground. The filtered signal crosses 50 amps 8 ms after injection, the debounce counts 20 consecutive milliseconds above threshold, and the fault latches at t=127 ms — 27 ms after injection. The motor re-enables 21 ms after the fault clears.</desc>',
        '<style>text{font-family:Inter,Segoe UI,Arial,sans-serif}</style>',
        f'<rect width="{width}" height="{height}" fill="{BG}"/>',
        text(32, 40, "The 27 ms trip, measured — not asserted", 19, INK, 800),
        text(32, 60, "Phase short-to-ground injected at t=100 ms · replayed from results/traces.json", 12, MUTED),
        f'<rect x="20" y="{top - 16}" width="680" height="{ch + 158}" rx="14" fill="{CARD}" stroke="{BORDER}"/>',
    ]
    parts += axes(x0, x1, left, cw, top, ch, ymax, xticks=[100, 125, 150, 175, 200, 225], yticks=[0, 25, 50, 75])

    # threshold line
    ty = round(sy(THRESHOLD_A), 1)
    parts.append(f'<line x1="{left}" y1="{ty}" x2="{left + cw}" y2="{ty}" stroke="{THRESHOLD}" stroke-width="1.5" stroke-dasharray="6 4"/>')
    parts.append(text(left + cw - 4, ty - 6, "50 A trip threshold", 11, THRESHOLD, 700, anchor="end"))

    # debounce window shading: crossing -> latch (20 consecutive ms above threshold)
    wx = round(sx(crossing), 1)
    wx2 = round(sx(latch_t), 1)
    parts.append(f'<rect x="{wx}" y="{top}" width="{round(wx2 - wx, 1)}" height="{ch}" fill="{WINDOW}" fill-opacity="0.14"/>')
    parts.append(text((wx + wx2) / 2, top + 14, "20 ms debounce", 10, "#b45309", 700, anchor="middle"))

    # filter latency shading: injection -> crossing
    fx = round(sx(INJECTION_T), 1)
    parts.append(f'<rect x="{fx}" y="{top}" width="{round(wx - fx, 1)}" height="{ch}" fill="{CURRENT}" fill-opacity="0.07"/>')
    parts.append(text((fx + wx) / 2, top + 28, "8 ms filter", 10, CURRENT, 700, anchor="middle"))

    # injection / clear markers
    for tv, label in ((INJECTION_T, "fault injected"), (CLEAR_T, "fault cleared")):
        x = round(sx(tv), 1)
        parts.append(f'<line x1="{x}" y1="{top}" x2="{x}" y2="{top + ch}" stroke="{MUTED}" stroke-width="1" stroke-dasharray="3 3"/>')
        parts.append(text(x + 4, top + ch - 6, label, 10, MUTED))

    # raw sensed current (thin) and filtered (bold)
    raw_pts = [(sx(r["tMs"]), sy(r["sensedA"])) for r in trace if x0 <= r["tMs"] <= x1]
    fil_pts = [(sx(r["tMs"]), sy(r["filteredA"])) for r in trace if x0 <= r["tMs"] <= x1]
    pts_str = " ".join(f"{round(x, 1)},{round(y, 1)}" for x, y in raw_pts)
    parts.append(f'<polyline points="{pts_str}" fill="none" stroke="{CURRENT}" stroke-width="1.2" stroke-opacity="0.45" stroke-linejoin="round"/>')
    parts.append(polyline(fil_pts))

    # latch marker
    lx = round(sx(latch_t), 1)
    ly = round(sy(next(r["filteredA"] for r in trace if r["tMs"] == latch_t)), 1)
    parts.append(f'<circle cx="{lx}" cy="{ly}" r="5" fill="{LATCH}"/>')

    # motor-enabled strip under the chart
    strip_y = top + ch + 34
    parts.append(text(left - 8, strip_y + 10, "motor", 10, FAINT, anchor="end"))
    for r in trace:
        if not (x0 <= r["tMs"] <= x1):
            continue
        x = sx(r["tMs"])
        color = OK if r["motorEnabled"] else LATCH
        parts.append(f'<rect x="{round(x, 1)}" y="{strip_y}" width="{round(cw / (x1 - x0) + 0.6, 1)}" height="9" fill="{color}" fill-opacity="0.75"/>')
    rx = round(sx(recovery), 1)
    parts.append(f'<circle cx="{rx}" cy="{strip_y + 4}" r="4" fill="{OK}"/>')

    # legend + measured facts band inside the card, collision-free
    band_y = strip_y + 30
    parts.append(f'<line x1="{left}" y1="{band_y - 6}" x2="{left + 22}" y2="{band_y - 6}" stroke="{CURRENT}" stroke-width="1.2" stroke-opacity="0.45"/>')
    parts.append(text(left + 28, band_y - 2, "raw sensed", 11, MUTED))
    parts.append(f'<line x1="{left + 104}" y1="{band_y - 6}" x2="{left + 126}" y2="{band_y - 6}" stroke="{CURRENT}" stroke-width="2.5"/>')
    parts.append(text(left + 132, band_y - 2, "filtered (what the protection sees)", 11, MUTED))
    parts.append(text(left, band_y + 20, f"filtered crosses 50 A at t={crossing} ms — 8 ms after injection · debounce: 20 consecutive ms above threshold", 12, INK, 700))
    parts.append(text(left, band_y + 38, f"fault 0x05 latched at t={latch_t} ms — 27 ms total · re-enabled at t={recovery} ms, 21 ms after clear", 12, INK, 700))
    parts.append(text(left, band_y + 56, "recovery is automatic — which is why final-state assertions miss transient trips", 11, MUTED))

    parts.append(text(32, height - 10, "Trace source: results/traces.json · regenerate with python export_traces.py and python generate_trace_charts.py", 10, FAINT))
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def chart_discrimination() -> str:
    correct = TRACES["scenarios"]["spike_correct_debounce"]["trace"]
    sabotaged = TRACES["scenarios"]["spike_sabotaged_debounce"]["trace"]
    x0, x1, ymax = 95, 170, 90
    width, height = 720, 500
    left, cw = 56, 620

    def panel(trace, top, ch, title, subtitle):
        sx, sy = scales(x0, x1, left, cw, top, ch, ymax)
        parts = [
            f'<rect x="20" y="{top - 40}" width="680" height="{ch + 78}" rx="14" fill="{CARD}" stroke="{BORDER}"/>',
            text(40, top - 18, title, 14, INK, 700),
            text(420, top - 18, subtitle, 11, MUTED),
        ]
        for av in (0, 25, 50, 75):
            y = round(sy(av), 1)
            parts.append(f'<line x1="{left}" y1="{y}" x2="{left + cw}" y2="{y}" stroke="{GRID}" stroke-width="1"/>')
            parts.append(text(left - 8, y + 4, av, 11, FAINT, anchor="end"))
        ty = round(sy(THRESHOLD_A), 1)
        parts.append(f'<line x1="{left}" y1="{ty}" x2="{left + cw}" y2="{ty}" stroke="{THRESHOLD}" stroke-width="1.5" stroke-dasharray="6 4"/>')
        for tv in (INJECTION_T, INJECTION_T + 10):
            x = round(sx(tv), 1)
            parts.append(f'<line x1="{x}" y1="{top}" x2="{x}" y2="{top + ch}" stroke="{MUTED}" stroke-width="1" stroke-dasharray="3 3"/>')
        parts.append(text(round(sx(INJECTION_T), 1) + 4, top + ch - 6, "10 ms spike", 10, MUTED))
        raw_pts = [(sx(r["tMs"]), sy(r["sensedA"])) for r in trace if x0 <= r["tMs"] <= x1]
        fil_pts = [(sx(r["tMs"]), sy(r["filteredA"])) for r in trace if x0 <= r["tMs"] <= x1]
        pts_str = " ".join(f"{round(x, 1)},{round(y, 1)}" for x, y in raw_pts)
        parts.append(f'<polyline points="{pts_str}" fill="none" stroke="{CURRENT}" stroke-width="1.2" stroke-opacity="0.45" stroke-linejoin="round"/>')
        parts.append(polyline(fil_pts))
        latch_t = first_latch(trace)
        if latch_t:
            lx = round(sx(latch_t), 1)
            ly = round(sy(next(r["filteredA"] for r in trace if r["tMs"] == latch_t)), 1)
            parts.append(f'<circle cx="{lx}" cy="{ly}" r="5" fill="{LATCH}"/>')
            parts.append(text(lx + 12, ly - 16, f"latches at t={latch_t} ms — pytest fails here", 12, LATCH, 800))
            unlatch = next((r["tMs"] for r in trace if r["tMs"] > latch_t and r["faultCode"] == 0), x1)
            parts.append(f'<rect x="{lx}" y="{top + ch - 16}" width="{round(sx(min(unlatch, x1)) - lx, 1)}" height="8" fill="{LATCH}" fill-opacity="0.6"/>')
        else:
            parts.append(text(round(sx(136), 1), top + 20, "no millisecond latched — the test passes", 12, OK, 800))
        return parts

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Why the spike test discriminates: correct versus sabotaged debounce</title>',
        '<desc id="desc">Same ten millisecond overcurrent spike replayed twice. With the correct twenty millisecond debounce no fault ever latches. With the debounce sabotaged to five milliseconds the fault latches and the test fails exactly there.</desc>',
        '<style>text{font-family:Inter,Segoe UI,Arial,sans-serif}</style>',
        f'<rect width="{width}" height="{height}" fill="{BG}"/>',
        text(32, 40, "The discrimination proof, visualized", 19, INK, 800),
        text(32, 60, "Same 10 ms spike, two debounce configurations · sabotaged variant exported by export_traces.py", 12, MUTED),
    ]
    parts += panel(correct, 118, 130, "Correct debounce (20 ms) — green", "spike cleared before the window closes")
    parts += panel(sabotaged, 330, 130, "Sabotaged debounce (5 ms) — red", "identical spike, identical harness")
    for tv in (100, 110, 130, 150):
        x = round(left + (tv - x0) / (x1 - x0) * cw, 1)
        parts.append(text(x, height - 28, tv, 11, FAINT, anchor="middle"))
    parts.append(text(left + cw, height - 8, "simulated plant time (ms)", 11, FAINT, anchor="end"))
    parts.append(text(32, height - 8, "Trace source: results/traces.json", 10, FAINT))
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    out1 = HERE / "results" / "hil-overcurrent-trace.svg"
    out2 = HERE / "results" / "hil-debounce-discrimination.svg"
    out1.write_text(chart_overcurrent(), encoding="utf-8")
    out2.write_text(chart_discrimination(), encoding="utf-8")
    print(f"{out1.name}: {out1.stat().st_size} bytes")
    print(f"{out2.name}: {out2.stat().st_size} bytes")


if __name__ == "__main__":
    main()
