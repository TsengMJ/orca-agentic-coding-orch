from __future__ import annotations

import unittest

from coding_workflow.github.issues import claim_issue, is_claimed
from tests.fakes.github import FakeGitHub


class ClaimOrderTest(unittest.TestCase):
    def test_claim_adds_ongoing_before_removing_ready(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, labels=["Ready", "bug"])
        claim_issue(gh, 5)
        labels = gh.get_issue(5)["labels"]
        self.assertIn("ongoing", labels)
        self.assertNotIn("Ready", labels)
        writes = [call for call in gh.calls if call[0] == "set_issue_labels"]
        self.assertGreaterEqual(len(writes), 2)
        first = writes[0][1][1]
        self.assertIn("ongoing", first)
        self.assertIn("Ready", first)

    def test_ready_and_ongoing_together_count_as_claimed(self) -> None:
        self.assertTrue(is_claimed(["Ready", "ongoing"]))
        self.assertFalse(is_claimed(["Ready"]))


if __name__ == "__main__":
    unittest.main()
