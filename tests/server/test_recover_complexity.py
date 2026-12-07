from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import recover_ongoing
from tests.fakes.github import FakeGitHub


class RecoverComplexityTest(unittest.TestCase):
    def test_existing_complexity_label_is_kept(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, title="security wallet", body="auth", labels=["ongoing"])
        gh.add_pr(
            9,
            issue_id=5,
            body="Refs #5",
            labels=["Spec_Running", "Complexity_Security"],
        )
        recover_ongoing(gh, repo="TsengMJ/agentic_wallet")
        labels = [name for name in gh.get_pull(9)["labels"] if name.startswith("Complexity_")]
        self.assertEqual(labels, ["Complexity_Security"])


if __name__ == "__main__":
    unittest.main()
