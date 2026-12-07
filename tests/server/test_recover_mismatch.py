from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import recover_ongoing
from tests.fakes.github import FakeGitHub


class RecoverMismatchTest(unittest.TestCase):
    def test_closed_pr_blocks(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, title="export", labels=["ongoing"])
        gh.add_pr(9, issue_id=5, body="Refs #5", labels=["Spec_Running"], state="closed")
        recover_ongoing(gh, repo="TsengMJ/agentic_wallet", stored_pr={5: 9})
        self.assertIn("Spec_Blocked", gh.get_pull(9)["labels"])

    def test_two_prs_for_same_issue_block(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, title="export", labels=["ongoing"])
        gh.add_pr(9, issue_id=5, body="Refs #5", labels=["Spec_Running"])
        gh.add_pr(10, issue_id=5, body="Refs #5", labels=["Spec_Running"])
        recover_ongoing(gh, repo="TsengMJ/agentic_wallet")
        self.assertIn("Spec_Blocked", gh.get_pull(9)["labels"])
        self.assertIn("Spec_Blocked", gh.get_pull(10)["labels"])


if __name__ == "__main__":
    unittest.main()
