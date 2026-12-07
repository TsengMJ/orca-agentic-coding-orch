from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from coding_workflow.paths import relocate_run


class RunIdRelocateTest(unittest.TestCase):
    def test_relocates_docs_and_run_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            os.environ["CODING_WORKFLOW_ROOT"] = str(root)
            old = "repo-issue-4"
            new = "repo-pr-9"
            (root / "aac" / "docs" / old).mkdir(parents=True)
            (root / "aac" / ".run" / old).mkdir(parents=True)
            (root / "aac" / "docs" / old / "spec.md").write_text("spec", encoding="utf-8")
            relocate_run(old, new, root=root)
            self.assertTrue((root / "aac" / "docs" / new / "spec.md").is_file())
            self.assertTrue((root / "aac" / ".run" / new).is_dir())
            self.assertFalse((root / "aac" / "docs" / old).exists())

    def test_existing_destination_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            old = "repo-issue-4"
            new = "repo-pr-9"
            (root / "aac" / "docs" / old).mkdir(parents=True)
            (root / "aac" / ".run" / old).mkdir(parents=True)
            (root / "aac" / "docs" / new).mkdir(parents=True)
            with self.assertRaises(FileExistsError):
                relocate_run(old, new, root=root)


if __name__ == "__main__":
    unittest.main()
