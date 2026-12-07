from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from coding_workflow.jobs import JobRegistry
from coding_workflow.server.dispatcher import Dispatcher, WorkflowNotMigrated


class DispatcherTest(unittest.TestCase):
    def test_registered_workflows_match_stage_names(self) -> None:
        dispatcher = Dispatcher(JobRegistry(1))
        self.assertEqual(
            dispatcher.registered(),
            ("spec", "plan", "acceptance", "implement", "audit"),
        )
        self.assertEqual(dispatcher.migrated(), ("spec",))

    def test_unknown_workflow_fails_closed(self) -> None:
        dispatcher = Dispatcher(JobRegistry(1))
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                dispatcher.dispatch("qa", "run-1", log=Path(td) / "qa.log")

    def test_unmigrated_workflow_does_not_spawn_scripts(self) -> None:
        spawn = mock.Mock()
        dispatcher = Dispatcher(JobRegistry(1), spawn=spawn)
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(WorkflowNotMigrated):
                dispatcher.dispatch("plan", "run-1", log=Path(td) / "plan.log")
        spawn.assert_not_called()

    def test_job_registry_respects_max_jobs(self) -> None:
        registry = JobRegistry(max_jobs=1)

        class FakeProc:
            def __init__(self, code: int | None) -> None:
                self._code = code
                self.pid = 1

            def poll(self) -> int | None:
                return self._code

        registry.add("a", FakeProc(None))  # type: ignore[arg-type]
        self.assertFalse(registry.can_start())
        registry.add("b-done", FakeProc(0))  # type: ignore[arg-type]
        self.assertEqual(registry.living(), 1)
        self.assertFalse(registry.can_start())


if __name__ == "__main__":
    unittest.main()
