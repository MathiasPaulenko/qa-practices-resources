#!/usr/bin/env python3
"""Recreate a pull-request-like diff and measure it with diff-cover."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"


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


def run(command: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise RuntimeError(
            f"command failed: {' '.join(command)}\n{result.stdout}\n{result.stderr}"
        )
    return result


def write_demo_project(work: Path) -> None:
    shutil.copytree(ROOT / "src", work / "src")
    shutil.copytree(ROOT / "suites" / "risk_based", work / "tests")
    (work / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\npythonpath=["src"]\n',
        encoding="utf-8",
        newline="\n",
    )


def add_untested_flash_coupon(work: Path) -> None:
    pricing = work / "src" / "payments" / "pricing.py"
    source = pricing.read_text(encoding="utf-8")
    needle = (
        '    if coupon_code == "WELCOME10":\n'
        "        return round(subtotal_cents * WELCOME_COUPON_RATE)\n"
    )
    replacement = (
        '    if coupon_code == "FLASH15" and subtotal_cents >= 2_000:\n'
        "        return round(subtotal_cents * 0.15)\n"
    ) + needle
    if needle not in source:
        raise RuntimeError("coupon insertion point not found")
    pricing.write_text(source.replace(needle, replacement), encoding="utf-8", newline="\n")


def format_transcript(title: str, command: str, result: subprocess.CompletedProcess[str]) -> str:
    output = (result.stdout + result.stderr).replace("\r\n", "\n").strip()
    return (
        f"{title}\n"
        f"command: {command}\n"
        f"exit code: {result.returncode}\n\n"
        f"{output}\n"
    )


def main() -> None:
    ARTIFACTS.mkdir(exist_ok=True)
    diff_cover = executable("diff-cover")
    with tempfile.TemporaryDirectory() as temp_name:
        work = Path(temp_name)
        write_demo_project(work)
        run(["git", "init", "-q", "-b", "main"], work)
        run(["git", "add", "."], work)
        run(
            [
                "git",
                "-c",
                "user.name=QA Practices",
                "-c",
                "user.email=qa@example.invalid",
                "commit",
                "-qm",
                "baseline",
            ],
            work,
        )
        add_untested_flash_coupon(work)
        flash_diff = run(["git", "diff", "--", "src/payments/pricing.py"], work).stdout

        coverage_xml = work / "coverage.xml"
        run(
            [
                sys.executable,
                "-m",
                "pytest",
                "tests",
                "--cov=payments",
                "--cov-branch",
                f"--cov-report=xml:{coverage_xml}",
                "-q",
            ],
            work,
        )

        line_html = work / "diff-cover-line.html"
        branch_html = work / "diff-cover-branch.html"
        base_command = [
            diff_cover,
            str(coverage_xml),
            "--compare-branch",
            "main",
            "--fail-under",
            "80",
        ]
        line_result = run(base_command, work, check=False)
        branch_command = [
            diff_cover,
            str(coverage_xml),
            "--compare-branch",
            "main",
            "--branch-coverage",
            "--fail-under",
            "80",
        ]
        branch_result = run(branch_command, work, check=False)

        display_line_command = (
            "diff-cover coverage.xml --compare-branch main --fail-under 80"
        )
        display_branch_command = (
            "diff-cover coverage.xml --compare-branch main --branch-coverage --fail-under 80"
        )
        (ARTIFACTS / "diff-cover-line.txt").write_text(
            format_transcript(
                "diff coverage without branch awareness",
                display_line_command,
                line_result,
            ),
            encoding="utf-8",
            newline="\n",
        )
        (ARTIFACTS / "diff-cover-branch.txt").write_text(
            format_transcript(
                "diff coverage with branch awareness",
                display_branch_command,
                branch_result,
            ),
            encoding="utf-8",
            newline="\n",
        )
        (ARTIFACTS / "flash15-diff.txt").write_text(
            flash_diff.replace("\r\n", "\n"),
            encoding="utf-8",
            newline="\n",
        )
        for base, source, artifact_name in [
            (base_command, line_html, "diff-cover-line.html"),
            (branch_command, branch_html, "diff-cover-branch.html"),
        ]:
            html_result = run(
                [*base, "--format", f"html:{source}"],
                work,
                check=False,
            )
            if html_result.returncode != 1:
                raise RuntimeError(
                    f"HTML diff-cover run for {artifact_name} exited {html_result.returncode}"
                )
            if not source.exists():
                raise RuntimeError(f"diff-cover did not write {source.name}")
            shutil.copyfile(source, ARTIFACTS / artifact_name)

    if line_result.returncode == 0 or branch_result.returncode == 0:
        raise RuntimeError("the demo should fail the 80% diff-coverage gate")
    print("diff coverage artifacts written")


if __name__ == "__main__":
    main()
