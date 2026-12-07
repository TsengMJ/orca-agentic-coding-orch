from __future__ import annotations

import unittest

from coding_workflow.jobs import JobRegistry
from coding_workflow.server.scheduler import recover_ongoing
from tests.fakes.github import FakeGitHub


class FakeProc:
    def __init__(self) -> None:
        self.pid = 4242

    def poll(self) -> None:
        return None


class RecoverLivePidTest(unittest.TestCase):
    def test_live_detached_process_is_attached_not_redispatched(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, title="export", labels=["ongoing"])
        gh.add_pr(9, issue_id=5, body="Refs #5", labels=["Spec_Running"])
        registry = JobRegistry(1)
        registry.add("spec:TsengMJ-agentic_wallet-pr-9", FakeProc())  # type: ignore[arg-type]
        result = recover_ongoing(gh, repo="TsengMJ/agentic_wallet", registry=registry)
        self.assertTrue(any(item.get("action") == "attach" for item in result))
        self.assertFalse(any(item.get("dispatch") == "spec" for item in result))


if __name__ == "__main__":
    unittest.main()
