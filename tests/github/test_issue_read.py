from __future__ import annotations

import unittest

from coding_workflow.github.issues import read_issue
from tests.fakes.github import FakeGitHub


class IssueReadTest(unittest.TestCase):
    def test_reads_required_issue_fields(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(
            11,
            title="Fix login",
            body="broken",
            labels=["Ready"],
            comments=[{"author": "mj", "body": "also timeout", "created_at": "t"}],
        )
        issue = read_issue(gh, 11)
        self.assertEqual(issue["id"], 11)
        self.assertEqual(issue["title"], "Fix login")
        self.assertEqual(issue["body"], "broken")
        self.assertEqual(issue["state"], "open")
        self.assertEqual(issue["labels"], ["Ready"])
        self.assertEqual(issue["comments"][0]["body"], "also timeout")

    def test_read_failure_is_not_treated_as_no_ready(self) -> None:
        gh = FakeGitHub()
        with self.assertRaises(RuntimeError):
            read_issue(gh, 99)


if __name__ == "__main__":
    unittest.main()
