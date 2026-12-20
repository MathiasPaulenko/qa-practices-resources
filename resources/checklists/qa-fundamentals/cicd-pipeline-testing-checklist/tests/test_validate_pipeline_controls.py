import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from validate_pipeline_controls import validate_file  # noqa: E402


ROOT = Path(__file__).resolve().parents[1]


def test_reference_github_workflow_passes_controls():
    results = validate_file(ROOT / "workflows" / "test-and-deploy.yml", "github")

    assert all(result.passed for result in results)


def test_reference_gitlab_workflow_passes_controls():
    results = validate_file(ROOT / "workflows" / "gitlab-ci.yml", "gitlab")

    assert all(result.passed for result in results)


def test_github_validator_rejects_writable_default_token(tmp_path):
    source = (ROOT / "workflows" / "test-and-deploy.yml").read_text(encoding="utf-8")
    mutated = tmp_path / "writable-token.yml"
    mutated.write_text(source.replace("contents: read", "contents: write"), encoding="utf-8")

    results = validate_file(mutated, "github")

    token_result = next(result for result in results if result.control == "token-read-only")
    assert not token_result.passed


def test_gitlab_validator_rejects_unserialized_deploy(tmp_path):
    source = (ROOT / "workflows" / "gitlab-ci.yml").read_text(encoding="utf-8")
    mutated = tmp_path / "unserialized-deploy.yml"
    mutated.write_text(source.replace("  resource_group: companion-staging-deploy\n", ""), encoding="utf-8")

    results = validate_file(mutated, "gitlab")

    resource_result = next(result for result in results if result.control == "serialized-deployment-resource-group")
    assert not resource_result.passed


def test_gitlab_validator_accepts_needs_job_reference(tmp_path):
    source = (ROOT / "workflows" / "gitlab-ci.yml").read_text(encoding="utf-8")
    mutated = tmp_path / "needs-job-reference.yml"
    mutated.write_text(
        source.replace(
            "  dependencies:\n    - package\n",
            "  needs:\n    - job: package\n      artifacts: true\n",
        ),
        encoding="utf-8",
    )

    results = validate_file(mutated, "gitlab")

    promotion_result = next(result for result in results if result.control == "artifact-promoted-not-rebuilt")
    assert promotion_result.passed
