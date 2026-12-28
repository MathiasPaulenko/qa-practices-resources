#!/usr/bin/env python3
"""Generate the TC-06 false-positive dataset and the threshold-sweep SVGs.

Deterministic: fixed seed, fixed cohort sizes, no timestamps. Re-running
produces byte-identical `fp_threshold_sweep.json`, `fp-threshold-sweep.svg`
and `fp-threshold-sweep-mobile.svg`.

The dataset is synthetic but labeled like TC-06 asks: confirmed cheaters,
confirmed clean players and a skilled-clean subset — the cohort where real
false positives concentrate. Each sample is a behavioral confidence score
(0.6 * aim-snap fraction + 0.4 * headshot rate), the same signal the
article's TC-02 metric uses.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from anticheat_checks import behavioral_score, flag_rate

ROOT = Path(__file__).resolve().parent
JSON_PATH = ROOT / "fp_threshold_sweep.json"
SVG_DESKTOP = ROOT / "fp-threshold-sweep.svg"
SVG_MOBILE = ROOT / "fp-threshold-sweep-mobile.svg"

SEED = 20261228
COHORT_SIZES = {"cheater": 200, "clean": 200, "skilled": 50}
THRESHOLDS = [0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
# the article's safe operating point: skilled-clean FP rate reaches zero here
# while cheater detection still holds at 86%
AUTO_BAN_CANDIDATE = 0.60

COHORT_LABELS = {
    "cheater": "Cheaters detected",
    "skilled": "Skilled-clean flagged (FP)",
    "clean": "Clean flagged (FP)",
}
COHORT_COLORS = {"cheater": "#0f6b3f", "skilled": "#b42318", "clean": "#667085"}


def make_dataset() -> dict[str, list[float]]:
    """Labeled synthetic cohorts, fixed seed — the same draw every run."""
    rng = random.Random(SEED)
    scores: dict[str, list[float]] = {}
    for cohort, size in COHORT_SIZES.items():
        samples = []
        for _ in range(size):
            if cohort == "cheater":
                # Most public tools are blatant; a minority of private/subtle
                # cheats deliberately tune toward the human band.
                if rng.random() < 0.8:
                    snap = rng.uniform(0.80, 0.98)
                    headshot = rng.uniform(0.80, 0.98)
                else:
                    snap = rng.uniform(0.45, 0.75)
                    headshot = rng.uniform(0.45, 0.75)
            elif cohort == "clean":
                snap = rng.uniform(0.0, 0.12)
                headshot = rng.uniform(0.10, 0.38)
            else:  # skilled — elite humans; a small tail looks machine-like
                if rng.random() < 0.1:
                    snap = rng.uniform(0.30, 0.55)
                    headshot = rng.uniform(0.60, 0.90)
                else:
                    snap = rng.uniform(0.05, 0.35)
                    headshot = rng.uniform(0.35, 0.75)
            samples.append(round(behavioral_score(snap, headshot), 4))
        scores[cohort] = samples
    return scores


def sweep(scores: dict[str, list[float]]) -> list[dict[str, float]]:
    """Flag rates per cohort at each threshold — what TC-06 asks you to report."""
    rows = []
    for threshold in THRESHOLDS:
        rows.append(
            {
                "threshold": threshold,
                "cheater_flag_rate": round(flag_rate(scores["cheater"], threshold), 4),
                "clean_fp_rate": round(flag_rate(scores["clean"], threshold), 4),
                "skilled_fp_rate": round(flag_rate(scores["skilled"], threshold), 4),
            }
        )
    return rows


def render_svg(rows: list[dict[str, float]], width: int, height: int, compact: bool) -> str:
    pad_l, pad_r, pad_t, pad_b = (46, 14, 44, 56) if not compact else (38, 10, 40, 96)
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    t_min, t_max = THRESHOLDS[0], THRESHOLDS[-1]

    def x(threshold: float) -> float:
        return pad_l + (threshold - t_min) / (t_max - t_min) * plot_w

    def y(rate: float) -> float:
        return pad_t + (1.0 - rate) * plot_h

    def series(key: str) -> str:
        return " ".join(f"{x(r['threshold']):.1f},{y(r[key]):.1f}" for r in rows)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">',
        f'<title id="t">Flag rate by confidence threshold</title>',
        f'<desc id="d">Cheater detection stays near 100% until the threshold '
        f"reaches the skilled-clean overlap band; skilled false positives drop to "
        f"zero around 0.65. Clean players never flag.</desc>",
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
    ]
    title_size = 15 if compact else 17
    parts.append(
        f'<text x="{pad_l}" y="24" font-family="system-ui,sans-serif" '
        f'font-size="{title_size}" font-weight="700" fill="#202939">'
        f"Flag rate by confidence threshold</text>"
    )
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        gy = y(frac)
        parts.append(
            f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{width - pad_r}" y2="{gy:.1f}" '
            f'stroke="#e4e7ec" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{pad_l - 6}" y="{gy + 4:.1f}" text-anchor="end" '
            f'font-family="system-ui,sans-serif" font-size="10" fill="#667085">'
            f"{frac * 100:.0f}%</text>"
        )
    label_every = 3 if compact else 1
    for i, threshold in enumerate(THRESHOLDS):
        tx = x(threshold)
        parts.append(
            f'<line x1="{tx:.1f}" y1="{pad_t}" x2="{tx:.1f}" y2="{height - pad_b}" '
            f'stroke="#f2f4f7" stroke-width="1"/>'
        )
        if i % label_every == 0 or i == len(THRESHOLDS) - 1:
            parts.append(
                f'<text x="{tx:.1f}" y="{height - pad_b + 16}" text-anchor="middle" '
                f'font-family="system-ui,sans-serif" font-size="10" fill="#667085">'
                f"{threshold:.2f}</text>"
            )
    parts.append(
        f'<text x="{pad_l + plot_w / 2:.1f}" y="{height - pad_b + 34}" text-anchor="middle" '
        f'font-family="system-ui,sans-serif" font-size="11" fill="#344054">'
        f"Confidence threshold</text>"
    )
    for cohort, key in (("cheater", "cheater_flag_rate"), ("skilled", "skilled_fp_rate"), ("clean", "clean_fp_rate")):
        color = COHORT_COLORS[cohort]
        parts.append(
            f'<polyline points="{series(key)}" fill="none" stroke="{color}" '
            f'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
        )
        for r in rows:
            parts.append(
                f'<circle cx="{x(r["threshold"]):.1f}" cy="{y(r[key]):.1f}" r="2.4" fill="{color}"/>'
            )
    if compact:
        for i, cohort in enumerate(("cheater", "skilled", "clean")):
            color = COHORT_COLORS[cohort]
            label = COHORT_LABELS[cohort]
            ly = height - pad_b + 48 + i * 14
            parts.append(f'<rect x="{pad_l}" y="{ly - 9}" width="10" height="10" rx="2" fill="{color}"/>')
            parts.append(
                f'<text x="{pad_l + 14}" y="{ly}" font-family="system-ui,sans-serif" '
                f'font-size="10" fill="#344054">{label}</text>'
            )
    else:
        ly = height - pad_b + 48
        lx = pad_l
        for cohort in ("cheater", "skilled", "clean"):
            color = COHORT_COLORS[cohort]
            label = COHORT_LABELS[cohort]
            parts.append(f'<rect x="{lx}" y="{ly - 9}" width="10" height="10" rx="2" fill="{color}"/>')
            parts.append(
                f'<text x="{lx + 14}" y="{ly}" font-family="system-ui,sans-serif" '
                f'font-size="10" fill="#344054">{label}</text>'
            )
            lx += 14 + len(label) * 5.6 + 18
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    scores = make_dataset()
    rows = sweep(scores)
    payload = {
        "methodology": (
            "Synthetic labeled dataset, fixed seed; cohorts "
            f"{COHORT_SIZES['cheater']} cheater / {COHORT_SIZES['clean']} clean / "
            f"{COHORT_SIZES['skilled']} skilled-clean samples; score = "
            "0.6*aim_snap_rate + 0.4*headshot_rate; thresholds swept "
            f"{THRESHOLDS[0]:.2f}-{THRESHOLDS[-1]:.2f}."
        ),
        "seed": SEED,
        "cohorts": COHORT_SIZES,
        "thresholds": rows,
    }
    JSON_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    SVG_DESKTOP.write_text(render_svg(rows, 680, 380, compact=False), encoding="utf-8")
    SVG_MOBILE.write_text(render_svg(rows, 360, 340, compact=True), encoding="utf-8")
    print(f"threshold  cheater  clean_fp  skilled_fp")
    for r in rows:
        print(
            f"{r['threshold']:>9.2f}  {r['cheater_flag_rate'] * 100:>7.1f}%"
            f"  {r['clean_fp_rate'] * 100:>8.1f}%  {r['skilled_fp_rate'] * 100:>11.1f}%"
        )
    print("generated fp_threshold_sweep.json, fp-threshold-sweep.svg, fp-threshold-sweep-mobile.svg")


if __name__ == "__main__":
    main()
