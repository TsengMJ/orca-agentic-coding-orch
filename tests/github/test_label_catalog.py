from __future__ import annotations

import unittest

from coding_workflow.config import load_workflow
from coding_workflow.github.labels import load_catalog


class LabelCatalogTest(unittest.TestCase):
    def test_exclusive_and_durable_catalogs_are_separate(self) -> None:
        catalog = load_catalog(load_workflow())
        self.assertIn("Spec_Running", catalog.exclusive_status)
        self.assertIn("Plan_Running", catalog.exclusive_status)
        self.assertIn("ongoing", catalog.durable_metadata)
        self.assertIn("Complexity_BugFix", catalog.durable_metadata)
        self.assertTrue(set(catalog.exclusive_status).isdisjoint(catalog.durable_metadata))
        self.assertNotIn("Complexity_BugFix", catalog.exclusive_status)
        self.assertNotIn("ongoing", catalog.exclusive_status)


if __name__ == "__main__":
    unittest.main()
