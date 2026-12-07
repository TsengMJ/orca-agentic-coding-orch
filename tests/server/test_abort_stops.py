from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import handle_human_gate
from tests.fakes.github import FakeGitHub


class AbortStopsTest(unittest.TestCase):
    def test_abort_from_running_done_or_blocked_stops(self) -> None:
        for status in ("Spec_Running", "Spec_Done", "Spec_Blocked"):
            with self.subTest(status=status):
                gh = FakeGitHub()
                gh.add_pr(3, issue_id=1, labels=[status, "Complexity_BugFix"])
                gh.set_pull_labels(3, ["Abort", "Complexity_BugFix"])
                result = handle_human_gate(gh, 3)
                self.assertEqual(result["action"], "abort")
                self.assertFalse(result["advance"])
                self.assertIn("Abort", gh.get_pull(3)["labels"])


if __name__ == "__main__":
    unittest.main()
