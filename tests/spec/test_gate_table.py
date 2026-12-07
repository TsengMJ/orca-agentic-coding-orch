from __future__ import annotations

import unittest

from coding_workflow.workflows.spec.gate import decide_gate


class GateTableTest(unittest.TestCase):
    def test_auto_advance_only_for_low_intervention_without_questions(self) -> None:
        low = decide_gate(level="BugFix", open_questions=[], review_passed=True, blocked=False)
        self.assertTrue(low["auto_advance"])
        self.assertEqual(low["conclusion"], "auto_advance")
        high = decide_gate(level="NewFeature", open_questions=[], review_passed=True, blocked=False)
        self.assertFalse(high["auto_advance"])
        asked = decide_gate(level="BugFix", open_questions=["目標不清"], review_passed=True, blocked=False)
        self.assertFalse(asked["auto_advance"])


if __name__ == "__main__":
    unittest.main()
