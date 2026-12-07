from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import apply_gate_labels
from tests.fakes.github import FakeGitHub


class BlockedAndReasonTest(unittest.TestCase):
    def test_failed_or_exhausted_review_blocks_with_reason(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Spec_Running", "Complexity_BugFix"])
        apply_gate_labels(gh, 3, conclusion="blocked", reason="3 次校驗仍未通過")
        self.assertIn("Spec_Blocked", gh.get_pull(3)["labels"])
        bodies = " ".join(item["body"] for item in gh.get_pull(3)["comments"])
        self.assertIn("3 次校驗仍未通過", bodies)
        self.assertIn("下一步", bodies)


if __name__ == "__main__":
    unittest.main()
