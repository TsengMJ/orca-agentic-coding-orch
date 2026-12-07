"""Local run state helpers. GitHub labels/comments remain progress authority."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from coding_workflow.paths import docs_dir, run_dir


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_run_dirs(run_id: str) -> dict[str, Path]:
    docs = docs_dir(run_id)
    run = run_dir(run_id)
    archive = run / "archive"
    for path in (docs, run, archive):
        path.mkdir(parents=True, exist_ok=True)
    return {"docs": docs, "run": run, "archive": archive}


def write_state(run_dir_path: Path, **fields: object) -> None:
    path = run_dir_path / "state.json"
    current: dict = {}
    if path.exists():
        try:
            current = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            current = {}
    current.update(fields)
    current["updated_at"] = utc_now()
    path.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")


def write_github_json(run_dir_path: Path, **fields: object) -> dict:
    path = run_dir_path / "github.json"
    current = load_github_json(run_dir_path)
    current.update({key: fields[key] for key in fields})
    path.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
    return current


def load_github_json(run_dir_path: Path) -> dict:
    path = run_dir_path / "github.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def load_state(run_dir_path: Path) -> dict:
    path = run_dir_path / "state.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}
