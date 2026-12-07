from __future__ import annotations

import unittest

from coding_workflow.workflows.spec.classify import classify_issue, upgrade_grade
from coding_workflow.workflows.spec.gate import decide_gate


class GateUpgradeBlocksAutoTest(unittest.TestCase):
    def test_upgraded_grade_cannot_auto_advance(self) -> None:
        grade = classify_issue({"title": "fix: typo", "body": "label", "labels": ["bug"], "comments": []})
        upgraded = upgrade_grade(grade, "Architecture")
        gate = decide_gate(
            level=upgraded["level"],
            open_questions=list(upgraded.get("open_questions") or []),
            review_passed=True,
            blocked=False,
        )
        self.assertFalse(gate["auto_advance"])
        self.assertEqual(gate["conclusion"], "wait_human")


if __name__ == "__main__":
    unittest.main()
