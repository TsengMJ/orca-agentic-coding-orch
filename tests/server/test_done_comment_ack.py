from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import handle_pr_feedback
from tests.fakes.github import FakeGitHub


class DoneCommentAckTest(unittest.TestCase):
    def test_done_feedback_is_acked_without_rewriting_spec(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(
            3,
            issue_id=1,
            labels=["Spec_Done", "Complexity_NewFeature"],
            comments=[{"author": "mj", "body": "請改驗收", "created_at": "t", "kind": "human"}],
        )
        spec_before = "原稿"
        handle_pr_feedback(gh, 3, spec_text=spec_before)
        self.assertIn("Spec_Done", gh.get_pull(3)["labels"])
        self.assertNotIn("Spec_Running", gh.get_pull(3)["labels"])
        self.assertTrue(any("Spec 回饋已記錄" in item["body"] for item in gh.get_pull(3)["comments"]))
        self.assertEqual(spec_before, "原稿")


if __name__ == "__main__":
    unittest.main()
