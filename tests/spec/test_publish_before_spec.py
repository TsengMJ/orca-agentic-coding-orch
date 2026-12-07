from __future__ import annotations

import unittest

from coding_workflow.workflows.spec.publish import publish_for_issue
from tests.fakes.github import FakeGitHub


class PublishBeforeSpecTest(unittest.TestCase):
    def test_pr_exists_before_spec_and_issue_keeps_only_ongoing(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(4, title="Add export", body="csv", labels=["ongoing", "bug"])
        result = publish_for_issue(gh, 4, repo="TsengMJ/agentic_wallet")
        self.assertTrue(result["pr"]["draft"])
        self.assertIn("Refs #4", result["pr"]["body"])
        self.assertEqual(gh.get_issue(4)["labels"], ["ongoing"])
        self.assertEqual(result["pr"]["labels"], ["Spec_Running"])
        self.assertTrue(result["branch"].startswith("fix/"))


if __name__ == "__main__":
    unittest.main()
