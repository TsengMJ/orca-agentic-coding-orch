"""Load config/workflow.yaml and apply environment overrides."""

from __future__ import annotations

import os
from pathlib import Path

from coding_workflow.paths import CONFIG_PATH

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    raise SystemExit("PyYAML required: uv run --with pyyaml python -m coding_workflow.server") from exc


def _truthy(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_config(path: Path | None = None) -> dict:
    target = path or CONFIG_PATH
    data = yaml.safe_load(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"invalid config: {target}")
    return data


def _env(*names: str) -> str | None:
    for name in names:
        if name in os.environ:
            return os.environ[name]
    return None


def apply_env_overrides(cfg: dict) -> dict:
    """Existing AAC_* names still apply so the live orch env keeps working.

    CODING_WORKFLOW_* wins when both are set.
    """
    slots = cfg.setdefault("slots", {})
    for name in ("A", "B", "I"):
        model_env = _env(f"CODING_WORKFLOW_SLOT_{name}_MODEL", f"AAC_SLOT_{name}_MODEL")
        if model_env:
            slot = slots.get(name)
            if slot is None:
                slots[name] = {"runtime": "cursor", "model": model_env, "args": []}
            elif isinstance(slot, dict):
                slot["model"] = model_env

    gates = cfg.setdefault("gates", {})
    mapping = (
        ("gate_cmd", "CODING_WORKFLOW_GATE_CMD", "AAC_GATE_CMD", str),
        ("build_gate_cmd", "CODING_WORKFLOW_BUILD_GATE_CMD", "AAC_BUILD_GATE_CMD", str),
        ("max_rounds", "CODING_WORKFLOW_MAX_ROUNDS", "AAC_MAX_ROUNDS", int),
        ("human_gate", "CODING_WORKFLOW_HUMAN_GATE", "AAC_HUMAN_GATE", _truthy),
        ("human_gate_plan", "CODING_WORKFLOW_HUMAN_GATE_PLAN", "AAC_HUMAN_GATE_PLAN", _truthy),
        ("open_pr", "CODING_WORKFLOW_OPEN_PR", "AAC_OPEN_PR", _truthy),
        ("agent_call_retries", "CODING_WORKFLOW_AGENT_CALL_RETRIES", "AAC_AGENT_CALL_RETRIES", int),
        ("agent_timeout_sec", "CODING_WORKFLOW_AGENT_TIMEOUT_SEC", "AAC_AGENT_TIMEOUT_SEC", int),
        ("notify_cmd", "CODING_WORKFLOW_NOTIFY_CMD", "AAC_NOTIFY_CMD", str),
    )
    for key, new_name, old_name, caster in mapping:
        raw = _env(new_name, old_name)
        if raw is not None:
            gates[key] = caster(raw)
    return cfg


def load_workflow(path: Path | None = None) -> dict:
    return apply_env_overrides(load_config(path))


def label_catalog(cfg: dict | None = None) -> dict[str, list[str]]:
    workflow = cfg if cfg is not None else load_workflow()
    github = workflow.get("github") or {}
    catalog = github.get("label_catalog") or {}
    exclusive = [str(item) for item in (catalog.get("exclusive_status") or [])]
    durable = [str(item) for item in (catalog.get("durable_metadata") or [])]
    overlap = set(exclusive) & set(durable)
    if overlap:
        raise SystemExit(f"label catalog overlap: {sorted(overlap)}")
    return {"exclusive_status": exclusive, "durable_metadata": durable}
