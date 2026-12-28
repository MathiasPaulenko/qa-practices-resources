#!/usr/bin/env python3
"""Render the per-cohort score distribution behind the TC-06 sweep.

Deterministic: the samples come from ``make_dataset()`` (fixed seed), so
re-running produces byte-identical ``score-distribution.svg`` and
``score-distribution-mobile.svg``.

The chart is the "why" of the threshold table: cheater scores cluster on
the right, clean scores stay far left, and the skilled-clean tail reaches
into the 0.45-0.60 band where subtle cheats also live — the collision the
sweep measures.
"""

from __future__ import annotations

import random
from pathlib import Path

from make_fp_threshold_sweep import AUTO_BAN_CANDIDATE, make_dataset

ROOT = Path(__file__).resolve().parent
SVG_DESKTOP = ROOT / "score-distribution.svg"
SVG_MOBILE = ROOT / "score-distribution-mobile.svg"

JITTER_SEED = 20261228
COHORT_LABELS = {"cheater": "Cheaters", "skilled": "Skilled-clean", "clean": "Clean"}
COHORT_COLORS = {"cheater": "#0f6b3f", "skilled": "#b42318", "clean": "#667085"}
COHORT_ORDER = ("cheater", "skilled", "clean")


def _jittered_positions(scores: list[float], rng: random.Random, lane_h: float) -> list[tuple[float, float]]:
    """Each sample as (score, lane_offset) — a rug plot, not a smoothed curve."""
    return [(s, rng.uniform(-lane_h, lane_h)) for s in scores]


def render_svg(dataset: dict[str, list[float]], width: int, height: int, compact: bool) -> str:
    pad_l, pad_r, pad_t, pad_b = (46, 14, 44, 70) if not compact else (38, 10, 40, 118)
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    lane_h = plot_h / (2 * len(COHORT_ORDER)) * 0.72

    def x(score: float) -> float:
        return pad_l + score * plot_w

    def lane_y(index: int) -> float:
        return pad_t + plot_h * (index + 0.5) / len(COHORT_ORDER)

    rng = random.Random(JITTER_SEED)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">',
        '<title id="t">Behavioral score distribution by cohort</title>',
        '<desc id="d">450 labeled samples from the companion dataset. Cheaters '
        "cluster right of 0.60, clean players sit left of 0.25, and the "
        "skilled-clean tail reaches into the 0.45-0.60 band where subtle "
        "cheats overlap — the false-positive risk zone.</desc>",
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
    ]
    title_size = 15 if compact else 17
    parts.append(
        f'<text x="{pad_l}" y="24" font-family="system-ui,sans-serif" '
        f'font-size="{title_size}" font-weight="700" fill="#202939">'
        f"Behavioral score distribution by cohort</text>"
    )

    # flag zone: everything at or above the auto-ban candidate threshold
    zx = x(AUTO_BAN_CANDIDATE)
    parts.append(
        f'<rect x="{zx:.1f}" y="{pad_t}" width="{width - pad_r - zx:.1f}" '
        f'height="{plot_h}" fill="#fef3f2"/>'
    )
    zone_label = "flag zone" if compact else "flag zone (\u22650.60)"
    parts.append(
        f'<text x="{zx + 6:.1f}" y="{pad_t + 14}" font-family="system-ui,sans-serif" '
        f'font-size="10" fill="#b42318">{zone_label}</text>'
    )

    # axis ticks every 0.10 (every 0.20 on mobile)
    step = 0.2 if compact else 0.1
    tick = 0.0
    while tick <= 1.001:
        tx = x(tick)
        parts.append(
            f'<line x1="{tx:.1f}" y1="{pad_t}" x2="{tx:.1f}" y2="{height - pad_b}" '
            f'stroke="#f2f4f7" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{tx:.1f}" y="{height - pad_b + 16}" text-anchor="middle" '
            f'font-family="system-ui,sans-serif" font-size="10" fill="#667085">'
            f"{tick:.1f}</text>"
        )
        tick += step
    parts.append(
        f'<text x="{pad_l + plot_w / 2:.1f}" y="{height - pad_b + 36}" text-anchor="middle" '
        f'font-family="system-ui,sans-serif" font-size="11" fill="#344054">'
        f"behavioral_score (0.6 \u00d7 aim-snap rate + 0.4 \u00d7 headshot rate)</text>"
    )

    # threshold line at the auto-ban candidate
    parts.append(
        f'<line x1="{zx:.1f}" y1="{pad_t}" x2="{zx:.1f}" y2="{height - pad_b}" '
        f'stroke="#b42318" stroke-width="1.5" stroke-dasharray="5,4"/>'
    )

    # one dot per real sample
    radius = 2.6 if not compact else 2.2
    for i, cohort in enumerate(COHORT_ORDER):
        ly = lane_y(i)
        color = COHORT_COLORS[cohort]
        parts.append(
            f'<line x1="{pad_l}" y1="{ly:.1f}" x2="{width - pad_r}" y2="{ly:.1f}" '
            f'stroke="#eaecf0" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{pad_l - 6}" y="{ly + 4:.1f}" text-anchor="end" '
            f'font-family="system-ui,sans-serif" font-size="10" '
            f'fill="{color}" font-weight="600">{cohort}</text>'
        )
        for score, offset in _jittered_positions(dataset[cohort], rng, lane_h):
            parts.append(
                f'<circle cx="{x(score):.1f}" cy="{ly + offset:.1f}" r="{radius}" '
                f'fill="{color}" fill-opacity="0.55"/>'
            )

    # legend: cohorts + sizes
    if compact:
        for i, cohort in enumerate(COHORT_ORDER):
            ly = height - pad_b + 56 + i * 14
            parts.append(f'<rect x="{pad_l}" y="{ly - 9}" width="10" height="10" rx="2" fill="{COHORT_COLORS[cohort]}"/>')
            parts.append(
                f'<text x="{pad_l + 14}" y="{ly}" font-family="system-ui,sans-serif" '
                f'font-size="10" fill="#344054">{COHORT_LABELS[cohort]} — n={len(dataset[cohort])}</text>'
            )
    else:
        ly = height - pad_b + 56
        lx = pad_l
        for cohort in COHORT_ORDER:
            label = f"{COHORT_LABELS[cohort]} — n={len(dataset[cohort])}"
            parts.append(f'<rect x="{lx}" y="{ly - 9}" width="10" height="10" rx="2" fill="{COHORT_COLORS[cohort]}"/>')
            parts.append(
                f'<text x="{lx + 14}" y="{ly}" font-family="system-ui,sans-serif" '
                f'font-size="10" fill="#344054">{label}</text>'
            )
            lx += 14 + len(label) * 5.6 + 22
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    dataset = make_dataset()
    SVG_DESKTOP.write_text(render_svg(dataset, 680, 300, compact=False), encoding="utf-8")
    SVG_MOBILE.write_text(render_svg(dataset, 360, 320, compact=True), encoding="utf-8")
    counts = {c: len(s) for c, s in dataset.items()}
    above = {c: sum(1 for s in samples if s >= AUTO_BAN_CANDIDATE) for c, samples in dataset.items()}
    print(f"samples: {counts} — at or above {AUTO_BAN_CANDIDATE:.2f}: {above}")
    print("generated score-distribution.svg, score-distribution-mobile.svg")


if __name__ == "__main__":
    main()
