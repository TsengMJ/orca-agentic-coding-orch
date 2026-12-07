from __future__ import annotations

import unittest

from coding_workflow.workflows.spec.loop import collect_sources
from tests.fakes.github import FakeGitHub


class RereadCommentsTest(unittest.TestCase):
    def test_collect_sources_rereads_latest_comments(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(2, body="old", labels=["ongoing"], comments=[{"author": "mj", "body": "first", "created_at": "t"}])
        gh.add_pr(8, issue_id=2, body="Refs #2", comments=[{"author": "mj", "body": "pr note", "created_at": "t"}])
        sources = collect_sources(gh, issue_id=2, pr_number=8)
        self.assertEqual(sources["issue_comments"][0]["body"], "first")
        gh.issues[2]["comments"].append({"author": "mj", "body": "later", "created_at": "t2"})
        refreshed = collect_sources(gh, issue_id=2, pr_number=8)
        bodies = [item["body"] for item in refreshed["issue_comments"]]
        self.assertIn("later", bodies)
        self.assertIn("pr note", [item["body"] for item in refreshed["pr_comments"]])


if __name__ == "__main__":
    unittest.main()
