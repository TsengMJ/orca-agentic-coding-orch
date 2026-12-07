"""Single-instance lock for the coding workflow server."""

from __future__ import annotations

import fcntl
import os
from pathlib import Path
from typing import TextIO

from coding_workflow.paths import lock_path


def acquire_lock(path: Path | None = None) -> TextIO:
    target = path or lock_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    handle = open(target, "a+", encoding="utf-8")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        handle.close()
        raise SystemExit(f"another coding workflow server holds {target}") from exc
    handle.seek(0)
    handle.truncate()
    handle.write(f"pid={os.getpid()}\n")
    handle.flush()
    return handle


def read_lock_pid(path: Path | None = None) -> int:
    target = path or lock_path()
    if not target.is_file():
        return 0
    for line in target.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("pid="):
            try:
                return int(line.split("=", 1)[1])
            except ValueError:
                return 0
        try:
            return int(line)
        except ValueError:
            continue
    return 0
