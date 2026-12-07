"""Process supervisor: lock, signals, health, cron threads."""

from __future__ import annotations

import argparse
import json
import signal
import threading
from collections.abc import Callable
from pathlib import Path

from coding_workflow.config import load_workflow
from coding_workflow.github.client import LiveGitHub
from coding_workflow.github.labels import ensure_labels, load_catalog
from coding_workflow.jobs import JobRegistry
from coding_workflow.paths import CONFIG_PATH
from coding_workflow.server.dispatcher import Dispatcher
from coding_workflow.server.health import health_payload, start_health_server
from coding_workflow.server.lock import acquire_lock
from coding_workflow.server.scheduler import Heartbeats, cron_loop, idle_tick, issue_tick, pr_tick, run_once
from coding_workflow.server.settings import server_settings


def _restart_dead_threads(
    stop: threading.Event,
    starters: dict[str, Callable[[], None]],
    threads: dict[str, threading.Thread],
) -> None:
    while not stop.wait(2.0):
        for name, starter in starters.items():
            thread = threads.get(name)
            if thread is not None and thread.is_alive():
                continue
            print(f"restarting cron thread {name}", flush=True)
            thread = threading.Thread(target=starter, daemon=True, name=name)
            threads[name] = thread
            thread.start()


def run_server(
    *,
    once: bool = False,
    health_port: int | None = None,
    config: Path | None = None,
    github: object | None = None,
) -> int:
    cfg = load_workflow(config or CONFIG_PATH)
    settings = server_settings(cfg, health_port=health_port)
    lock = acquire_lock()
    registry = JobRegistry(settings.max_jobs)
    dispatcher = Dispatcher(registry)
    heartbeats = Heartbeats()
    stop = threading.Event()
    client = github or LiveGitHub(settings.github_repo)
    catalog = ensure_labels(client, load_catalog(cfg))
    ensure_state = {"ensure_ok": catalog.ensure_ok, "last_error": catalog.last_error}

    def handle_sig(_signum: int, _frame: object) -> None:
        stop.set()

    signal.signal(signal.SIGINT, handle_sig)
    signal.signal(signal.SIGTERM, handle_sig)

    try:
        if once:
            ticks = run_once(
                dispatcher,
                settings,
                heartbeats,
                github=client,
                ensure_ok=catalog.ensure_ok,
            )
            if not catalog.ensure_ok:
                ticks["ensure"] = {
                    "ensure_ok": False,
                    "last_error": catalog.last_error,
                    "reason": "label-ensure-failed",
                }
            print(
                json.dumps(
                    {
                        "ok": True,
                        "service": "coding-workflow",
                        "mode": "once",
                        "ensure_ok": catalog.ensure_ok,
                        "last_error": catalog.last_error,
                        "settings": {
                            "max_jobs": settings.max_jobs,
                            "health_port": settings.health_port,
                            "issue_poll_sec": settings.issue_poll_sec,
                            "pr_poll_sec": settings.pr_poll_sec,
                        },
                        "ticks": ticks,
                    },
                    indent=2,
                )
            )
            return 0

        payload = lambda: health_payload(
            registry,
            dispatcher,
            settings,
            heartbeats,
            ensure_ok=ensure_state["ensure_ok"],
            last_error=ensure_state["last_error"],
        )
        health = start_health_server("127.0.0.1", settings.health_port, payload)
        threading.Thread(target=health.serve_forever, daemon=True, name="health").start()

        def issue_starter() -> None:
            cron_loop(
                "issue",
                settings.issue_poll_sec,
                lambda: issue_tick(dispatcher, settings, client, ensure_ok=ensure_state["ensure_ok"]),
                stop,
                heartbeats,
            )

        def pr_starter() -> None:
            cron_loop(
                "pr",
                settings.pr_poll_sec,
                lambda: pr_tick(client, dispatcher),
                stop,
                heartbeats,
            )

        def healer_starter() -> None:
            cron_loop(
                "healer",
                settings.healer.poll_sec,
                lambda: idle_tick("healer", dispatcher),
                stop,
                heartbeats,
            )

        starters = {"issue-cron": issue_starter, "pr-cron": pr_starter}
        if settings.healer.enabled:
            starters["healer-cron"] = healer_starter

        threads: dict[str, threading.Thread] = {}
        for name, starter in starters.items():
            thread = threading.Thread(target=starter, daemon=True, name=name)
            threads[name] = thread
            thread.start()
        threading.Thread(
            target=_restart_dead_threads,
            args=(stop, starters, threads),
            daemon=True,
            name="cron-watch",
        ).start()

        print(
            f"coding-workflow server up health=http://127.0.0.1:{settings.health_port}/health "
            f"max_jobs={settings.max_jobs} migrated={list(dispatcher.migrated())} "
            f"healer={settings.healer.enabled}",
            flush=True,
        )
        while not stop.is_set():
            stop.wait(1.0)
        health.shutdown()
        return 0
    finally:
        lock.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Coding workflow backend server")
    parser.add_argument("--once", action="store_true", help="Run each cron once and exit")
    parser.add_argument("--health-port", type=int, default=None)
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    return run_server(once=args.once, health_port=args.health_port, config=args.config)
