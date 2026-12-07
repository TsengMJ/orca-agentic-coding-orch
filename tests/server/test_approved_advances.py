from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import handle_human_gate
from tests.fakes.github import FakeGitHub


class ApprovedAdvancesTest(unittest.TestCase):
    def test_approved_accepts_current_spec_without_rerun(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Spec_Blocked", "Complexity_BugFix"])
        gh.set_pull_labels(3, ["Spec_Approved", "Complexity_BugFix"])
        result = handle_human_gate(gh, 3)
        self.assertEqual(result["action"], "accept")
        self.assertFalse(result["rerun_spec"])
        bodies = " ".join(item["body"] for item in gh.get_pull(3)["comments"])
        self.assertIn("human_override", bodies)
        self.assertIn("Spec_Approved", gh.get_pull(3)["labels"])


if __name__ == "__main__":
    unittest.main()
