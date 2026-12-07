from __future__ import annotations

import unittest

from coding_workflow.review.loop import judge_review, next_review_action


class ReviewRoundTest(unittest.TestCase):
    def test_no_blockers_passes_even_with_suggestions(self) -> None:
        result = judge_review({"approved": True, "blockers": [], "suggestions": ["nits"], "questions": []}, n=1)
        self.assertTrue(result["approved"])
        self.assertEqual(result["n"], 1)
        self.assertEqual(result["suggestions"], ["nits"])

    def test_blockers_fail_until_third_round(self) -> None:
        result = judge_review({"approved": False, "blockers": ["missing AC"], "suggestions": [], "questions": []}, n=2)
        self.assertFalse(result["approved"])
        self.assertEqual(next_review_action(result, used=2), "fix")
        self.assertEqual(next_review_action(result, used=3), "blocked")


if __name__ == "__main__":
    unittest.main()
