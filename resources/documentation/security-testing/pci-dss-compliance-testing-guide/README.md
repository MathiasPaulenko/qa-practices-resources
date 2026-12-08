# PCI DSS Compliance Testing — Runnable Controls Kit

Companion to the [PCI DSS v4.0.1 Compliance Testing Guide](https://qapractices.com/documentation/pci-dss-compliance-testing-guide/) on QAPractices. These are QA pre-flight checks you run before the ASV scan, the penetration test, and the QSA visit. Every run produces dated evidence for the audit folder.

## What's inside

| Control | PCI DSS v4.0.1 req | Script |
|---|---|---|
| PAN sweep: finds Luhn-valid card numbers leaked into logs, responses, and dumps | 3 | `controls/pan_sweep.py` |
| TLS check: negotiated version, weak cipher detection, certificate chain and expiry probe | 4 | `controls/tls_check.py` |
| Segmentation pre-flight: checks whether an out-of-scope segment can reach selected CDE ports | 11.4.5 | `controls/segmentation_check.py` |
| Evidence pack: runs all checks and writes `evidence/evidence-YYYYMMDD.json` | supporting evidence | `runner.py` |

Only the Python standard library is used for the checks themselves, so they can run on a locked-down jump host. `pytest` and `PyYAML` are needed for tests and the config-driven runner.

## Quick start

```bash
pip install -r requirements.txt

# Point the PAN sweep at exported logs or DB dumps
python -m controls.pan_sweep sample_logs/

# Probe a CDE-facing endpoint (replace with your host)
python -m controls.tls_check staging-cde.internal 443

# Run from an out-of-scope segment: every port should be unreachable
python -m controls.segmentation_check cde-app-01.internal
```

The TLS probe validates the certificate chain with the trust store available to Python. If your CDE uses an internal CA, install that CA in the host trust store first; otherwise the check correctly reports certificate validation as a failure.

## Evidence pack

Edit `controls.yaml` with your real targets, then:

```bash
python runner.py --config controls.yaml
```

Output lands in `evidence/evidence-YYYYMMDD.json`: one dated file per run, with per-control pass/fail and details an assessor can sample. Run it the week before each quarterly ASV scan and before the annual assessment.

## Tests

```bash
pytest tests/ -v
```

The suite covers the Luhn validator, PAN detection versus false positives, TLS pass/fail rules (weak protocol, weak cipher, certificate validation, connection failure), and segmentation detection against real localhost ports. No live CDE is needed.

## What this kit does not do

- It does **not** replace the quarterly ASV scan. External scans must come from a PCI SSC Approved Scanning Vendor.
- It does **not** replace the annual penetration test.
- It does **not** satisfy requirement 11.4.5 by itself. The segmentation script is pre-flight evidence only; the formal test needs methodology, coverage, qualified testers, organizational independence, and retesting.
- It does not implement payment-page script inventory or tamper detection for requirements 6.4.3 and 11.6.1. Keep those artifacts in the evidence pack separately.
- It does not audit physical access (requirement 9) or policy artifacts (requirement 12).
