"""Tests for the anti-cheat reference checks (TC-01, TC-02, TC-06, TC-07 of the article)."""

from anticheat_checks import (
    aim_snap_rate,
    bans_missing_evidence,
    behavioral_score,
    flag_rate,
    validate_move,
)
from make_fp_threshold_sweep import COHORT_SIZES, THRESHOLDS, make_dataset, sweep


def test_speed_hack_is_flagged() -> None:
    # TC-01: 1000 units in 1s against a 500 u/s limit
    assert validate_move((0, 0), (1000, 0), 1.0).startswith("flag")


def test_legal_speed_within_jitter_margin_passes() -> None:
    # TC-01 / edge: 520 u/s is above nominal max but inside the 15% jitter margin
    assert validate_move((0, 0), (520, 0), 1.0) == "ok"


def test_zero_dt_never_crashes_and_flags() -> None:
    # A zero-delta report means infinite speed — flag, don't divide by zero
    assert validate_move((0, 0), (1, 0), 0.0).startswith("flag")


def test_aimbot_snap_rate_detected() -> None:
    # TC-02: bot snapping in <50ms on every engagement vs a human spread
    bot = aim_snap_rate([40, 45, 50, 38, 49] * 6)
    human = aim_snap_rate([180, 220, 150, 400, 130] * 6)
    assert bot > 0.9
    assert human < 0.2


def test_ban_without_evidence_is_audited() -> None:
    # TC-07: a ban missing confidence_score or replay_url must surface in audit
    log = [
        {"player_id": 1, "action": "ban", "confidence_score": 0.97, "replay_url": "r/1"},
        {"player_id": 2, "action": "ban", "confidence_score": None, "replay_url": None},
        {"player_id": 3, "action": "flag", "confidence_score": 0.5, "replay_url": None},
    ]
    missing = bans_missing_evidence(log)
    assert [b["player_id"] for b in missing] == [2]


def test_synthetic_dataset_is_deterministic() -> None:
    # TC-06: the labeled dataset must reproduce byte-identically between runs
    assert make_dataset() == make_dataset()
    assert {c: len(s) for c, s in make_dataset().items()} == COHORT_SIZES


def test_auto_ban_threshold_never_flags_skilled() -> None:
    # TC-06/TC-08: at the 0.80 auto-ban threshold the skilled-clean FP rate is 0
    # while ~80% of cheaters are still caught — the safe operating point.
    rows = sweep(make_dataset())
    at_080 = next(r for r in rows if r["threshold"] == 0.80)
    assert at_080["skilled_fp_rate"] == 0.0
    assert at_080["cheater_flag_rate"] >= 0.75


def test_lower_threshold_catches_more_cheaters_but_bans_skilled() -> None:
    # TC-06: the trade-off the article describes — at 0.50 detection rises
    # above 99% but 8% of skilled-clean players get flagged (1 in 12 pros).
    rows = sweep(make_dataset())
    at_050 = next(r for r in rows if r["threshold"] == 0.50)
    assert at_050["cheater_flag_rate"] >= 0.99
    assert 0.0 < at_050["skilled_fp_rate"] <= 0.10


def test_clean_cohort_never_flags_at_any_threshold() -> None:
    # TC-06: legit players never reach the band — FP risk lives in skilled play
    assert all(r["clean_fp_rate"] == 0.0 for r in sweep(make_dataset()))


def test_flag_rate_and_score_edge_values() -> None:
    # oracles the verify can sabotage: boundary at the threshold itself
    assert flag_rate([0.79, 0.8, 0.81], 0.8) == 2 / 3
    assert flag_rate([], 0.5) == 0.0
    assert behavioral_score(0.5, 0.5) == 0.5
