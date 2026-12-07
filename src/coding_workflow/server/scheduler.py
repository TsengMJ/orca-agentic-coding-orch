"""Cron loops for the coding workflow server.

GitHub intake recovers ongoing work first, then claims Ready issues.
Heartbeats still tick so health can show the control plane is alive.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from coding_workflow.github.issues import claim_issue, is_claimed, is_ready, list_open_issues, read_issue
from coding_workflow.github.labels import load_catalog
from coding_workflow.github.pulls import matching_prs, set_workflow_status, workflow_status
from coding_workflow.jobs import JobRegistry
from coding_workflow.paths import issue_run_id, pr_run_id, run_dir
from coding_workflow.server.dispatcher import Dispatcher
from coding_workflow.server.settings import ServerSettings
from coding_workflow.state import ensure_run_dirs, load_github_json, write_github_json, write_state
from coding_workflow.workflows.spec.publish import recover_publish

TERMINAL_STATUSES = {
    "Spec_Done",
    "Spec_Approved",
    "Spec_Blocked",
    "Plan_Running",
    "Abort",
}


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


def list_ongoing_issues(client: object) -> list[dict]:
    return [issue for issue in list_open_issues(client) if is_claimed(list(issue.get("labels") or []))]


def recover_half_claims(client: object) -> list[dict]:
    """Find open issues whose Ready label is gone but ongoing was never written."""
    recovered: list[dict] = []
    for issue in list_open_issues(client):
        labels = list(issue.get("labels") or [])
        if "Ready" in labels or "ongoing" in labels:
            continue
        recovered.append(claim_issue(client, int(issue["id"])))
    return recovered


def _block_pr(client: object, number: int, reason: str) -> None:
    try:
        set_workflow_status(client, number, "Spec_Blocked")
    except Exception:
        client.set_pull_labels(number, ["Spec_Blocked"])  # type: ignore[attr-defined]
    add = getattr(client, "add_pull_comment", None)
    if callable(add):
        add(number, f"## Spec 進度衝突\n**結果：** {reason}\n**下一步：** 人工確認對應關係後再決定是否放行\n", kind="system_substage")


def _complexity_labels(pr: dict) -> list[str]:
    return [name for name in pr.get("labels") or [] if str(name).startswith("Complexity_")]


def keep_existing_complexity(pr: dict) -> str | None:
    labels = _complexity_labels(pr)
    if len(labels) > 1:
        return None
    return labels[0] if labels else ""


def decide_recovery(*, status: str | None, live_pid: bool) -> str:
    """Platform labels win over local checkpoints."""
    if status in TERMINAL_STATUSES:
        return "wait"
    if live_pid:
        return "attach"
    if status in {None, "Spec_Running"}:
        return "resume"
    return "blocked"


def recover_ongoing(
    client: object,
    *,
    repo: str,
    registry: JobRegistry | None = None,
    stored_pr: dict[int, int] | None = None,
    dispatcher: Dispatcher | None = None,
) -> list[dict]:
    results: list[dict] = []
    stored_pr = stored_pr or {}
    for issue in list_ongoing_issues(client):
        issue_id = int(issue["id"])
        cache = load_github_json(run_dir(pr_run_id(repo, stored_pr[issue_id]))) if issue_id in stored_pr else {}
        if not cache:
            cache = load_github_json(run_dir(issue_run_id(repo, issue_id)))
        matches = matching_prs(client, issue_id, include_closed=True)
        open_matches = [pr for pr in matches if pr.get("state") == "open"]
        if len(open_matches) > 1:
            for pr in open_matches:
                _block_pr(client, int(pr["number"]), "兩張進行中 PR 都指向同一 Issue")
            results.append({"issue_id": issue_id, "action": "blocked", "reason": "duplicate-pr"})
            continue
        pr = open_matches[0] if open_matches else None
        stored_number = stored_pr.get(issue_id) or cache.get("pr")
        if pr is None and stored_number:
            try:
                stored = client.get_pull(int(stored_number))  # type: ignore[attr-defined]
            except Exception:
                stored = None
            if stored and stored.get("state") != "open":
                _block_pr(client, int(stored["number"]), "對應 PR 已關閉")
                results.append({"issue_id": issue_id, "action": "blocked", "reason": "closed-pr"})
                continue
            pr = stored
        if pr is None:
            published = recover_publish(client, issue_id, repo=repo)
            pr = published["pr"]
            results.append(
                {
                    "issue_id": issue_id,
                    "action": "published",
                    "pr": int(pr["number"]),
                    "dispatch": "spec",
                }
            )
            if dispatcher is not None and dispatcher.registry.can_start():
                run_id = published["run_id"]
                dispatcher.dispatch_spec(issue_id=issue_id, run_id=run_id, log=run_dir(run_id) / "spec.log")
            continue
        run_id = pr_run_id(repo, int(pr["number"]))
        write_github_json(
            ensure_run_dirs(run_id)["run"],
            repo=repo,
            issue=issue_id,
            pr=int(pr["number"]),
            branch=pr.get("branch") or cache.get("branch") or "",
            run_id=run_id,
        )
        status = None
        try:
            status = workflow_status(pr, load_catalog())
        except RuntimeError:
            _block_pr(client, int(pr["number"]), "工作流狀態不唯一")
            results.append({"issue_id": issue_id, "action": "blocked", "reason": "status-conflict"})
            continue
        complexity = keep_existing_complexity(pr)
        if complexity is None:
            _block_pr(client, int(pr["number"]), "複雜度標籤不唯一")
            results.append({"issue_id": issue_id, "action": "blocked", "reason": "complexity-conflict"})
            continue
        key = f"spec:{run_id}"
        live = bool(registry is not None and registry.living_pid(key))
        decision = decide_recovery(status=status, live_pid=live)
        if decision == "wait":
            results.append({"issue_id": issue_id, "action": "wait", "status": status, "pr": int(pr["number"])})
            continue
        if decision == "attach":
            results.append({"issue_id": issue_id, "action": "attach", "pr": int(pr["number"]), "run_id": run_id})
            continue
        if decision == "blocked":
            _block_pr(client, int(pr["number"]), "無法安全判斷下一步")
            results.append({"issue_id": issue_id, "action": "blocked", "reason": "unsafe-next-step"})
            continue
        item = {
            "issue_id": issue_id,
            "action": "resume",
            "pr": int(pr["number"]),
            "dispatch": "spec",
            "complexity": complexity[0] if complexity else "",
            "run_id": run_id,
        }
        results.append(item)
        if dispatcher is not None and dispatcher.registry.can_start():
            dispatcher.dispatch_spec(issue_id=issue_id, run_id=run_id, log=run_dir(run_id) / "spec.log")
    return results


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
        "order": ["recover", "claim"],
    }
    if "spec" not in dispatcher.migrated():
        return {**base, "reason": "waiting-for-stage-migration"}
    if client is None:
        return {**base, "reason": "github-unavailable"}
    if not ensure_ok:
        return {**base, "reason": "label-ensure-failed"}
    recover_half_claims(client)
    # Recovery of ongoing work always runs before a new Ready claim.
    recovered = recover_ongoing(
        client,
        repo=settings.github_repo,
        registry=dispatcher.registry,
        dispatcher=dispatcher,
    )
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
        "started": started + sum(1 for item in recovered if item.get("dispatch") == "spec"),
        "claimed": [int(item["id"]) for item in claimed],
        "recovered": recovered,
        "run_ids": run_ids,
        "reason": "recovered-and-claimed",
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
