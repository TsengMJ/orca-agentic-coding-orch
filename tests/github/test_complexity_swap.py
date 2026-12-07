from __future__ import annotations

import unittest

from coding_workflow.github.labels import load_catalog, swap_complexity
from tests.fakes.github import FakeGitHub


class ComplexitySwapTest(unittest.TestCase):
    def test_upgrade_leaves_one_complexity_label(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(4, issue_id=2, labels=["Spec_Running", "Complexity_BugFix"])
        catalog = load_catalog()
        swap_complexity(gh, 4, "Complexity_Security", catalog)
        labels = gh.get_pull(4)["labels"]
        complexity = [name for name in labels if name.startswith("Complexity_")]
        self.assertEqual(complexity, ["Complexity_Security"])
        self.assertIn("Spec_Running", labels)


if __name__ == "__main__":
    unittest.main()
