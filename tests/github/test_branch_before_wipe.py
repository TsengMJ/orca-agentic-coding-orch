from __future__ import annotations

import unittest

from coding_workflow.github.issues import branch_for_issue, wipe_issue_labels
from tests.fakes.github import FakeGitHub


class BranchBeforeWipeTest(unittest.TestCase):
    def test_bug_label_selects_fix_branch_before_wipe(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(8, title="Login timeout", labels=["ongoing", "bug"])
        issue = gh.get_issue(8)
        branch = branch_for_issue(issue)
        self.assertTrue(branch.startswith("fix/"))
        wipe_issue_labels(gh, 8)
        self.assertEqual(gh.get_issue(8)["labels"], ["ongoing"])

    def test_fix_title_selects_fix_branch(self) -> None:
        issue = {"title": "fix: crash on save", "labels": ["ongoing"]}
        self.assertTrue(branch_for_issue(issue).startswith("fix/"))

    def test_feature_is_default_branch_kind(self) -> None:
        issue = {"title": "Add export", "labels": ["ongoing"]}
        self.assertTrue(branch_for_issue(issue).startswith("feature/"))


if __name__ == "__main__":
    unittest.main()
