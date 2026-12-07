from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import recover_ongoing
from tests.fakes.github import FakeGitHub


class RecoverTerminalLabelsTest(unittest.TestCase):
    def test_terminal_statuses_are_not_redispatched(self) -> None:
        for status in ("Spec_Done", "Spec_Approved", "Spec_Blocked", "Plan_Running", "Abort"):
            with self.subTest(status=status):
                gh = FakeGitHub()
                gh.add_issue(5, title="done", labels=["ongoing"])
                gh.add_pr(9, issue_id=5, body="Refs #5", labels=[status, "Complexity_NewFeature"])
                result = recover_ongoing(gh, repo="TsengMJ/agentic_wallet")
                self.assertFalse(any(item.get("dispatch") == "spec" for item in result))
                self.assertIn(status, gh.get_pull(9)["labels"])


if __name__ == "__main__":
    unittest.main()
