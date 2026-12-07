from __future__ import annotations

import unittest

from coding_workflow.server.scheduler import observe_gate
from tests.fakes.github import FakeGitHub


class ObservableGateTest(unittest.TestCase):
    def test_gate_observation_exposes_grade_questions_and_wait(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(
            3,
            issue_id=1,
            labels=["Spec_Done", "Complexity_NewFeature"],
            comments=[
                {
                    "author": "coding-workflow",
                    "body": "## Spec 對抗 · 第 1/3 輪\n**結果：** 通過\n",
                    "created_at": "t",
                    "kind": "review_round",
                }
            ],
        )
        view = observe_gate(
            gh,
            3,
            spec_path="aac/docs/repo-pr-3/spec.md",
            level="NewFeature",
            open_questions=["範圍未定"],
        )
        self.assertEqual(view["spec_path"], "aac/docs/repo-pr-3/spec.md")
        self.assertEqual(view["level"], "NewFeature")
        self.assertEqual(view["complexity_label"], "Complexity_NewFeature")
        self.assertEqual(view["open_questions"], ["範圍未定"])
        self.assertEqual(view["review_n"], 1)
        self.assertEqual(view["next"], "wait_human")


if __name__ == "__main__":
    unittest.main()
