from __future__ import annotations

import unittest

from coding_workflow.github.pulls import add_comment, read_comments
from tests.fakes.github import FakeGitHub


class CommentAdapterTest(unittest.TestCase):
    def test_pr_comment_fields_round_trip(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(1, issue_id=2)
        add_comment(gh, source="pr", number=1, body="階段開始", kind="system_substage")
        comments = read_comments(gh, source="pr", number=1)
        self.assertEqual(comments[0]["source"], "pr")
        self.assertEqual(comments[0]["author"], "coding-workflow")
        self.assertIn("階段開始", comments[0]["body"])
        self.assertTrue(comments[0]["created_at"])
        self.assertEqual(comments[0]["kind"], "system_substage")

    def test_comment_write_failure_is_incomplete(self) -> None:
        gh = FakeGitHub(fail_comments=True)
        gh.add_pr(1, issue_id=2)
        with self.assertRaises(RuntimeError):
            add_comment(gh, source="pr", number=1, body="x", kind="system_substage")


if __name__ == "__main__":
    unittest.main()
