from __future__ import annotations

import unittest

from coding_workflow.jobs import JobRegistry
from coding_workflow.server.dispatcher import Dispatcher
from coding_workflow.server.scheduler import issue_tick
from coding_workflow.server.settings import server_settings
from tests.fakes.github import FakeGitHub


class RecoverBeforeClaimTest(unittest.TestCase):
    def test_ongoing_recovery_runs_before_new_ready_claim(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(1, title="in flight", labels=["ongoing"])
        gh.add_issue(2, title="new work", labels=["Ready"])
        dispatcher = Dispatcher(JobRegistry(1), spawn=lambda *a, **k: type("P", (), {"pid": 1, "poll": lambda self: 0})())
        tick = issue_tick(dispatcher, server_settings(), gh, ensure_ok=True)
        self.assertEqual(tick.get("order"), ["recover", "claim"])
        self.assertIn("ongoing", gh.get_issue(1)["labels"])


if __name__ == "__main__":
    unittest.main()
