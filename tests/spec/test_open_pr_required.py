from __future__ import annotations

import unittest

from coding_workflow.config import load_workflow
from coding_workflow.workflows.spec.publish import publish_for_issue
from tests.fakes.github import FakeGitHub


class OpenPrRequiredTest(unittest.TestCase):
    def test_spec_path_opens_draft_pr_even_if_legacy_open_pr_is_false(self) -> None:
        cfg = load_workflow()
        self.assertFalse(bool((cfg.get("gates") or {}).get("open_pr")))
        gh = FakeGitHub()
        gh.add_issue(6, title="Add export", body="csv", labels=["ongoing"])
        result = publish_for_issue(gh, 6, repo="TsengMJ/agentic_wallet")
        self.assertTrue(result["pr"]["draft"])
        self.assertIn("Refs #6", result["pr"]["body"])
        self.assertEqual(len(gh.pulls), 1)


if __name__ == "__main__":
    unittest.main()
