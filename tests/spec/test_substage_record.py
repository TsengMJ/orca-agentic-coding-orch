from __future__ import annotations

import unittest

from coding_workflow.workflows.spec.loop import substage_complete


class SubstageRecordTest(unittest.TestCase):
    def test_missing_commit_or_comment_is_incomplete(self) -> None:
        self.assertFalse(substage_complete({"kind": "generate", "commit": "", "comment": "ok", "completed_at": "t"}))
        self.assertFalse(substage_complete({"kind": "generate", "commit": "abc", "comment": "", "completed_at": "t"}))
        self.assertTrue(
            substage_complete(
                {"kind": "generate", "commit": "abc", "comment": "已生成規格", "completed_at": "t"}
            )
        )


if __name__ == "__main__":
    unittest.main()
