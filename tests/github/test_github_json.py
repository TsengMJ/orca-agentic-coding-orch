from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from coding_workflow.state import load_github_json, write_github_json


class GithubJsonTest(unittest.TestCase):
    def test_github_json_cache_fields(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            run_dir = Path(td)
            write_github_json(
                run_dir,
                repo="TsengMJ/agentic_wallet",
                issue=7,
                pr=3,
                branch="fix/login",
                run_id="TsengMJ-agentic_wallet-pr-3",
            )
            data = load_github_json(run_dir)
            self.assertEqual(data["repo"], "TsengMJ/agentic_wallet")
            self.assertEqual(data["issue"], 7)
            self.assertEqual(data["pr"], 3)
            self.assertEqual(data["branch"], "fix/login")
            self.assertEqual(data["run_id"], "TsengMJ-agentic_wallet-pr-3")
            raw = json.loads((run_dir / "github.json").read_text(encoding="utf-8"))
            self.assertEqual(raw["run_id"], data["run_id"])


if __name__ == "__main__":
    unittest.main()
