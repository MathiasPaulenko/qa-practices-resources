#!/usr/bin/env python3
"""Run mutmut against the three full-coverage suites and normalize the results."""

from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
SUITES = ["no_assertions", "branch_complete", "risk_based"]
BOUNDARY_MUTANT = "payments.pricing.x_member_discount_cents__mutmut_3"


def executable(name: str) -> str:
    local_dir = Path(sys.executable).resolve().parent
    candidates = [local_dir / f"{name}.exe", local_dir / name]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(f"{name} executable not found; install requirements.txt first")


def run_command(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "mutation measurement failed\n"
            f"command: {' '.join(command)}\n{result.stdout[-4000:]}\n{result.stderr[-4000:]}"
        )
    return result


def write_project(temp_dir: Path, suite: str) -> None:
    shutil.copytree(ROOT / "src", temp_dir / "src")
    shutil.copytree(ROOT / "suites" / suite, temp_dir / "tests")
    (temp_dir / "pyproject.toml").write_text(
        "\n".join(
            [
                "[tool.pytest.ini_options]",
                'pythonpath = ["src"]',
                "",
                "[tool.mutmut]",
                'source_paths = ["src/"]',
                'pytest_add_cli_args_test_selection = ["tests/"]',
                'mutants_dir = ".mutmut-cache"',
                "",
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )


def survivor_names(output: str) -> list[str]:
    return sorted(set(re.findall(r"(payments\.pricing\.[A-Za-z0-9_]+):\s+survived", output)))


def measure_suite(mutmut: str, suite: str) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as temp_name:
        temp_dir = Path(temp_name)
        write_project(temp_dir, suite)
        run_command([mutmut, "run", "--max-children", "2"], temp_dir)
        run_command([mutmut, "export-cicd-stats"], temp_dir)
        stats_path = temp_dir / ".mutmut-cache" / "mutmut-cicd-stats.json"
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        results = run_command([mutmut, "results"], temp_dir).stdout
        survivors = survivor_names(results)
        show_boundary = ""
        if suite == "branch_complete":
            show_boundary = run_command([mutmut, "show", BOUNDARY_MUTANT], temp_dir).stdout
        return {
            "suite": suite,
            "stats": stats,
            "survivors": survivors,
            "boundary_diff": show_boundary.replace("\\", "/"),
        }


def score(stats: dict[str, int]) -> float:
    return stats["killed"] / stats["total"] * 100


def main() -> None:
    ARTIFACTS.mkdir(exist_ok=True)
    mutmut = executable("mutmut")
    measurements = [measure_suite(mutmut, suite) for suite in SUITES]

    branch_survivors = set(measurements[1]["survivors"])
    risk_survivors = set(measurements[2]["survivors"])
    if BOUNDARY_MUTANT not in branch_survivors:
        raise RuntimeError("the boundary mutant no longer survives branch_complete")
    if BOUNDARY_MUTANT in risk_survivors:
        raise RuntimeError("the boundary mutant should be killed by risk_based")

    rows = []
    for measurement in measurements:
        stats = measurement["stats"]
        rows.append(
            {
                "suite": measurement["suite"],
                "killed": str(stats["killed"]),
                "survived": str(stats["survived"]),
                "total": str(stats["total"]),
                "mutation_score_pct": f"{score(stats):.1f}",
                "survivor_names": ";".join(measurement["survivors"]),
            }
        )
        survivors_text = "\n".join(
            [f"suite: {measurement['suite']}", "surviving mutants:"]
            + [f"- {name}" for name in measurement["survivors"]]
            + [""]
        )
        (ARTIFACTS / f"mutation-survivors-{measurement['suite']}.txt").write_text(
            survivors_text,
            encoding="utf-8",
            newline="\n",
        )

    with (ARTIFACTS / "mutation-results.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    boundary_text = measurements[1]["boundary_diff"].strip() + "\n"
    (ARTIFACTS / "boundary-mutant.txt").write_text(
        boundary_text,
        encoding="utf-8",
        newline="\n",
    )

    summary_lines = ["suite,killed,survived,total,mutation_score_pct"]
    for row in rows:
        summary_lines.append(
            f"{row['suite']},{row['killed']},{row['survived']},{row['total']},{row['mutation_score_pct']}"
        )
    summary_lines.extend(
        [
            "",
            "boundary mutant:",
            BOUNDARY_MUTANT,
            "change: subtotal_cents >= MEMBER_DISCOUNT_THRESHOLD_CENTS becomes >",
            "branch_complete result: survived",
            "risk_based result: killed",
            "",
        ]
    )
    (ARTIFACTS / "mutation-summary.txt").write_text(
        "\n".join(summary_lines),
        encoding="utf-8",
        newline="\n",
    )
    print(f"mutation artifacts written for {len(rows)} suites")


if __name__ == "__main__":
    main()
