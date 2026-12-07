from __future__ import annotations

import unittest

from coding_workflow.github.pulls import find_pr_for_issue, publish_draft_pr
from tests.fakes.github import FakeGitHub


class PublishDraftPrTest(unittest.TestCase):
    def test_opens_draft_pr_with_refs(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(12, title="Add export", body="need csv", labels=["ongoing"])
        pr = publish_draft_pr(gh, issue=gh.get_issue(12), branch="feature/add-export")
        self.assertTrue(pr["draft"])
        self.assertIn("Refs #12", pr["body"])
        self.assertEqual(pr["issue_id"], 12)

    def test_reuses_existing_open_pr(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(12, title="Add export", labels=["ongoing"])
        first = publish_draft_pr(gh, issue=gh.get_issue(12), branch="feature/add-export")
        second = publish_draft_pr(gh, issue=gh.get_issue(12), branch="feature/add-export")
        self.assertEqual(first["number"], second["number"])
        self.assertEqual(len(gh.pulls), 1)
        found = find_pr_for_issue(gh, 12)
        self.assertEqual(found["number"], first["number"])


if __name__ == "__main__":
    unittest.main()
