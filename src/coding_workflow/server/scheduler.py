"""Cron loops for the coding workflow server.

GitHub intake and stage dispatch stay idle until each workflow is migrated.
Heartbeats still tick so health can show the control plane is alive.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from coding_workflow.github.issues import claim_issue, is_ready, list_open_issues, read_issue
from coding_workflow.paths import issue_run_id, run_dir
from coding_workflow.server.dispatcher import Dispatcher
from coding_workflow.server.settings import ServerSettings
from coding_workflow.state import ensure_run_dirs, write_github_json, write_state


@dataclass
class Heartbeats:
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _times: dict[str, float] = field(default_factory=dict)

    def mark(self, name: str) -> None:
        with self._lock:
            self._times[name] = time.time()

    def snapshot(self) -> dict[str, float]:
        with self._lock:
            return dict(self._times)


def idle_tick(kind: str, dispatcher: Dispatcher) -> dict:
    return {
        "kind": kind,
        "started": 0,
        "registered": list(dispatcher.registered()),
        "migrated": list(dispatcher.migrated()),
        "reason": "waiting-for-stage-migration",
    }


def poll_ready_issues(client: object, *, max_jobs: int = 1) -> list[dict]:
    """Claim open Ready issues that are not already ongoing."""
    claimed: list[dict] = []
    issues = list_open_issues(client)
    for issue in issues:
        if len(claimed) >= max_jobs:
            break
        current = read_issue(client, int(issue["id"]))
        if not is_ready(current):
            continue
        claimed.append(claim_issue(client, int(current["id"])))
    return claimed


def persist_claim(repo: str, issue: dict) -> str:
    run_id = issue_run_id(repo, int(issue["id"]))
    dirs = ensure_run_dirs(run_id)
    write_state(dirs["run"], checkpoint="claimed", issue_id=int(issue["id"]), run_id=run_id)
    write_github_json(
        dirs["run"],
        repo=repo,
        issue=int(issue["id"]),
        pr=None,
        branch="",
        run_id=run_id,
    )
    return run_id


def issue_tick(
    dispatcher: Dispatcher,
    settings: ServerSettings,
    client: object | None,
    *,
    ensure_ok: bool = True,
) -> dict:
    base = {
        "kind": "issue",
        "started": 0,
        "registered": list(dispatcher.registered()),
        "migrated": list(dispatcher.migrated()),
        "claimed": [],
    }
    if "spec" not in dispatcher.migrated():
        return {**base, "reason": "waiting-for-stage-migration"}
    if client is None:
        return {**base, "reason": "github-unavailable"}
    if not ensure_ok:
        return {**base, "reason": "label-ensure-failed"}
    claimed = poll_ready_issues(client, max_jobs=settings.max_jobs)
    run_ids = [persist_claim(settings.github_repo, item) for item in claimed]
    started = 0
    for issue, run_id in zip(claimed, run_ids, strict=True):
        if not dispatcher.registry.can_start():
            break
        log = run_dir(run_id) / "spec.log"
        dispatcher.dispatch_spec(issue_id=int(issue["id"]), run_id=run_id, log=log)
        started += 1
    return {
        **base,
        "started": started,
        "claimed": [int(item["id"]) for item in claimed],
        "run_ids": run_ids,
        "reason": "dispatched-spec" if started else ("claimed-ready-issues" if claimed else "no-ready-issues"),
    }


def run_once(
    dispatcher: Dispatcher,
    settings: ServerSettings,
    heartbeats: Heartbeats,
    *,
    github: object | None = None,
    ensure_ok: bool = True,
) -> dict:
    if "spec" in dispatcher.migrated():
        ticks = {
            "issue": issue_tick(dispatcher, settings, github, ensure_ok=ensure_ok),
            "pr": idle_tick("pr", dispatcher),
        }
    else:
        ticks = {
            "issue": idle_tick("issue", dispatcher),
            "pr": idle_tick("pr", dispatcher),
        }
    heartbeats.mark("issue")
    heartbeats.mark("pr")
    if settings.healer.enabled:
        ticks["healer"] = idle_tick("healer", dispatcher)
        heartbeats.mark("healer")
    return ticks


def cron_loop(
    name: str,
    interval_sec: int,
    tick: Callable[[], None],
    stop: threading.Event,
    heartbeats: Heartbeats,
) -> None:
    while not stop.is_set():
        try:
            tick()
        except Exception as exc:  # noqa: BLE001
            print(f"{name} cron error: {exc}", flush=True)
        heartbeats.mark(name)
        stop.wait(interval_sec)
