from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from coding_workflow.workflows.spec.loop import generate_spec


class GenerateSpecTest(unittest.TestCase):
    def test_spec_uses_body_and_comments_in_traditional_chinese(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "spec.md"
            generate_spec(
                path,
                issue={
                    "id": 3,
                    "title": "匯出",
                    "body": "要匯出餘額",
                    "comments": [{"author": "mj", "body": "必須含 CSV", "created_at": "t", "kind": "human"}],
                },
                pr_comments=[],
            )
            text = path.read_text(encoding="utf-8")
            self.assertIn("目標", text)
            self.assertIn("要匯出餘額", text)
            self.assertIn("必須含 CSV", text)
            self.assertTrue(any("\u4e00" <= ch <= "\u9fff" for ch in text))

    def test_no_comments_are_noted(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "spec.md"
            generate_spec(
                path,
                issue={"id": 3, "title": "匯出", "body": "要匯出餘額", "comments": []},
                pr_comments=[],
            )
            self.assertIn("未發現補充留言", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
