"""GitHub label catalog: exclusive workflow status vs durable metadata."""

from __future__ import annotations

from dataclasses import dataclass, field

from coding_workflow.config import label_catalog, load_workflow


@dataclass
class LabelCatalog:
    exclusive_status: list[str] = field(default_factory=list)
    durable_metadata: list[str] = field(default_factory=list)
    ensure_ok: bool = True
    last_error: str = ""


def load_catalog(cfg: dict | None = None) -> LabelCatalog:
    raw = label_catalog(cfg if cfg is not None else load_workflow())
    return LabelCatalog(
        exclusive_status=list(raw["exclusive_status"]),
        durable_metadata=list(raw["durable_metadata"]),
    )
