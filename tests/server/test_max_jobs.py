from __future__ import annotations

import unittest

from coding_workflow.jobs import JobRegistry
from coding_workflow.server.dispatcher import Dispatcher
from coding_workflow.server.scheduler import issue_tick
from coding_workflow.server.settings import server_settings
from tests.fakes.github import FakeGitHub


class FakeProc:
    pid = 7

    def poll(self):
        return None


class MaxJobsTest(unittest.TestCase):
    def test_max_jobs_caps_concurrent_spec_starts(self) -> None:
        settings = server_settings()
        self.assertEqual(settings.max_jobs, 1)
        gh = FakeGitHub()
        gh.add_issue(1, title="one", labels=["Ready"])
        gh.add_issue(2, title="two", labels=["Ready"])
        registry = JobRegistry(settings.max_jobs)
        registry.add("busy", FakeProc())  # type: ignore[arg-type]
        dispatcher = Dispatcher(registry, spawn=lambda *a, **k: FakeProc())
        tick = issue_tick(dispatcher, settings, gh, ensure_ok=True)
        self.assertEqual(tick["started"], 0)
        self.assertFalse(registry.can_start())
        self.assertEqual(gh.get_issue(1)["labels"], ["Ready"])
        self.assertEqual(gh.get_issue(2)["labels"], ["Ready"])


if __name__ == "__main__":
    unittest.main()
