# QA Fundamentals Checklist Bundle

Ten essential QA checklists — 10 items each. Source: https://qapractices.com/templates/qa-fundamentals-checklist-bundle/


## Checklist 1: Test Planning Checklist

- [ ] Define the test strategy and testing types (functional, regression, performance, security).
- [ ] Document in-scope and out-of-scope features with clear boundaries.
- [ ] Identify required test environments and their availability.
- [ ] Estimate resource needs (QA engineers, environments, tools, licenses).
- [ ] Create a test schedule with milestones aligned to the release plan.
- [ ] Identify and document key risks with mitigation strategies.
- [ ] Define entry and exit criteria for each test phase.
- [ ] Plan test data requirements and acquisition strategy.
- [ ] Define defect management workflow and severity/priority levels.
- [ ] Obtain stakeholder sign-off on the test plan before execution begins.

## Checklist 2: Defect Management Checklist

- [ ] Verify each defect report includes reproducible steps, expected vs. actual results, and environment details.
- [ ] Confirm severity and priority are assigned using a consistent rubric.
- [ ] Attach screenshots, logs, or video recordings that demonstrate the defect.
- [ ] Triage new defects within the agreed SLA (e.g., 24 hours for high severity).
- [ ] Assign each triaged defect to an owner and target release.
- [ ] Track defect status transitions (new, assigned, in-progress, fixed, ready-for-test, closed).
- [ ] Verify fixed defects in the same environment where they were reported.
- [ ] Confirm regression coverage was added or updated for each resolved defect.
- [ ] Close duplicate or rejected defects with a clear rationale.
- [ ] Generate a defect summary report for the release with trends and root-cause categories.

## Checklist 3: Regression Testing Checklist

- [ ] Identify the regression test scope based on changed modules and risk analysis.
- [ ] Select test cases from the regression suite using impact analysis and historical defect data.
- [ ] Confirm the automated regression suite is up to date with the latest application changes.
- [ ] Verify the test environment matches production configuration as closely as possible.
- [ ] Execute the automated regression suite and review failures for real defects vs. flaky tests.
- [ ] Run manual regression tests for areas not covered by automation.
- [ ] Compare regression results against the baseline to detect new failures.
- [ ] Investigate and log any newly discovered defects with full context.
- [ ] Confirm all critical and high-priority regression tests pass before sign-off.
- [ ] Document regression test results and coverage metrics in the release report.

## Checklist 4: Test Data Checklist

- [ ] Identify all data entities required by the test cases (users, orders, products, etc.).
- [ ] Create or source representative test data that covers positive, negative, and edge cases.
- [ ] Ensure no real production PII is used without masking or anonymization.
- [ ] Verify test data is fresh and not stale from previous test cycles.
- [ ] Confirm data coverage includes boundary values, nulls, and invalid formats.
- [ ] Document how to reset or reload test data between runs.
- [ ] Store test data in version control or a shared fixture repository.
- [ ] Validate that data dependencies between tests are managed to avoid ordering issues.
- [ ] Plan data cleanup to prevent accumulation that degrades environment performance.
- [ ] Review data privacy and compliance requirements (GDPR, CCPA) before generating datasets.

## Checklist 5: Test Environment Checklist

- [ ] Provision the environment with the correct OS, runtime, and dependency versions.
- [ ] Configure application settings, feature flags, and environment variables per the test plan.
- [ ] Confirm database schema and migrations match the build under test.
- [ ] Verify network access to required internal and external services.
- [ ] Set up monitoring and logging so failures can be diagnosed quickly.
- [ ] Ensure environment isolation so concurrent test runs do not interfere.
- [ ] Validate that third-party integrations and mocks are configured correctly.
- [ ] Document the environment setup steps so it can be reproduced reliably.
- [ ] Run a smoke test to confirm the environment is healthy before full execution.
- [ ] Plan teardown and cleanup procedures to release resources after testing.

## Checklist 6: Code Review for Testability Checklist

- [ ] Confirm the code exposes clear test hooks or entry points for automated tests.
- [ ] Verify external dependencies are injected so they can be mocked or stubbed.
- [ ] Check that side effects (file I/O, network, time) are isolated behind injectable interfaces.
- [ ] Ensure business logic is separated from UI and infrastructure code.
- [ ] Validate that functions are small, pure where possible, and have single responsibilities.
- [ ] Confirm configuration values are parameterized rather than hardcoded.
- [ ] Check that logging and observability hooks are present for debugging test failures.
- [ ] Verify new code has corresponding unit tests with meaningful assertions.
- [ ] Confirm code coverage thresholds are met or exceeded for the changed files.
- [ ] Review that error paths are explicit and testable, not silently swallowed.

## Checklist 7: Release Readiness Checklist

- [ ] Confirm all critical and high-severity defects are resolved or have approved waivers.
- [ ] Verify the smoke test suite passes on the release candidate build.
- [ ] Confirm the full regression suite has passed in the staging environment.
- [ ] Review performance test results against agreed baselines and SLAs.
- [ ] Confirm security scans (SAST, DAST, dependency checks) are complete with no critical findings.
- [ ] Verify release notes and changelog are updated and reviewed.
- [ ] Confirm rollback plan is documented and tested.
- [ ] Obtain sign-off from QA lead, product owner, and engineering manager.
- [ ] Confirm deployment runbook and on-call escalation contacts are current.
- [ ] Schedule the release window and notify stakeholders of the planned downtime or rollout.

## Checklist 8: Smoke Testing Checklist

- [ ] Verify the application starts and the landing page loads without errors.
- [ ] Confirm the login flow works for at least one valid user account.
- [ ] Verify primary navigation links route to the correct pages.
- [ ] Confirm the core business flow (e.g., create, read, update, delete) completes end-to-end.
- [ ] Validate that key data displays correctly on the main dashboard or list views.
- [ ] Verify search or filtering returns expected results on a known dataset.
- [ ] Confirm critical API endpoints respond with expected status codes.
- [ ] Check that no critical errors appear in browser console or application logs.
- [ ] Verify session timeout and logout behave as expected.
- [ ] Confirm the smoke test suite runs in under 10 minutes so it fits CI pipelines.

## Checklist 9: API Testing Checklist

- [ ] Verify each endpoint is documented with request and response schemas.
- [ ] Confirm successful requests return the expected HTTP status codes (200, 201, 204).
- [ ] Validate authentication and authorization for protected endpoints.
- [ ] Test input validation for required fields, formats, and boundary values.
- [ ] Verify error responses return correct status codes (400, 401, 403, 404, 500) with clear messages.
- [ ] Confirm rate limiting and throttling behave as documented.
- [ ] Validate response payloads match the contract (field names, types, nesting).
- [ ] Test pagination, sorting, and filtering parameters return correct result sets.
- [ ] Verify idempotency for endpoints that must be safe to retry.
- [ ] Confirm API performance meets baseline latency under expected load.

## Checklist 10: Accessibility Testing Checklist

- [ ] Verify the application meets WCAG 2.2 Level AA success criteria.
- [ ] Confirm all interactive elements are reachable and operable via keyboard only.
- [ ] Test with at least one screen reader (NVDA, VoiceOver, or JAWS) on key flows.
- [ ] Verify color contrast ratios meet the minimum 4.5:1 for normal text.
- [ ] Confirm ARIA roles, labels, and landmarks are applied correctly.
- [ ] Validate that form fields have associated labels and error messages are announced.
- [ ] Verify focus order is logical and visible focus indicators are present.
- [ ] Test page zoom at 200% to confirm content remains readable and usable.
- [ ] Confirm images have meaningful alt text or are marked decorative appropriately.
- [ ] Validate that dynamic content changes are announced to assistive technologies.
