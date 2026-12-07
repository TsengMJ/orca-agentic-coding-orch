from __future__ import annotations

import unittest

from coding_workflow.workflows.spec.loop import models_are_distinct


class SameModelRejectTest(unittest.TestCase):
    def test_same_models_are_rejected(self) -> None:
        cfg = {"stage_models": {"spec": {"A": "composer-2.5", "B": "composer-2.5"}}}
        self.assertFalse(models_are_distinct(cfg))

    def test_different_models_are_allowed(self) -> None:
        cfg = {"stage_models": {"spec": {"A": "composer-2.5", "B": "grok-4.7"}}}
        self.assertTrue(models_are_distinct(cfg))


if __name__ == "__main__":
    unittest.main()
