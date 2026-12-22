# Security Testing Troubleshooting — Companion Kit

Runnable configs from the [Security Testing Troubleshooting Guide](https://qapractices.com/documentation/security-testing-troubleshooting/) on QAPractices.com. Each file maps to one problem in the guide.

## Files

| File | What it does |
| --- | --- |
| `semgrep-rules.yml` | Semgrep 1.x custom rule that flags SQL injection via string concatenation in Java, with a `pattern-not` exception for inputs that pass through a sanitizer. Shows how to tune out framework-aware false positives instead of disabling rules. |
| `.pre-commit-config.yaml` | pre-commit hook running GitLeaks v8.18.0 so secrets are caught before they enter git history. |
| `access-control.spec.ts` | Playwright 1.x spec asserting a 403 when user A requests user B's account — the object-level authorization check that catches IDOR. |

## Requirements

- Semgrep 1.x (`pip install semgrep` or `brew install semgrep`) for `semgrep-rules.yml`
- pre-commit 3.x and GitLeaks v8.18+ for `.pre-commit-config.yaml`
- Node 18+ with `@playwright/test` 1.x for `access-control.spec.ts`

## Usage

```bash
# 1. Run the tuned Semgrep rule against your Java sources
semgrep --config semgrep-rules.yml src/

# 2. Install the secret-scanning hook, then test it on all files
pre-commit install
pre-commit run --all-files

# 3. Run the access control spec against a staging environment
npx playwright test access-control.spec.ts
```

Adjust the `login` helper in `access-control.spec.ts` to your real authentication flow — the fixture returns placeholder tokens.
