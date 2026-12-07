from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import recover_ongoing
from tests.fakes.github import FakeGitHub


class RecoverExistingPrTest(unittest.TestCase):
    def test_existing_pr_is_reused_by_refs(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, title="Renamed later", body="csv", labels=["ongoing"])
        gh.add_pr(9, issue_id=5, body="Refs #5\n", labels=["Spec_Running", "Complexity_BugFix"])
        recover_ongoing(gh, repo="TsengMJ/agentic_wallet")
        self.assertEqual(list(gh.pulls), [9])
        self.assertEqual(gh.get_pull(9)["number"], 9)


if __name__ == "__main__":
    unittest.main()
