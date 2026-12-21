---
documentType: test-data-requirements
owner:
reader: test automation engineer
decision: know which accounts, payment cards and orders each suite needs
updateTrigger: test data reset, suite scope or data privacy rules change
lastReviewed: 2026-10-30
canonicalLocation: git
requiredByCompliance: no
lifetime: living
---
# Test Data Requirements

Checkout tests need one customer with a saved card, one guest customer and one customer whose payment method is expired. Refund tests need two settled orders from the previous day.

Do not use production customer data. The controlled data pack is regenerated every Sunday and the QA tenant is reset before release candidate execution.
