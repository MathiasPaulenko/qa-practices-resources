# XSS Testing Guide — Companion Scripts and Payloads

> Companion resource for [XSS Testing Guide for QA: Contexts, CSP & CI Probing](https://qapractices.com/documentation/cross-site-scripting-xss-testing-guide) on QAPractices.com.

Scripts, payload library and CI workflow for testing reflected, stored and DOM-based XSS with Python 3.12, OWASP ZAP 2.15 and dalfox 2.x.

## Requirements

- Python 3.12+
- `requests` 2.32
- OWASP ZAP 2.15 (optional, for automated scans)
- dalfox 2.x (optional, for CLI scanning)

## Setup

```bash
# Install Python dependencies
pip install requests==2.32

# Optional: install dalfox (Go required)
go install github.com/hahwul/dalfox/v2@latest

# Run the reflected XSS probe
python scripts/reflected_xss_probe.py --url https://staging.qa.local/search

# Run the CSP verifier
python scripts/csp_verifier.py --url https://staging.qa.local

# Run dalfox against a target
dalfox url "https://staging.qa.local/search?q=test" --blind https://xss-receiver.qa.local
```

## Local test harness

`harness/xss_harness.py` is a stdlib-only mock server that gives the probes something real to discriminate: escaped and verbatim reflection endpoints, strict/loose/absent CSP variants, and an attribute-injection lab page. It exists so you can watch the probes fail on vulnerable code before trusting them on staging.

```bash
# Start the harness on 127.0.0.1:8123
python harness/xss_harness.py --port 8123

# Probe the defended endpoint — exits 0
python scripts/reflected_xss_probe.py --url http://127.0.0.1:8123/search-encoded

# Probe the vulnerable endpoint — exits 1, this is the signal CI consumes
python scripts/reflected_xss_probe.py --url http://127.0.0.1:8123/search-raw

# Run the discrimination suite (10 tests, both sides of the contract)
pip install pytest==9.2
python -m pytest tests/ -q
```

The videos embedded in the guide were captured against this harness. Reproduce them with `python tools/capture_terminal_evidence.py` and `python tools/capture_browser_evidence.py` (requires Pillow 10, Playwright with Chromium and ffmpeg on PATH); both scripts write their mp4 and JSON manifest into the sibling `qa-practices-web` checkout and abort if the observed behavior diverges from what the guide promises.

## Files

| File | Purpose |
| ------ | --------- |
| `scripts/reflected_xss_probe.py` | Python script to test a search endpoint for reflected XSS |
| `scripts/csp_verifier.py` | Verify CSP headers and test payload blocking |
| `scripts/stored_xss_probe.py` | Post a payload and verify it renders unencoded on retrieval |
| `payloads/basic_probes.txt` | Basic probe payloads (alert, console.log) |
| `payloads/context_specific.txt` | Context-specific payloads (HTML, JS, URL, DOM) |
| `payloads/filter_evasion.txt` | Filter evasion payloads (nested tags, event handlers) |
| `.github/workflows/xss-regression.yml` | CI workflow for XSS regression tests |
| `harness/xss_harness.py` | Local test server with escaped/verbatim reflection variants, CSP endpoints and the attribute-injection lab |
| `tests/test_harness.py` | pytest discrimination suite — asserts the probes pass on defended endpoints and fail on vulnerable ones |
| `tools/capture_terminal_evidence.py` | Re-captures the probe terminal playback (mp4 + timestamped manifest) embedded in the guide |
| `tools/capture_browser_evidence.py` | Re-captures the attribute-breakout browser evidence (Playwright + ffmpeg) |

## Payload Library

The `payloads/` directory contains reusable payload lists organized by context:

- `basic_probes.txt` — safe, observable payloads for confirming execution
- `context_specific.txt` — payloads for HTML, JavaScript, URL and DOM contexts
- `filter_evasion.txt` — payloads for bypassing common filters (nested tags, case variations, double encoding)

## License

MIT — free to use, modify, and distribute. Never test XSS against systems you do not own or do not have explicit authorization to test.
