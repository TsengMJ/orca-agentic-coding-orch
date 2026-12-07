from __future__ import annotations

import unittest

from coding_workflow.workflows.spec.classify import classify_issue


class ClassifyTest(unittest.TestCase):
    def test_bug_fix_grade(self) -> None:
        grade = classify_issue({"title": "fix: login crash", "body": "button broken", "labels": ["bug"], "comments": []})
        self.assertEqual(grade["level"], "BugFix")
        self.assertEqual(grade["label"], "Complexity_BugFix")
        self.assertTrue(grade["reason"])

    def test_blank_or_contradictory_needs_human(self) -> None:
        grade = classify_issue({"title": "", "body": "", "labels": [], "comments": []})
        self.assertNotIn(grade["level"], {"BugFix", "SmallEnhancement"})
        self.assertTrue(grade["open_questions"])


if __name__ == "__main__":
    unittest.main()
