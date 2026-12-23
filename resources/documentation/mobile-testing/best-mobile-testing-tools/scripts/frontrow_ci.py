#!/usr/bin/env python3
"""Collect and classify public FrontRow GitHub Actions mobile CI runs.

The classifier deliberately separates "the workflow was green/red" from "the
mobile test command actually ran". That distinction is the benchmark input;
workflow status alone counts credential gates and build orchestration defects as
if they were framework results.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
REPO = "majdukovic/frontrow"
WORKFLOWS = {
    "maestro-android": {
        "id": 271962868,
        "path": ".github/workflows/maestro-android.yml",
        "framework": "Maestro",
        "buildStep": "Build release APK",
        "testStep": "Run Maestro suite",
    },
    "browserstack-appium": {
        "id": 272315702,
        "path": ".github/workflows/browserstack.yml",
        "framework": "Appium",
        "buildStep": "Build release APK",
        "testStep": "Run Appium suite via BrowserStack",
    },
}


@dataclass(frozen=True)
class ClassifiedRun:
    workflow: str
    framework: str
    runId: int
    createdAt: str
    workflowConclusion: str
    durationSeconds: int
    buildStepConclusion: str
    testStepConclusion: str
    testStepReached: bool
    classification: str


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def seconds_between(start: str | None, end: str | None) -> int:
    first = parse_time(start)
    last = parse_time(end)
    if first is None or last is None:
        return 0
    return max(0, round((last - first).total_seconds()))


def find_step(job: dict[str, Any], name: str) -> dict[str, Any] | None:
    return next((step for step in job.get("steps", []) if step.get("name") == name), None)


def classify_run(workflow_key: str, run: dict[str, Any], job: dict[str, Any]) -> ClassifiedRun:
    spec = WORKFLOWS[workflow_key]
    build = find_step(job, spec["buildStep"])
    test = find_step(job, spec["testStep"])
    build_conclusion = (build or {}).get("conclusion") or "missing"
    test_conclusion = (test or {}).get("conclusion") or "missing"
    reached = test_conclusion not in {"skipped", "missing"}

    if reached:
        classification = "test-command-ran"
    elif workflow_key == "browserstack-appium" and build_conclusion == "skipped":
        classification = "credential-gate-green-skip"
    elif build_conclusion == "failure":
        classification = "build-gate-failure-before-tests"
    else:
        classification = "not-reached-other"

    return ClassifiedRun(
        workflow=workflow_key,
        framework=spec["framework"],
        runId=int(run["id"]),
        createdAt=run["created_at"],
        workflowConclusion=run.get("conclusion") or "unknown",
        durationSeconds=seconds_between(job.get("started_at"), job.get("completed_at")),
        buildStepConclusion=build_conclusion,
        testStepConclusion=test_conclusion,
        testStepReached=reached,
        classification=classification,
    )


def github_json(url: str, token: str | None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "qa-practices-mobile-ci-collector",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def collect(workflow_key: str, run_count: int, token: str | None, pause_seconds: float = 0.2) -> list[ClassifiedRun]:
    spec = WORKFLOWS[workflow_key]
    base = f"https://api.github.com/repos/{REPO}/actions/workflows/{spec['id']}/runs?per_page={run_count}"
    runs_payload = github_json(base, token)
    rows: list[ClassifiedRun] = []
    for run in runs_payload.get("workflow_runs", [])[:run_count]:
        jobs_payload = github_json(f"https://api.github.com/repos/{REPO}/actions/runs/{run['id']}/jobs", token)
        jobs = jobs_payload.get("jobs", [])
        if jobs:
            rows.append(classify_run(workflow_key, run, jobs[0]))
        time.sleep(pause_seconds)
    return rows


def summarize(rows: list[ClassifiedRun]) -> dict[str, Any]:
    workflows: dict[str, Any] = {}
    for key in sorted({row.workflow for row in rows}):
        group = [row for row in rows if row.workflow == key]
        reached = sum(row.testStepReached for row in group)
        workflows[key] = {
            "framework": group[0].framework,
            "sampledRuns": len(group),
            "firstCreatedAt": min(row.createdAt for row in group),
            "lastCreatedAt": max(row.createdAt for row in group),
            "workflowSuccesses": sum(row.workflowConclusion == "success" for row in group),
            "workflowFailures": sum(row.workflowConclusion == "failure" for row in group),
            "testCommandRuns": reached,
            "testCommandSkipped": len(group) - reached,
            "medianWorkflowSeconds": median([row.durationSeconds for row in group]),
            "classifications": {
                name: sum(row.classification == name for row in group)
                for name in sorted({row.classification for row in group})
            },
        }
    return {"schemaVersion": 1, "repository": REPO, "workflows": workflows}


def median(values: list[int]) -> int | float:
    if not values:
        return 0
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    value = (ordered[middle - 1] + ordered[middle]) / 2
    return int(value) if value.is_integer() else value


def write_outputs(rows: list[ClassifiedRun], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "frontrow-ci-runs.csv"
    json_path = out_dir / "frontrow-ci-summary.json"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(ClassifiedRun.__dataclass_fields__.keys()), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)
    with json_path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(summarize(rows), fh, indent=2, sort_keys=True)
        fh.write("\n")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--out", type=Path, default=DATA_DIR)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    if args.runs < 1 or args.runs > 100:
        print("error: --runs must be between 1 and 100", file=sys.stderr)
        return 2
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    rows: list[ClassifiedRun] = []
    for key in WORKFLOWS:
        rows.extend(collect(key, args.runs, token))
    write_outputs(rows, args.out)
    print(f"wrote {len(rows)} classified runs to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
