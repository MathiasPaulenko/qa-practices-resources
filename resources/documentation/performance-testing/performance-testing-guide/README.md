# Performance Testing Services: Vendor Evidence Companion

This companion supports the QA Practices guide on choosing performance testing services. It replaces the old k6 script companion: the guide no longer teaches how to write a load test; it compares what providers publicly prove before a buyer talks to sales.

## What is inside

- `vendor-evidence-scan.csv` — snapshot of 13 providers visible to Spanish-speaking buyers, verified on 2026-12-27.
- `vendor-evidence-excerpts.csv` — exact public excerpts behind the strongest buying signals, with source URL, language, capture file and verification date.
- `vendor-scorecard.csv` — weighted evaluation criteria and the security/privacy gate for comparing written proposals.
- `validate_vendor_dataset.py` — schema and evidence-quality validator.
- `test_vendor_dataset.py` — negative-control tests for the validator.
- `capture_vendor_evidence.py` — optional Playwright capture script used to refresh the public evidence snapshots.
- `verify_vendor_excerpts_live.py` — optional live checker that verifies every excerpt against the currently rendered public pages.
- `generate_vendor_heatmap.py` — deterministic generator for the desktop and mobile SVG heatmaps.
- `generate_vendor_evidence_summary.py` — deterministic generator for the aggregate public-evidence gap charts.
- `vendor-evidence-heatmap.svg` / `vendor-evidence-heatmap-mobile.svg` — generated provider-by-provider visualizations.
- `vendor-evidence-summary.svg` / `vendor-evidence-summary-mobile.svg` — generated aggregate visualizations.
- `captures/*.webp` — cropped public-page evidence snapshots referenced by the excerpt dataset.
- `tests/broken-vendor-evidence-scan.csv` and `tests/broken-vendor-evidence-excerpts.csv` — intentionally invalid fixtures used as negative controls.

## Methodology

A cell means only what the cited public page showed on the verification date:

- `yes`: the page explicitly publishes the evidence category.
- `partial`: the page gives an indirect or incomplete signal.
- `no`: the evidence was not found on the public page.

`no` does **not** mean the provider lacks the capability. It means a buyer cannot verify it before the first sales call. The scan is not a ranking, includes no paid placement and does not claim to exhaust the market.

Rows in `vendor-evidence-excerpts.csv` are narrower than the scan: they preserve the exact wording that supports a high-value signal, such as a public price, delivery window, reusable-script promise, accreditation or before/after measurement. The captures are cropped evidence snapshots, not independent proof; the source URL remains the primary artifact. Mobile derivatives are narrower crops of the same capture for readable embedding and do not add separate claims.

## Run the checks

```bash
python validate_vendor_dataset.py
python test_vendor_dataset.py
python generate_vendor_heatmap.py
python generate_vendor_evidence_summary.py
```

Expected output:

```text
OK vendor-evidence-scan.csv: dataset schema, enums, dates, URLs and evidence notes are valid
OK vendor-evidence-excerpts.csv: exact excerpts, source URLs, captures and dates are valid
....
----------------------------------------------------------------------
Ran 4 tests in <time>s

OK
generated vendor-evidence-heatmap.svg and vendor-evidence-heatmap-mobile.svg
generated vendor-evidence-summary.svg and vendor-evidence-summary-mobile.svg
```

The exact test duration is machine-dependent. The SVG output is deterministic: rerunning the generator without changing the CSV should not change the files.

Optional live verification, requiring network access and Playwright:

```bash
python verify_vendor_excerpts_live.py
```

A passing run ends with `checked 15 excerpts across 7 public pages` and exit code 0. A missing excerpt means the public page changed or the dataset needs a refresh.

## Discriminable negative control

The broken scan fixture contains an insecure URL, a malformed evidence URL, a future verification date, invalid enum values, duplicate vendors and thin evidence notes. The broken excerpt fixture adds invalid categories, bad source URLs, missing captures, weak explanations and duplicate excerpts. `test_vendor_dataset.py` must reject both. If a future edit weakens the validator until either broken fixture passes, the test suite fails; that is the behavior the verifier can sabotage.

## Updating the scan

1. Reopen every cited service page.
2. Update only claims visible in public copy; do not use sales calls or private PDFs as public evidence.
3. Change `verified_on` for every row reviewed in the new pass.
4. Refresh exact excerpts and captures only when the underlying public page visibly supports them.
5. Run the validator, tests, live excerpt checker and both SVG generators.
6. Copy the regenerated SVGs and selected captures into the website asset folder used by the guide.
