from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import recover_ongoing
from tests.fakes.github import FakeGitHub


class RecoverNoPrTest(unittest.TestCase):
    def test_ongoing_without_pr_opens_exactly_one_and_does_not_return_to_ready(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, title="Add export", body="csv", labels=["ongoing", "bug"])
        recover_ongoing(gh, repo="TsengMJ/agentic_wallet")
        self.assertEqual(len(gh.pulls), 1)
        issue = gh.get_issue(5)
        self.assertIn("ongoing", issue["labels"])
        self.assertNotIn("Ready", issue["labels"])
        pr = next(iter(gh.pulls.values()))
        self.assertIn("Refs #5", pr["body"])
        self.assertTrue(pr["draft"])


if __name__ == "__main__":
    unittest.main()
