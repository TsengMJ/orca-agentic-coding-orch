from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from coding_workflow.jobs import JobRegistry
from coding_workflow.server.dispatcher import Dispatcher, WorkflowNotMigrated
from coding_workflow.server.scheduler import handle_human_gate
from tests.fakes.github import FakeGitHub


class PlanNotMigratedTest(unittest.TestCase):
    def test_plan_dispatch_fails_closed_without_old_scripts(self) -> None:
        spawn_calls: list[str] = []

        def spawn(name, args, log):
            spawn_calls.append(name)
            raise AssertionError("unmigrated plan must not spawn")

        dispatcher = Dispatcher(JobRegistry(1), spawn=spawn)
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Spec_Approved", "Complexity_NewFeature"])
        result = handle_human_gate(gh, 3, dispatcher=dispatcher)
        self.assertEqual(result["action"], "accept")
        self.assertIn(gh.get_pull(3)["labels"][0], {"Spec_Approved", "Plan_Running"})
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(WorkflowNotMigrated):
                dispatcher.dispatch("plan", "run-1", log=Path(td) / "plan.log")
        self.assertEqual(spawn_calls, [])


if __name__ == "__main__":
    unittest.main()
