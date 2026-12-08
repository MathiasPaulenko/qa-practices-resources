# Observability Testing Guide — Companion Kit

Runnable examples for the [Observability Testing Guide](https://qapractices.com/documentation/observability-testing-guide/). The kit validates structured logs, Prometheus alert rules, W3C trace propagation, an OpenTelemetry Collector pipeline and a Grafana dashboard export.

## Files

| File | Purpose |
|---|---|
| `validate_structured_logs.py` | Python 3.12 validator for JSON Lines logs: required fields, levels, timezone-aware timestamps and trace ID format. |
| `sample-valid-log.jsonl` | Small log slice that should pass the validator. |
| `sample-invalid-log.jsonl` | Small log slice that should fail with useful errors. |
| `checkout-alerts.yml` | Prometheus 3.16 alert rule for a checkout error-rate drill. |
| `checkout-alerts.test.yml` | `promtool test rules` input with firing and quiet assertions. |
| `trace_probe.py` | Sends a W3C `traceparent` header and queries Jaeger 2.23 for the same trace ID. |
| `otel-collector.yaml` | OpenTelemetry Collector 0.166 pipeline for OTLP traces and metrics. |
| `validate_dashboard.py` | Structural smoke test for exported Grafana dashboard JSON. |
| `checkout-dashboard.json` | Grafana dashboard example using a `$service` variable. |

## Requirements

- Python 3.12 for the two validators and the trace probe. They use the standard library only.
- Prometheus 3.16 `promtool` for alert-rule tests.
- OpenTelemetry Collector 0.166 `otelcol-contrib` for collector validation.
- Jaeger 2.23 API for the trace lookup step.
- A staging service that accepts a `traceparent` header for end-to-end propagation testing.

## Usage

Validate the sample logs:

```bash
python validate_structured_logs.py sample-valid-log.jsonl
python validate_structured_logs.py sample-invalid-log.jsonl
```

The second command should exit with a non-zero status. That failure is intentional: it proves the validator catches malformed telemetry.

Test the Prometheus alert rule:

```bash
promtool test rules checkout-alerts.test.yml
```

Validate the collector configuration without starting listeners:

```bash
OTLP_BACKEND_ENDPOINT=https://otlp.staging.qapractices.com \
OTLP_BACKEND_TOKEN=placeholder-for-validation \
otelcol-contrib validate --config otel-collector.yaml
```

Run the trace probe against staging and a local or port-forwarded Jaeger API:

```bash
TARGET_URL=https://staging.qapractices.com/api/health \
JAEGER_API=http://localhost:16686 \
python trace_probe.py
```

Validate the dashboard structure:

```bash
python validate_dashboard.py checkout-dashboard.json
```

## Safety

Use a staging namespace and synthetic data. Do not point the collector exporter at a production backend while validating configuration, and do not export production logs that may contain customer data.
