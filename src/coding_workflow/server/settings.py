"""Server settings derived from workflow.yaml plus coding-workflow defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass

from coding_workflow.config import label_catalog, load_workflow
from coding_workflow.slots import slot_model

# Separate from the existing workflow_server (8765 / aac/.run/server.lock)
# so this backend can come up before stages migrate.
DEFAULT_HEALTH_PORT = 8766


@dataclass(frozen=True)
class HealerSettings:
    enabled: bool
    poll_sec: int
    orch_fix: str
    model: str


@dataclass(frozen=True)
class ServerSettings:
    max_jobs: int
    issue_poll_sec: int
    pr_poll_sec: int
    health_port: int
    healer: HealerSettings
    github_repo: str
    github_base: str
    ready_label: str
    exclusive_status: tuple[str, ...]
    durable_metadata: tuple[str, ...]


def healer_settings(cfg: dict | None = None) -> HealerSettings:
    workflow = cfg if cfg is not None else load_workflow()
    raw = workflow.get("healer") or {}
    orch_fix = str(raw.get("orch_fix") or "propose").strip().lower()
    if orch_fix not in {"off", "propose", "auto"}:
        orch_fix = "propose"
    model = raw.get("model") or slot_model(workflow, "A")
    return HealerSettings(
        enabled=bool(raw.get("enabled", True)),
        poll_sec=int(raw.get("poll_sec") or 90),
        orch_fix=orch_fix,
        model=str(model),
    )


def server_settings(cfg: dict | None = None, *, health_port: int | None = None) -> ServerSettings:
    workflow = cfg if cfg is not None else load_workflow()
    github = workflow.get("github") or {}
    labels = github.get("labels") or {}
    env_port = os.environ.get("CODING_WORKFLOW_HEALTH_PORT", "").strip()
    port = health_port
    if port is None and env_port:
        port = int(env_port)
    if port is None:
        port = DEFAULT_HEALTH_PORT
    catalog = label_catalog(workflow)
    return ServerSettings(
        max_jobs=int(github.get("max_jobs") or 1),
        issue_poll_sec=int(github.get("issue_poll_sec") or 60),
        pr_poll_sec=int(github.get("pr_poll_sec") or 30),
        health_port=int(port),
        healer=healer_settings(workflow),
        github_repo=str(github.get("repo") or ""),
        github_base=str(github.get("base") or "dev"),
        ready_label=str(labels.get("ready") or "Ready"),
        exclusive_status=tuple(catalog["exclusive_status"]),
        durable_metadata=tuple(catalog["durable_metadata"]),
    )
