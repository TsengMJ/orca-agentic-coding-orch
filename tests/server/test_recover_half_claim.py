from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import recover_half_claims
from tests.fakes.github import FakeGitHub


class RecoverHalfClaimTest(unittest.TestCase):
    def test_ready_removed_without_ongoing_is_recovered(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, title="export", body="csv", labels=["bug"])
        recovered = recover_half_claims(gh)
        self.assertEqual(len(recovered), 1)
        labels = gh.get_issue(5)["labels"]
        self.assertIn("ongoing", labels)
        self.assertNotIn("Ready", labels)


if __name__ == "__main__":
    unittest.main()
