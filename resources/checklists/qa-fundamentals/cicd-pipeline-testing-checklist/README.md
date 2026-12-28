# CI/CD Pipeline Testing Checklist: Companion

This companion is a small verification kit for the pipeline-control checklist. It does not deploy a real service. It proves two narrower things: the smoke test runs against a controlled local fixture, and the reference GitHub Actions/GitLab CI files keep the static shape of the controls they claim to demonstrate.

Platform enforcement still lives outside YAML. Required reviewers, protected branches, protected variables and protected environments must be checked in the GitHub or GitLab project settings.

## Files

- `workflows/test-and-deploy.yml`: GitHub Actions reference flow with read-only default token, validation, immutable artifact upload, deploy serialization and environment reference.
- `workflows/gitlab-ci.yml`: GitLab CI reference flow with validation, artifact promotion, `resource_group` serialization and environment reference.
- `tools/validate_pipeline_controls.py`: static validator for those control shapes.
- `tests/test_smoke.py`: executable smoke test. Without `SMOKE_BASE_URL` it starts a local fixture; with the variable set it targets that base URL instead.
- `tests/test_validate_pipeline_controls.py`: positive and negative tests for the validator.
- `tools/capture_evidence.py`: regenerates the archived evidence transcripts; aborts without writing if a drill does not produce the expected failure.
- `tests/test_evidence_transcripts.py`: anti-drift tests that re-run the validator sabotages and compare them byte for byte with the archived transcripts.
- `evidence/`: verbatim transcripts of green runs and negative drills, with sha256 hashes in `evidence/manifest.json`.

## Archived evidence

The `evidence/` directory is what the checklist means by archiving the observable result of a drill. Green runs (`pytest-pass.txt`, `validator-github-pass.txt`, `validator-gitlab-pass.txt`) sit next to red runs where a control was sabotaged in a temporary copy: a writable deployment token, a missing concurrency group, a removed `resource_group`, a broken artifact dependency chain and an unhealthy smoke target. Each drill transcript shows the control failing by name while every other control still passes.

Regenerate them with `python tools/capture_evidence.py`. Pytest elapsed time and loopback ports are normalized so identical runs produce identical bytes; everything else is verbatim stdout.

## Run locally

```bash
python -m pip install -r requirements.txt
python -m pytest tests -q
python tools/validate_pipeline_controls.py workflows/test-and-deploy.yml --platform github
python tools/validate_pipeline_controls.py workflows/gitlab-ci.yml --platform gitlab
```

The smoke test uses only local loopback unless you explicitly set `SMOKE_BASE_URL`. It performs read-only GET checks; it does not create orders or mutate remote state.

## Discriminable case

The validator is designed to fail when a control disappears. For example, changing `contents: read` to `contents: write` in the GitHub workflow must fail `token-read-only`, and removing `resource_group` from the GitLab deploy job must fail `serialized-deployment-resource-group`. Those negative paths are covered in `tests/test_validate_pipeline_controls.py`.

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After writing, the script prints a comparison of the fresh run against the canonical evidence (byte equality where the artifact is deterministic, key fields where it is measurement data). Rewriting the canonical evidence is a maintenance operation and requires the explicit `--write-canonical` flag.
