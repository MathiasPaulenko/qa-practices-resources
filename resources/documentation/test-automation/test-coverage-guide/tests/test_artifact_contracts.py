from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
BOUNDARY_MUTANT = "payments.pricing.x_member_discount_cents__mutmut_3"


def read_csv(name: str) -> dict[str, dict[str, str]]:
    with (ARTIFACTS / name).open(newline="", encoding="utf-8") as handle:
        return {row["suite"]: row for row in csv.DictReader(handle)}


def test_coverage_metrics_show_the_statement_branch_gap() -> None:
    rows = read_csv("coverage-metrics.csv")

    assert rows["happy_path"]["statement_coverage_pct"] == "70.7"
    assert rows["happy_path"]["branch_coverage_pct"] == "33.3"
    assert rows["happy_path"]["missing_lines"] != "none"

    for suite in ["no_assertions", "branch_complete", "risk_based"]:
        assert rows[suite]["statement_coverage_pct"] == "100.0"
        assert rows[suite]["branch_coverage_pct"] == "100.0"


def test_mutation_scores_separate_execution_from_verification() -> None:
    rows = read_csv("mutation-results.csv")

    assert rows["no_assertions"]["mutation_score_pct"] == "31.6"
    assert rows["branch_complete"]["mutation_score_pct"] == "83.5"
    assert rows["risk_based"]["mutation_score_pct"] == "93.7"

    scores = [float(rows[suite]["mutation_score_pct"]) for suite in rows]
    assert scores == sorted(scores)


def test_boundary_mutant_survives_branch_complete_but_not_risk_based() -> None:
    branch_survivors = (ARTIFACTS / "mutation-survivors-branch_complete.txt").read_text(
        encoding="utf-8"
    )
    risk_survivors = (ARTIFACTS / "mutation-survivors-risk_based.txt").read_text(
        encoding="utf-8"
    )
    boundary_diff = (ARTIFACTS / "boundary-mutant.txt").read_text(encoding="utf-8")

    assert BOUNDARY_MUTANT in branch_survivors
    assert BOUNDARY_MUTANT not in risk_survivors
    assert "subtotal_cents >= MEMBER_DISCOUNT_THRESHOLD_CENTS" in boundary_diff
    assert "subtotal_cents > MEMBER_DISCOUNT_THRESHOLD_CENTS" in boundary_diff


def test_branch_aware_diff_coverage_exposes_the_untested_branch() -> None:
    line_report = (ARTIFACTS / "diff-cover-line.txt").read_text(encoding="utf-8")
    branch_report = (ARTIFACTS / "diff-cover-branch.txt").read_text(encoding="utf-8")

    assert "Coverage: 50%" in line_report
    assert "Missing lines 29" in line_report
    assert "Coverage: 0%" in branch_report
    assert "Missing lines 28-29" in branch_report
    assert "exit code: 1" in line_report
    assert "exit code: 1" in branch_report


def test_flash15_patch_is_versioned_with_the_diff_gate_output() -> None:
    patch = (ARTIFACTS / "flash15-diff.txt").read_text(encoding="utf-8")

    assert '+    if coupon_code == "FLASH15" and subtotal_cents >= 2_000:' in patch
    assert '+        return round(subtotal_cents * 0.15)' in patch


def test_diff_cover_html_reports_keep_the_line_branch_contrast() -> None:
    line_html = (ARTIFACTS / "diff-cover-line.html").read_text(encoding="utf-8")
    branch_html = (ARTIFACTS / "diff-cover-branch.html").read_text(encoding="utf-8")

    assert "50.0%" in line_html
    assert "<td>29</td>" in line_html
    assert "0.0%" in branch_html
    assert "<td>28-29</td>" in branch_html
    assert "FLASH15" in line_html
    assert "FLASH15" in branch_html


def test_chart_artifacts_exist_and_cite_their_sources() -> None:
    desktop = (ARTIFACTS / "coverage-signals.svg").read_text(encoding="utf-8")
    mobile = (ARTIFACTS / "coverage-signals-mobile.svg").read_text(encoding="utf-8")

    assert "coverage-metrics.csv" in desktop
    assert "mutation-results.csv" in desktop
    assert "versioned CSV" in mobile
    assert 'width="760"' in desktop or "width='760'" in desktop
    assert 'width="230"' in mobile or "width='230'" in mobile
    assert 'height="645"' in mobile or "height='645'" in mobile
    assert "31.6%" in desktop
    assert "93.7%" in desktop
