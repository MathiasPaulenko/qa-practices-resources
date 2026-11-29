# k6 Test Script Template: Assertions — Companion

Executable companion for https://qapractices.com/templates/k6-test-script-template/

## Files

- `assertions-template.js` — reusable script skeleton: `check()` blocks, `expect()`, thresholds-as-assertions and custom metrics (Rate/Trend/Counter)
- `checkout-assertions.js` — filled example: checkout API baseline with per-endpoint thresholds and business-metric assertions

## Run

```bash
# Single-user sanity pass — proves the assertions compile
k6 run --vus 1 --iterations 1 --env BASE_URL=https://your-staging-url \
       --env TEST_USER=loadtest --env TEST_PASS=secret assertions-template.js

# Real run — thresholds decide the exit code
k6 run --env BASE_URL=https://your-staging-url \
       --env TEST_USER=loadtest --env TEST_PASS=secret checkout-assertions.js
```

A failed `check()` does not fail the run — the `checks` and custom-metric thresholds in `options.thresholds` are what turn `k6 run` non-zero in CI.

Requires k6 ≥ 1.0 (the template imports `expect` from the k6-testing jslib).
