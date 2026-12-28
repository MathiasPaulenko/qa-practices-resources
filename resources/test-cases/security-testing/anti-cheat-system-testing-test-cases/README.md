# Anti-Cheat System Testing — Companion

Reference server-side checks used in the article
[Anti-Cheat System Testing](https://qapractices.com/test-cases/anti-cheat-system-testing-test-cases/):

- `validate_move` — flags position updates faster than the physics model
  allows, with a jitter margin so high-latency players are not flagged.
- `aim_snap_rate` — fraction of aim snaps below a humanly plausible
  threshold (TC-02 metric).
- `bans_missing_evidence` — audit helper mirroring the SQL query in the
  article: every ban needs a confidence score and a replay link (TC-07).
- `behavioral_score` / `flag_rate` — the confidence score and flag-rate
  helpers behind TC-06's statistical layer.

`make_fp_threshold_sweep.py` builds the TC-06 dataset: a synthetic labeled
set (200 cheater, 200 clean, 50 skilled-clean samples) from a fixed seed,
then sweeps the flag threshold and reports detection vs false-positive rate
per cohort. Outputs are deterministic: `fp_threshold_sweep.json` plus the
desktop/mobile SVGs embedded in the article.

`make_score_distribution.py` reuses the same dataset and renders the
per-sample score rug plot (desktop/mobile SVGs) that shows where each
cohort lands relative to the flag zone.

## Run

```bash
pip install -r requirements.txt
python make_fp_threshold_sweep.py   # regenerates JSON + sweep SVGs
python make_score_distribution.py   # regenerates the distribution SVGs
pytest tests/                        # 10 checks, ~0.2s
```

Covered test cases: TC-01 (speed hack), the high-latency edge case,
TC-02 (aimbot snap rate), TC-06 (statistical FP/FN trade-off) and
TC-07 (ban evidence audit).

Sabotage candidates for verification: `test_lower_threshold_catches_more_cheaters_but_bans_skilled`
fails if the skilled-clean distribution changes (the FP trade-off is the
measurable claim); `test_auto_ban_threshold_never_flags_skilled` fails if
the 0.80 safe point stops being safe.
