from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import apply_gate_labels, next_stage_allowed
from tests.fakes.github import FakeGitHub


class GateSecurityTest(unittest.TestCase):
    def test_security_requires_spec_approved(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Spec_Running", "Complexity_Security"])
        apply_gate_labels(gh, 3, conclusion="wait_human")
        self.assertIn("Spec_Done", gh.get_pull(3)["labels"])
        self.assertFalse(next_stage_allowed(gh.get_pull(3)))
        gh.set_pull_labels(3, ["Spec_Approved", "Complexity_Security"])
        self.assertTrue(next_stage_allowed(gh.get_pull(3)))


if __name__ == "__main__":
    unittest.main()
