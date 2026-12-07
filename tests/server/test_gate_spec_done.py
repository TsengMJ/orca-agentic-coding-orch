from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import apply_gate_labels
from tests.fakes.github import FakeGitHub


class GateSpecDoneTest(unittest.TestCase):
    def test_human_grade_or_open_questions_stop_at_spec_done(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Spec_Running", "Complexity_NewFeature"])
        apply_gate_labels(gh, 3, conclusion="wait_human")
        labels = gh.get_pull(3)["labels"]
        self.assertIn("Spec_Done", labels)
        self.assertNotIn("Plan_Running", labels)
        self.assertNotIn("Spec_Approved", labels)


if __name__ == "__main__":
    unittest.main()
