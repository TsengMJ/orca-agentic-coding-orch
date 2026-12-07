from __future__ import annotations

import unittest

from coding_workflow.workflows.spec.classify import classify_issue, upgrade_grade


class ClassifyUpgradeTest(unittest.TestCase):
    def test_grade_only_upgrades(self) -> None:
        current = classify_issue({"title": "fix: typo", "body": "label", "labels": ["bug"], "comments": []})
        upgraded = upgrade_grade(current, "Security")
        self.assertEqual(upgraded["level"], "Security")
        self.assertEqual(upgraded["label"], "Complexity_Security")
        stayed = upgrade_grade(upgraded, "BugFix")
        self.assertEqual(stayed["level"], "Security")


if __name__ == "__main__":
    unittest.main()
