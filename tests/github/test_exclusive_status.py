from __future__ import annotations

import unittest

from coding_workflow.github.labels import load_catalog, replace_exclusive_status
from tests.fakes.github import FakeGitHub


class ExclusiveStatusTest(unittest.TestCase):
    def test_replace_keeps_one_status_and_complexity(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(
            3,
            issue_id=9,
            labels=["Spec_Running", "Complexity_BugFix"],
        )
        catalog = load_catalog()
        replace_exclusive_status(gh, 3, "Spec_Done", catalog)
        labels = gh.get_pull(3)["labels"]
        statuses = [name for name in labels if name in catalog.exclusive_status]
        self.assertEqual(statuses, ["Spec_Done"])
        self.assertIn("Complexity_BugFix", labels)


if __name__ == "__main__":
    unittest.main()
