from __future__ import annotations

import unittest

from coding_workflow.review.comments import format_review_comment, parse_review_rounds


class CommentGrammarTest(unittest.TestCase):
    def test_review_comment_round_trip(self) -> None:
        body = format_review_comment(n=1, approved=False, blockers=["缺驗收"], suggestions=[])
        self.assertIn("## Spec 對抗 · 第 1/3 輪", body)
        self.assertIn("未通過", body)
        rounds = parse_review_rounds([{"body": body}])
        self.assertEqual(rounds[0]["n"], 1)
        self.assertFalse(rounds[0]["approved"])


if __name__ == "__main__":
    unittest.main()
