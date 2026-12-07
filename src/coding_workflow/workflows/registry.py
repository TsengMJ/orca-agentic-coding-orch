"""Workflow names registered with the coding workflow server."""

from __future__ import annotations

import importlib.util

WORKFLOWS = ("spec", "plan", "acceptance", "implement", "audit")


def module_name(name: str) -> str:
    if name not in WORKFLOWS:
        raise ValueError(f"unknown workflow: {name}")
    return f"coding_workflow.workflows.{name}"


def is_migrated(name: str) -> bool:
    """True when the workflow has an executable entry module."""
    try:
        spec = importlib.util.find_spec(f"{module_name(name)}.__main__")
    except ModuleNotFoundError:
        return False
    return spec is not None


def migrated() -> tuple[str, ...]:
    return tuple(name for name in WORKFLOWS if is_migrated(name))
