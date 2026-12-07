"""Local health HTTP endpoint for the coding workflow server."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

from coding_workflow.jobs import JobRegistry
from coding_workflow.server.dispatcher import Dispatcher
from coding_workflow.server.scheduler import Heartbeats
from coding_workflow.server.settings import ServerSettings


def health_payload(
    registry: JobRegistry,
    dispatcher: Dispatcher,
    settings: ServerSettings,
    heartbeats: Heartbeats,
    ensure_ok: bool = True,
    last_error: str = "",
) -> dict:
    return {
        "ok": True,
        "service": "coding-workflow",
        "ensure_ok": ensure_ok,
        "last_error": last_error,
        "jobs": registry.living(),
        "max_jobs": registry.max_jobs,
        "pids": registry.snapshot(),
        "heartbeats": heartbeats.snapshot(),
        "dispatcher": {
            "registered": list(dispatcher.registered()),
            "migrated": list(dispatcher.migrated()),
        },
        "healer": {
            "enabled": settings.healer.enabled,
            "orch_fix": settings.healer.orch_fix,
            "poll_sec": settings.healer.poll_sec,
        },
        "github": {
            "repo": settings.github_repo,
            "base": settings.github_base,
            "ready": settings.ready_label,
        },
    }


def make_health_handler(
    payload_fn: Callable[[], dict],
) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if self.path not in {"/health", "/health/"}:
                self.send_response(404)
                self.end_headers()
                return
            body = json.dumps(payload_fn()).encode("utf-8")
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:  # noqa: A003
            return

    return Handler


def start_health_server(host: str, port: int, payload_fn: Callable[[], dict]) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_health_handler(payload_fn))
    return server
