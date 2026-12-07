from __future__ import annotations

import inspect
import unittest

from coding_workflow.server import dispatcher, scheduler, supervisor
from coding_workflow.spawn import workflow_command
from coding_workflow.workflows.spec import __main__ as spec_main


class NewRuntimeOnlyTest(unittest.TestCase):
    def test_new_control_plane_does_not_call_old_server_or_spec_entry(self) -> None:
        sources = [
            inspect.getsource(dispatcher),
            inspect.getsource(scheduler),
            inspect.getsource(supervisor),
            inspect.getsource(spec_main),
        ]
        joined = "\n".join(sources)
        self.assertNotIn("scripts/workflow_server.py", joined)
        self.assertNotIn("s1_spec_loop.py", joined)
        cmd = workflow_command("spec", ["--run-id", "r1", "--issue", "1"])
        self.assertEqual(cmd[6], "coding_workflow.workflows.spec")
        self.assertNotIn("scripts/", " ".join(cmd))
        self.assertIn("pr_tick", inspect.getsource(supervisor))
        self.assertNotIn('idle_tick("pr"', inspect.getsource(supervisor))


if __name__ == "__main__":
    unittest.main()
