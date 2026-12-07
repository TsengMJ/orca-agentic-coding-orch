"""The only spawn point for migrated workflows.

Until a stage is moved into `coding_workflow.workflows.<name>`, dispatch
fails closed instead of falling back to the old `scripts/sN_*.py` chain.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from coding_workflow.jobs import JobRegistry
from coding_workflow.spawn import spawn_workflow
from coding_workflow.workflows.registry import WORKFLOWS, is_migrated, migrated


class WorkflowNotMigrated(RuntimeError):
    def __init__(self, name: str) -> None:
        super().__init__(
            f"workflow {name!r} is registered but not migrated yet; "
            "dispatch fails closed and does not fall back to scripts/"
        )
        self.name = name


SpawnFn = Callable[..., object]


class Dispatcher:
    def __init__(
        self,
        registry: JobRegistry,
        *,
        spawn: SpawnFn | None = None,
    ) -> None:
        self.registry = registry
        self._spawn = spawn or spawn_workflow

    def registered(self) -> tuple[str, ...]:
        return WORKFLOWS

    def migrated(self) -> tuple[str, ...]:
        return migrated()

    def dispatch(
        self,
        name: str,
        run_id: str,
        args: list[str] | None = None,
        *,
        log: Path,
    ) -> object:
        if name not in WORKFLOWS:
            raise ValueError(f"unknown workflow: {name}")
        if not is_migrated(name):
            raise WorkflowNotMigrated(name)  # fail closed; do not call scripts/
        if not self.registry.can_start():
            raise RuntimeError(f"max_jobs={self.registry.max_jobs} reached; skip {name} {run_id}")
        extra = list(args or [])
        if "--run-id" not in extra:
            extra = ["--run-id", run_id, *extra]
        proc = self._spawn(name, extra, log=log)
        pid = getattr(proc, "pid", None)
        self.registry.add(f"{name}:{run_id}", proc)  # type: ignore[arg-type]
        return proc if pid is None else proc

    def dispatch_spec(self, *, issue_id: int, run_id: str, log: Path) -> object:
        """Dispatch a claimed Issue to the spec workflow. run_id may still be issue-id."""
        return self.dispatch("spec", run_id, ["--issue", str(issue_id)], log=log)
