from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import apply_gate_labels
from tests.fakes.github import FakeGitHub


class GateRereadAbortTest(unittest.TestCase):
    def test_abort_before_gate_write_does_not_become_plan_running(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Abort", "Complexity_BugFix"])
        apply_gate_labels(gh, 3, conclusion="auto_advance")
        labels = gh.get_pull(3)["labels"]
        self.assertIn("Abort", labels)
        self.assertNotIn("Plan_Running", labels)


if __name__ == "__main__":
    unittest.main()
