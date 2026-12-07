from __future__ import annotations

import unittest

from coding_workflow.jobs import JobRegistry
from coding_workflow.server.dispatcher import Dispatcher
from coding_workflow.server.health import health_payload
from coding_workflow.server.scheduler import Heartbeats
from coding_workflow.server.settings import server_settings


class HealthEnsureTest(unittest.TestCase):
    def test_health_exposes_ensure_result(self) -> None:
        registry = JobRegistry(1)
        dispatcher = Dispatcher(registry)
        settings = server_settings(health_port=0)
        heartbeats = Heartbeats()
        payload = health_payload(
            registry,
            dispatcher,
            settings,
            heartbeats,
            ensure_ok=False,
            last_error="ongoing",
        )
        self.assertFalse(payload["ensure_ok"])
        self.assertEqual(payload["last_error"], "ongoing")


if __name__ == "__main__":
    unittest.main()
