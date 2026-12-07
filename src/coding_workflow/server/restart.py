"""Start or stop the coding workflow server without killing detached jobs."""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.request

from coding_workflow.paths import ROOT, lock_path
from coding_workflow.server.lock import read_lock_pid
from coding_workflow.server.settings import DEFAULT_HEALTH_PORT
from coding_workflow.spawn import workflow_env


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def health_url(port: int) -> str:
    return f"http://127.0.0.1:{port}/health"


def health_ok(port: int) -> bool:
    try:
        with urllib.request.urlopen(health_url(port), timeout=2) as resp:
            return int(getattr(resp, "status", 200) or 200) == 200
    except Exception:
        return False


def server_command() -> list[str]:
    return ["uv", "run", "--with", "pyyaml", "python", "-m", "coding_workflow.server"]


def stop_server(timeout_sec: float = 20.0, *, port: int = DEFAULT_HEALTH_PORT) -> None:
    pid = read_lock_pid()
    if pid and pid_alive(pid):
        print(f"SIGTERM coding-workflow server pid={pid}")
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        deadline = time.time() + timeout_sec
        while time.time() < deadline:
            if not pid_alive(pid) and not health_ok(port):
                break
            time.sleep(0.4)
    lock = lock_path()
    if lock.is_file() and not (pid and pid_alive(pid)):
        try:
            lock.unlink()
        except OSError:
            pass


def start_server(*, port: int = DEFAULT_HEALTH_PORT) -> int:
    env = workflow_env({**os.environ, "PYTHONUNBUFFERED": "1"})
    env["CODING_WORKFLOW_HEALTH_PORT"] = str(port)
    proc = subprocess.Popen(
        server_command(),
        cwd=ROOT,
        env=env,
        start_new_session=True,
    )
    print(f"started coding-workflow launcher pid={proc.pid}")
    for _ in range(50):
        if health_ok(port):
            lock_pid = read_lock_pid()
            print(f"health ok {health_url(port)} pid={lock_pid or proc.pid}")
            return 0
        if proc.poll() is not None:
            print(f"coding-workflow server exited early code={proc.returncode}", file=sys.stderr)
            return proc.returncode or 1
        time.sleep(0.2)
    print("warning: health not ready yet; server process still running", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stop-only", action="store_true")
    parser.add_argument("--start-only", action="store_true")
    parser.add_argument("--health-port", type=int, default=DEFAULT_HEALTH_PORT)
    args = parser.parse_args(argv)
    if args.start_only and args.stop_only:
        raise SystemExit("choose one of --stop-only / --start-only")
    if not args.start_only:
        stop_server(port=args.health_port)
        if args.stop_only:
            return 0
    return start_server(port=args.health_port)


if __name__ == "__main__":
    raise SystemExit(main())
