"""Cursor agent calls for Spec generate/review. Tests use skip fixtures."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


def skip_agents() -> bool:
    return os.environ.get("CODING_WORKFLOW_SKIP_AGENTS") == "1"


def call_agent(model: str, prompt: str, *, timeout_sec: int = 480, cwd: Path | None = None) -> str:
    if skip_agents():
        return ""
    cmd = [
        "cursor",
        "agent",
        "-p",
        "--model",
        model,
        "--output-format",
        "text",
        "--force",
        prompt,
    ]
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "agent failed")
    return proc.stdout
