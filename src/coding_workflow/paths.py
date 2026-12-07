"""Repo and runtime paths for the coding workflow package.

Existing `aac/` runtime directories stay in place so live runs keep working
while stages migrate one at a time.
"""

from __future__ import annotations

import os
from pathlib import Path

_DEFAULT_ROOT = Path(__file__).resolve().parents[2]


def repo_root() -> Path:
    raw = os.environ.get("CODING_WORKFLOW_ROOT") or os.environ.get("AAC_ROOT")
    if raw:
        return Path(raw).expanduser().resolve()
    return _DEFAULT_ROOT


ROOT = repo_root()
CONFIG_PATH = ROOT / "config" / "workflow.yaml"
SRC_PATH = ROOT / "src"
RUNTIME_DIRNAME = "aac"


def runtime_root(root: Path | None = None) -> Path:
    return (root or ROOT) / RUNTIME_DIRNAME


def run_dir(run_id: str, root: Path | None = None) -> Path:
    return runtime_root(root) / ".run" / run_id


def docs_dir(run_id: str, root: Path | None = None) -> Path:
    return runtime_root(root) / "docs" / run_id


def lock_path(root: Path | None = None) -> Path:
    return runtime_root(root) / ".run" / "coding_workflow.lock"


def issue_run_id(repo: str, issue: int) -> str:
    slug = repo.replace("/", "-")
    return f"{slug}-issue-{issue}"


def pr_run_id(repo: str, pr: int) -> str:
    slug = repo.replace("/", "-")
    return f"{slug}-pr-{pr}"


def relocate_run(old_id: str, new_id: str, root: Path | None = None) -> None:
    base = root or ROOT
    pairs = (
        (docs_dir(old_id, base), docs_dir(new_id, base)),
        (run_dir(old_id, base), run_dir(new_id, base)),
    )
    for src, dest in pairs:
        if dest.exists():
            raise FileExistsError(f"relocate target already exists: {dest}")
    for src, dest in pairs:
        if src.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            src.rename(dest)
