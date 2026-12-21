---
documentType: environment-guide
owner: QA environment owner
reader: tester joining the release
decision: prepare the same staging environment used by the release tests
updateTrigger: staging services, seed data or credentials change
lastReviewed: 2026-07-14
canonicalLocation: git
requiredByCompliance: no
lifetime: living
---
# Environment Setup Guide

Use the staging environment for release validation. The payment service runs in sandbox mode, the pricing service uses feature flag `pricing-v24`, and test accounts are seeded from the controlled data pack.

Before executing the release suite, verify that the sandbox payment keys are still valid, that the seed jobs completed and that the feature flag is enabled for the QA tenant. Record the build under test in the release summary.
