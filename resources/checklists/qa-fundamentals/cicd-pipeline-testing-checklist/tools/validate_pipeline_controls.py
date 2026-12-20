#!/usr/bin/env python3
"""Static checks for the reference pipeline-control workflows.

The validator proves that the companion YAML keeps the control shape visible.
It does not prove platform enforcement: branch rules, protected environments and
required reviewers still live in the GitHub or GitLab project settings.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class ControlResult:
    control: str
    passed: bool
    evidence: str


def _load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} does not contain a YAML mapping")
    return data


def _jobs(document: dict[str, Any]) -> dict[str, dict[str, Any]]:
    jobs = document.get("jobs")
    if isinstance(jobs, dict):
        return {name: job for name, job in jobs.items() if isinstance(job, dict)}
    return {
        name: job
        for name, job in document.items()
        if isinstance(job, dict) and "stage" in job
    }


def _deploy_job_names(jobs: dict[str, dict[str, Any]]) -> list[str]:
    return [name for name in jobs if "deploy" in name.lower()]


def _steps(job: dict[str, Any]) -> list[dict[str, Any]]:
    steps = job.get("steps", [])
    return [step for step in steps if isinstance(step, dict)]


def _step_uses(job: dict[str, Any], prefix: str) -> list[dict[str, Any]]:
    return [step for step in _steps(job) if str(step.get("uses", "")).startswith(prefix)]


def _script_text(job: dict[str, Any]) -> str:
    chunks: list[str] = []
    for step in _steps(job):
        if "run" in step:
            chunks.append(str(step["run"]))
    script = job.get("script", [])
    if isinstance(script, str):
        chunks.append(script)
    elif isinstance(script, list):
        chunks.extend(str(line) for line in script)
    return "\n".join(chunks)


def _has_build_command(script: str) -> bool:
    build_markers = (
        "npm ci",
        "npm run build",
        "pnpm build",
        "yarn build",
        "docker build",
        "make build",
    )
    return any(marker in script for marker in build_markers)


def _result(control: str, passed: bool, evidence: str) -> ControlResult:
    return ControlResult(control=control, passed=passed, evidence=evidence)


def validate_github(path: Path) -> list[ControlResult]:
    document = _load_yaml(path)
    jobs = _jobs(document)
    deploy_names = _deploy_job_names(jobs)
    deploy_jobs = [jobs[name] for name in deploy_names]
    non_deploy_jobs = [job for name, job in jobs.items() if name not in deploy_names]

    permissions = document.get("permissions")
    token_ok = isinstance(permissions, dict) and permissions.get("contents") == "read"
    results = [
        _result(
            "token-read-only",
            token_ok,
            "top-level permissions set contents: read" if token_ok else "top-level permissions do not pin contents to read",
        )
    ]

    concurrency_ok = any(isinstance(job.get("concurrency"), dict) and job["concurrency"].get("group") for job in deploy_jobs)
    results.append(
        _result(
            "deployment-concurrency",
            concurrency_ok,
            "deploy job declares a concurrency group" if concurrency_ok else "deploy job has no concurrency group",
        )
    )

    upload_steps = []
    for job in non_deploy_jobs:
        upload_steps.extend(_step_uses(job, "actions/upload-artifact@"))
    immutable_upload = any("github.sha" in str(step.get("with", {}).get("name", "")) for step in upload_steps)
    artifact_ok = bool(upload_steps) and immutable_upload
    results.append(
        _result(
            "artifact-built-once",
            artifact_ok,
            "an immutable commit-named artifact is uploaded before deploy" if artifact_ok else "no immutable commit-named artifact upload found",
        )
    )

    download_ok = any(_step_uses(job, "actions/download-artifact@") for job in deploy_jobs)
    deploy_builds = any(_has_build_command(_script_text(job)) for job in deploy_jobs)
    promote_ok = download_ok and not deploy_builds
    results.append(
        _result(
            "artifact-promoted-not-rebuilt",
            promote_ok,
            "deploy downloads the artifact and does not rebuild it" if promote_ok else "deploy does not cleanly promote the prebuilt artifact",
        )
    )

    environment_ok = any(bool(job.get("environment")) for job in deploy_jobs)
    results.append(
        _result(
            "deployment-environment-declared",
            environment_ok,
            "deploy job references a GitHub environment" if environment_ok else "deploy job does not reference a GitHub environment",
        )
    )
    return results


def validate_gitlab(path: Path) -> list[ControlResult]:
    document = _load_yaml(path)
    jobs = _jobs(document)
    deploy_names = _deploy_job_names(jobs)
    deploy_jobs = [jobs[name] for name in deploy_names]

    resource_ok = any(bool(job.get("resource_group")) for job in deploy_jobs)
    results = [
        _result(
            "serialized-deployment-resource-group",
            resource_ok,
            "deploy job declares resource_group" if resource_ok else "deploy job has no resource_group",
        )
    ]

    artifact_producers = {
        name
        for name, job in jobs.items()
        if name not in deploy_names and isinstance(job.get("artifacts"), dict) and job["artifacts"].get("paths")
    }
    artifact_ok = bool(artifact_producers)
    results.append(
        _result(
            "artifact-built-once",
            artifact_ok,
            "a pre-deploy job publishes artifact paths" if artifact_ok else "no pre-deploy artifact paths found",
        )
    )

    promotion_ok = False
    for job in deploy_jobs:
        dependencies = job.get("dependencies", [])
        needs = job.get("needs", [])
        refs = set(dependencies if isinstance(dependencies, list) else [])

        def add_need_reference(item: Any) -> None:
            if isinstance(item, str):
                refs.add(item)
            elif isinstance(item, dict) and isinstance(item.get("job"), str):
                refs.add(item["job"])

        if isinstance(needs, list):
            for item in needs:
                add_need_reference(item)
        else:
            add_need_reference(needs)
        if artifact_producers.intersection(refs):
            promotion_ok = True
    deploy_builds = any(_has_build_command(_script_text(job)) for job in deploy_jobs)
    promotion_ok = promotion_ok and not deploy_builds
    results.append(
        _result(
            "artifact-promoted-not-rebuilt",
            promotion_ok,
            "deploy depends on the artifact producer and does not rebuild" if promotion_ok else "deploy does not cleanly consume the prebuilt artifact",
        )
    )

    environment_ok = any(bool(job.get("environment")) for job in deploy_jobs)
    results.append(
        _result(
            "deployment-environment-declared",
            environment_ok,
            "deploy job references a GitLab environment" if environment_ok else "deploy job does not reference a GitLab environment",
        )
    )

    version_ok = any("pipeline-version.txt" in _script_text(job) for job in deploy_jobs)
    results.append(
        _result(
            "deploy-version-visible",
            version_ok,
            "deploy script reads the promoted artifact version" if version_ok else "deploy script does not expose the artifact version",
        )
    )
    return results


def validate_file(path: Path, platform: str) -> list[ControlResult]:
    if platform == "github":
        return validate_github(path)
    if platform == "gitlab":
        return validate_gitlab(path)
    raise ValueError(f"unsupported platform: {platform}")


def render(results: list[ControlResult], label: str) -> str:
    passed = sum(result.passed for result in results)
    lines = [f"{label}: {passed}/{len(results)} controls passed"]
    for result in results:
        status = "PASS" if result.passed else "FAIL"
        lines.append(f"{status} {result.control} - {result.evidence}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workflow", type=Path)
    parser.add_argument("--platform", choices=("github", "gitlab"), required=True)
    args = parser.parse_args(argv)

    results = validate_file(args.workflow, args.platform)
    label = "GitHub Actions workflow" if args.platform == "github" else "GitLab CI workflow"
    print(render(results, label))
    return 0 if all(result.passed for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
