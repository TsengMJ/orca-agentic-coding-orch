from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from coding_workflow.workflows.spec.loop import generate_spec


class IncompleteIssueSpecTest(unittest.TestCase):
    def test_incomplete_issue_still_writes_required_fields(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "spec.md"
            generate_spec(
                path,
                issue={"id": 9, "title": "", "body": "", "comments": []},
                pr_comments=[],
            )
            text = path.read_text(encoding="utf-8")
            for heading in ("目標", "範圍", "驗收", "失敗", "未決問題"):
                self.assertIn(heading, text)


if __name__ == "__main__":
    unittest.main()
