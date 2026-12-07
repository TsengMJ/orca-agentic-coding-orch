from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import apply_gate_labels
from tests.fakes.github import FakeGitHub


class GatePlanRunningTest(unittest.TestCase):
    def test_auto_advance_writes_plan_running_and_keeps_complexity(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Spec_Running", "Complexity_BugFix"])
        apply_gate_labels(gh, 3, conclusion="auto_advance")
        labels = gh.get_pull(3)["labels"]
        self.assertIn("Plan_Running", labels)
        self.assertNotIn("Spec_Running", labels)
        self.assertNotIn("Spec_Done", labels)
        self.assertIn("Complexity_BugFix", labels)


if __name__ == "__main__":
    unittest.main()
