from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import poll_ready_issues
from tests.fakes.github import FakeGitHub


class IssuePollClaimTest(unittest.TestCase):
    def test_ready_issue_is_claimed_once(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(1, title="Fix login", labels=["Ready"])
        first = poll_ready_issues(gh, max_jobs=1)
        second = poll_ready_issues(gh, max_jobs=1)
        self.assertEqual(len(first), 1)
        self.assertEqual(first[0]["id"], 1)
        self.assertIn("ongoing", gh.get_issue(1)["labels"])
        self.assertNotIn("Ready", gh.get_issue(1)["labels"])
        self.assertEqual(second, [])


if __name__ == "__main__":
    unittest.main()
