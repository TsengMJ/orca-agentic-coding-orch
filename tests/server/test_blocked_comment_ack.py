from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import handle_pr_feedback
from tests.fakes.github import FakeGitHub


class BlockedCommentAckTest(unittest.TestCase):
    def test_blocked_comments_stay_blocked(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(
            3,
            issue_id=1,
            labels=["Spec_Blocked", "Complexity_BugFix"],
            comments=[{"author": "mj", "body": "再看一次", "created_at": "t", "kind": "human"}],
        )
        handle_pr_feedback(gh, 3, spec_text="原稿")
        self.assertIn("Spec_Blocked", gh.get_pull(3)["labels"])
        self.assertNotIn("Spec_Running", gh.get_pull(3)["labels"])


if __name__ == "__main__":
    unittest.main()
