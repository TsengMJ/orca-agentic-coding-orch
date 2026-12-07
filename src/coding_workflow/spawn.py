"""Detach workflow processes so they outlive the server."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from coding_workflow.paths import ROOT, SRC_PATH
from coding_workflow.workflows.registry import module_name


def workflow_env(base: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(base or os.environ)
    src = str(SRC_PATH)
    current = env.get("PYTHONPATH", "")
    parts = [p for p in current.split(os.pathsep) if p]
    if src not in parts:
        env["PYTHONPATH"] = os.pathsep.join([src, *parts]) if parts else src
    env.setdefault("PYTHONUNBUFFERED", "1")
    return env


def workflow_command(name: str, args: list[str] | None = None) -> list[str]:
    """Launch a workflow module. Stage scripts under scripts/ are not used here."""
    cmd = [
        "uv",
        "run",
        "--with",
        "pyyaml",
        "python",
        "-m",
        module_name(name),
    ]
    if args:
        cmd.extend(args)
    return cmd


def spawn_workflow(
    name: str,
    args: list[str],
    *,
    log: Path,
    cwd: Path | None = None,
) -> subprocess.Popen[str]:
    """Start a workflow via `uv run python -m` with a new session.

    Using `sys.executable` from a temporary uv env can vanish after the parent
    exits; `uv run` keeps a durable interpreter for detached jobs.
    """
    log.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        workflow_command(name, args),
        cwd=cwd or ROOT,
        env=workflow_env(),
        stdout=log.open("a", encoding="utf-8"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
        text=True,
    )
