"""Commit Spec artifacts onto the product PR branch."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from coding_workflow.paths import ROOT, docs_dir


def product_checkout(repo: str, root: Path | None = None) -> Path:
    slug = repo.replace("/", "-")
    return (root or ROOT) / "aac" / ".product" / slug


def ensure_product_checkout(repo: str, root: Path | None = None) -> Path:
    checkout = product_checkout(repo, root)
    if (checkout / ".git").exists() or (checkout / ".git").is_file():
        return checkout
    checkout.parent.mkdir(parents=True, exist_ok=True)
    _git(checkout.parent, ["clone", f"git@github.com:{repo}.git", checkout.name])
    if not (checkout / ".git").exists() and not (checkout / ".git").is_file():
        raise RuntimeError(f"product checkout missing: {checkout}")
    return checkout


def commit_spec(
    *,
    repo: str,
    run_id: str,
    spec_path: Path,
    branch: str,
    message: str,
    root: Path | None = None,
    product_root: Path | None = None,
    push: bool = True,
) -> str:
    checkout = product_root or ensure_product_checkout(repo, root)
    if not (checkout / ".git").exists() and not (checkout / ".git").is_file():
        raise RuntimeError(f"product checkout missing: {checkout}")
    dest = checkout / "aac" / "docs" / run_id / "spec.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if spec_path.resolve() != dest.resolve():
        shutil.copyfile(spec_path, dest)
    _git(checkout, ["checkout", branch])
    _git(checkout, ["add", str(dest.relative_to(checkout))])
    status = _git(checkout, ["status", "--porcelain"])
    if status.strip():
        _git(checkout, ["commit", "-m", message])
    sha = _git(checkout, ["rev-parse", "HEAD"]).strip()
    if not sha:
        raise RuntimeError("spec commit produced no sha")
    if push:
        _git(checkout, ["push", "origin", f"HEAD:{branch}"])
    return sha


def _git(cwd: Path, args: list[str]) -> str:
    env = dict(os.environ)
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "git failed")
    return proc.stdout
