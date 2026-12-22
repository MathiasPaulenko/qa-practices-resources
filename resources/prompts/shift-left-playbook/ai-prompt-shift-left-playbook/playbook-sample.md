# Sample playbook excerpt — loyalty discount feature

Stage 1: Requirements
- Owner: QA + PO.
- Activities: walk the tier table through real order amounts ($49.99, $50.00, $50.01); confirm "not combinable" against the coupon validation path; flag rounding rule for fractional cents.
- Artifact: risk notes and open questions attached to the ticket.
- Gate: zero unanswered questions marked "needs business decision".

Stage 4: Pull request
- Owner: dev + peer reviewer.
- Activities: SonarQube 10.x analysis green; coverage on discount calculation module >= 80%; reviewer checks boundary tests exist for each tier threshold.
- Artifact: PR approval with coverage report.
- Gate: coverage >= 80% and no blocker-severity findings.

Stage 5: Pre-merge
- Owner: CI + QA.
- Activities: run integration suite; execute Pact contract tests between order and payment services; verify discount idempotency on retried requests.
- Artifact: green CI run with contract test results.
- Gate: all contract tests pass, no failing integration tests.
