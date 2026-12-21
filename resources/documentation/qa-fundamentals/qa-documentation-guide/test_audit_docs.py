import tempfile
import unittest
from datetime import date
from pathlib import Path

import audit_docs


FIXTURE = Path(__file__).parent / "fixture-docs"
AS_OF = date(2026, 12, 21)


class AuditDocsTest(unittest.TestCase):
    def rows_by_name(self, rows):
        return {row["document"]: row for row in rows}

    def test_fixture_detects_expected_signals(self):
        rows = self.rows_by_name(audit_docs.audit(FIXTURE, AS_OF))

        copy_signals = rows["test-strategy-copy.md"]["signals"]
        self.assertIn("orphan_document", copy_signals)
        self.assertIn("stale_review", copy_signals)
        self.assertIn("duplicate_near", copy_signals)
        self.assertEqual("test-strategy.md", rows["test-strategy-copy.md"]["duplicate_of"])

        staging_signals = rows["staging-setup-guide.md"]["signals"]
        self.assertIn("missing_owner", staging_signals)
        self.assertIn("stale_review", staging_signals)
        self.assertIn("orphan_document", staging_signals)
        self.assertIn("duplicate_near", staging_signals)

        self.assertNotIn("stale_review", rows["compliance-signoff-2026-q3.md"]["signals"])
        self.assertNotIn("orphan_document", rows["documentation-index.md"]["signals"])
        self.assertEqual("", rows["documentation-index.md"]["signals"])

    def test_negative_control_clean_portfolio_has_no_signals(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            (folder / "documentation-index.md").write_text(
                """---
documentType: index
owner: QA Lead
reader: QA team
decision: find the canonical document
updateTrigger: inventory changes
lastReviewed: 2026-12-20
canonicalLocation: git
requiredByCompliance: no
lifetime: living
---
# QA Documentation Index

- [Clean guide](./clean-guide.md)
""",
                encoding="utf-8",
            )
            (folder / "clean-guide.md").write_text(
                """---
documentType: environment-guide
owner: QA Lead
reader: new tester
decision: prepare the test environment
updateTrigger: environment changes
lastReviewed: 2026-12-20
canonicalLocation: git
requiredByCompliance: no
lifetime: living
---
# Clean Guide

A current, owned and linked document with enough unique body text to avoid duplication.
""",
                encoding="utf-8",
            )

            rows = audit_docs.audit(folder, AS_OF)
            self.assertEqual(["", ""], [row["signals"] for row in rows])


if __name__ == "__main__":
    unittest.main()
