# PII Masking Testing — Runnable Companion

Companion repository for the QAPractices guide
[PII Masking Testing: Practical Techniques](https://qapractices.com/documentation/pii-masking-testing/)
([versión en español](https://qapractices.com/es/documentation/pii-masking-testing/)).

The example verifies a masking pipeline with two controls: a fixture that must trigger detections and a masked export that must stay clean.

## Layout

```text
control-fixture.csv   deliberately leaky positive-control fixture using fake .test values
masked-export.csv     clean fixture with the same schema after masking
test_no_pii.py        Python 3.12 residual PII scan for pytest 9.2.0
github-actions.yml    example CI job; copy the steps into your repository workflow
```

## Run locally

```bash
python -m pip install pytest==9.2.0
python -m pytest test_no_pii.py -q
```

Expected result: both tests pass. The first proves that the scanner can detect the known leaks in the control fixture; the second proves that the masked fixture has no detectable residual values.

Do not point the sample at a production export. Generate a temporary masked export, scan it in an isolated workspace, redact raw values from logs, and delete the workspace after the job.
