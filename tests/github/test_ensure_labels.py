from __future__ import annotations

import unittest

from coding_workflow.github.labels import ensure_labels, load_catalog
from tests.fakes.github import FakeGitHub


class EnsureLabelsTest(unittest.TestCase):
    def test_missing_labels_are_created(self) -> None:
        gh = FakeGitHub()
        catalog = load_catalog()
        result = ensure_labels(gh, catalog)
        self.assertTrue(result.ensure_ok)
        self.assertEqual(result.last_error, "")
        for name in (*catalog.exclusive_status, *catalog.durable_metadata):
            self.assertIn(name, gh.labels)

    def test_ensure_failure_records_last_error(self) -> None:
        gh = FakeGitHub(fail_ensure={"ongoing"})
        catalog = load_catalog()
        result = ensure_labels(gh, catalog)
        self.assertFalse(result.ensure_ok)
        self.assertIn("ongoing", result.last_error)


if __name__ == "__main__":
    unittest.main()
