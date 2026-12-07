"""In-memory registry of detached workflow processes."""

from __future__ import annotations

import subprocess
import threading


class JobRegistry:
    def __init__(self, max_jobs: int) -> None:
        self.max_jobs = max_jobs
        self._lock = threading.Lock()
        self._jobs: dict[str, subprocess.Popen[str]] = {}

    def living(self) -> int:
        with self._lock:
            dead = [key for key, proc in self._jobs.items() if proc.poll() is not None]
            for key in dead:
                self._jobs.pop(key, None)
            return len(self._jobs)

    def can_start(self) -> bool:
        return self.living() < self.max_jobs

    def add(self, key: str, proc: subprocess.Popen[str]) -> None:
        with self._lock:
            self._jobs[key] = proc

    def living_pid(self, key: str) -> int | None:
        with self._lock:
            proc = self._jobs.get(key)
            if proc is None or proc.poll() is not None:
                return None
            return proc.pid

    def snapshot(self) -> dict[str, int | None]:
        with self._lock:
            return {key: proc.pid for key, proc in self._jobs.items()}

    def rebind(self, old_key: str, new_key: str) -> None:
        with self._lock:
            proc = self._jobs.pop(old_key, None)
            if proc is None:
                return
            if new_key in self._jobs and self._jobs[new_key] is not proc:
                raise RuntimeError(f"job key already bound: {new_key}")
            self._jobs[new_key] = proc
