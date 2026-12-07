from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from coding_workflow.jobs import JobRegistry
from coding_workflow.server.dispatcher import Dispatcher
from coding_workflow.server.health import health_payload, start_health_server
from coding_workflow.server.lock import acquire_lock, read_lock_pid
from coding_workflow.server.restart import server_command
from coding_workflow.server.scheduler import Heartbeats, run_once
from coding_workflow.server.settings import DEFAULT_HEALTH_PORT, server_settings
from coding_workflow.server.supervisor import run_server


class ServerSettingsTest(unittest.TestCase):
    def test_default_health_port_is_separate_from_legacy_server(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "CODING_WORKFLOW_HEALTH_PORT"}
        with mock.patch.dict(os.environ, env, clear=True):
            settings = server_settings()
        self.assertEqual(DEFAULT_HEALTH_PORT, 8766)
        self.assertEqual(settings.health_port, 8766)
        self.assertGreaterEqual(settings.max_jobs, 1)

    def test_health_port_env_override(self) -> None:
        with mock.patch.dict(os.environ, {"CODING_WORKFLOW_HEALTH_PORT": "8799"}):
            settings = server_settings()
        self.assertEqual(settings.health_port, 8799)


class LockTest(unittest.TestCase):
    def test_second_lock_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "coding_workflow.lock"
            first = acquire_lock(path)
            try:
                self.assertEqual(read_lock_pid(path), os.getpid())
                with self.assertRaises(SystemExit):
                    acquire_lock(path)
            finally:
                first.close()


class HealthAndOnceTest(unittest.TestCase):
    def test_health_payload_and_http(self) -> None:
        registry = JobRegistry(1)
        dispatcher = Dispatcher(registry)
        settings = server_settings(health_port=0)
        heartbeats = Heartbeats()
        heartbeats.mark("issue")
        payload = health_payload(registry, dispatcher, settings, heartbeats)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["service"], "coding-workflow")
        self.assertEqual(payload["dispatcher"]["migrated"], ["spec"])

        server = start_health_server(
            "127.0.0.1",
            0,
            lambda: health_payload(registry, dispatcher, settings, heartbeats),
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(body["ok"])
            self.assertEqual(body["service"], "coding-workflow")
        finally:
            server.shutdown()
            server.server_close()

    def test_run_once_does_not_touch_github(self) -> None:
        registry = JobRegistry(1)
        dispatcher = Dispatcher(registry)
        settings = server_settings()
        heartbeats = Heartbeats()
        from tests.fakes.github import FakeGitHub

        ticks = run_once(dispatcher, settings, heartbeats, github=FakeGitHub())
        self.assertEqual(ticks["issue"]["reason"], "recovered-and-claimed")
        self.assertEqual(ticks["issue"]["started"], 0)
        self.assertIn("issue", heartbeats.snapshot())

    def test_cli_once_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            lock = Path(td) / "coding_workflow.lock"
            with mock.patch("coding_workflow.server.supervisor.acquire_lock", side_effect=lambda: acquire_lock(lock)):
                from tests.fakes.github import FakeGitHub

                gh = FakeGitHub()
                code = run_server(once=True, github=gh)
        self.assertEqual(code, 0)


class RestartCommandTest(unittest.TestCase):
    def test_server_command_uses_module_entry(self) -> None:
        cmd = server_command()
        self.assertEqual(cmd[-2:], ["-m", "coding_workflow.server"])
        self.assertNotIn("workflow_server.py", " ".join(cmd))


if __name__ == "__main__":
    unittest.main()
