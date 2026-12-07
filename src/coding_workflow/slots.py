"""Resolve A/B/I runtime and model from workflow config."""

from __future__ import annotations


def stage_model_override(cfg: dict, name: str, stage: str | None) -> str | None:
    if not stage:
        return None
    name = name.upper()
    stages = cfg.get("stage_models") or {}
    row = stages.get(stage) or {}
    if not isinstance(row, dict):
        return None
    value = row.get(name)
    if value is None and name == "I":
        owner = str((cfg.get("roles") or {}).get("owner") or "A").upper()
        value = row.get(owner)
    if value is None or str(value).strip() == "":
        return None
    return str(value).strip()


def resolve_slot(cfg: dict, name: str, stage: str | None = None) -> dict:
    name = name.upper()
    if name not in {"A", "B", "I"}:
        raise SystemExit(f"slot must be A, B, or I (got {name})")

    slots = cfg.get("slots") or {}
    roles = cfg.get("roles") or {}
    raw = slots.get(name)

    if name == "I" and raw is None:
        owner = str(roles.get("owner") or "A").upper()
        raw = slots.get(owner)
        inherited_from = owner
    else:
        inherited_from = None

    if not isinstance(raw, dict):
        raise SystemExit(f"slot {name} is not configured")

    model = stage_model_override(cfg, name, stage) or raw.get("model")
    out = {
        "slot": name,
        "runtime": raw.get("runtime") or "cursor",
        "model": model,
        "args": list(raw.get("args") or []),
        "inherited_from": inherited_from,
        "stage": stage,
        "owner": str(roles.get("owner") or "A").upper(),
        "reviewer": str(roles.get("reviewer") or "B").upper(),
    }
    if not out["model"]:
        raise SystemExit(f"slot {name} missing model")
    return out


def slot_model(cfg: dict, name: str, stage: str | None = None) -> str:
    return str(resolve_slot(cfg, name, stage=stage)["model"])
