from __future__ import annotations

import unittest

from coding_workflow.review.comments import format_review_comment, used_review_rounds
from coding_workflow.workflows.spec.loop import next_resume_review
from tests.fakes.github import FakeGitHub


class RecoverReviewBudgetTest(unittest.TestCase):
    def test_failed_first_round_resumes_at_second(self) -> None:
        body = format_review_comment(n=1, approved=False, blockers=["缺驗收"], suggestions=[])
        self.assertEqual(used_review_rounds([{"body": body}]), 1)
        self.assertEqual(next_resume_review([{"body": body}]), 2)

    def test_unparseable_review_is_not_zero(self) -> None:
        with self.assertRaises(RuntimeError):
            used_review_rounds([{"body": "## Spec 對抗 · 壞掉的留言"}])


if __name__ == "__main__":
    unittest.main()
