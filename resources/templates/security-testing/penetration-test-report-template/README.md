# Penetration Test Report Template — Companion

Standalone files for the [Penetration Test Report Template: Reproducible Sample](https://qapractices.com/templates/penetration-test-report-template/) on QAPractices.

## Contents

- `pentest-report-template.md` — blank client-facing report with scope, limitations, attack narrative and retest closure.
- `sample-pentest-report.md` — completed fictional Meridian Retail sample using the same structure.
- `evidence/retest-password-reset-seed-42.mp4` — cropped video of the seeded password-reset retest.
- `evidence/retest-password-reset-keyframes-seed-42.webp` — six-frame visual summary of the same run.
- `evidence/retest-password-reset-seed-42.json` — machine-readable manifest with tokens, timestamps, states and artifact hashes.
- `evidence/retest-password-reset-seed-42-timeline.svg` and its `-mobile` variant — state timelines generated directly from the manifest.
- `evidence/download-preview-pdf-en.webp`, `evidence/download-preview-pdf-es.webp` and their `-mobile` variants — previews rendered from the published PDF downloads.
- `evidence/download-previews.json` — provenance manifest for the PDF inputs and preview outputs.
- `tests/capture_retest_closure_evidence.py` — script that recaptures the video, keyframes and manifest.
- `tests/render_retest_evidence_timeline.py` — script that regenerates the timeline from the manifest.
- `tests/test_password_reset_retest_closure.py` — executable Playwright retest for replay, expiry and session invalidation.
- `tests/requirements.txt` — pinned Python test dependencies.

## Run the retest

```bash
pip install -r tests/requirements.txt
python -m playwright install chromium
python -m pytest tests/test_password_reset_retest_closure.py -q
```

The spec runs against `https://qapractices.com` by default. To test a local build or another compatible fixture, set `QAP_BASE_URL`:

```bash
QAP_BASE_URL=http://localhost:4317 python -m pytest tests/test_password_reset_retest_closure.py -q
```

Verified on 2026-12-24 with pytest 8.3.5 and Playwright 1.65.3: `1 passed in 6.31s`.

## Recapture the evidence

```bash
python tests/capture_retest_closure_evidence.py
```

The capture script rewrites the video, keyframes and capture manifest under `evidence/`. Run `python tests/render_retest_evidence_timeline.py` after recapturing to refresh the timeline. When `qa-practices-web` is checked out next to this repository, the capture script also syncs the web copies under `src/assets/`; the PDF previews are regenerated there because the published PDFs are web assets.

## How to use the report files

1. Fill scope and written authorization before writing findings.
2. State limitations explicitly; they define what the report does not mean.
3. Write the attack narrative before polishing individual findings.
4. Keep CVSS vectors accurate and use impact text for business context.
5. Close findings only with observable post-deployment evidence.
6. Redact credentials, tokens and customer data without removing evidence IDs.

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After writing, the script prints a comparison of the fresh run against the canonical evidence (byte equality where the artifact is deterministic, key fields where it is measurement data). Rewriting the canonical evidence is a maintenance operation and requires the explicit `--write-canonical` flag.
