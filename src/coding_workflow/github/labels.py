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


def required_label_names(catalog: LabelCatalog) -> list[str]:
    names: list[str] = []
    for name in (*catalog.exclusive_status, *catalog.durable_metadata):
        if name not in names:
            names.append(name)
    return names


def ensure_labels(client: object, catalog: LabelCatalog | None = None) -> LabelCatalog:
    current = catalog or load_catalog()
    existing = set(client.list_repo_labels())  # type: ignore[attr-defined]
    errors: list[str] = []
    for name in required_label_names(current):
        if name in existing:
            continue
        try:
            client.create_label(name)  # type: ignore[attr-defined]
            existing.add(name)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{name}: {exc}")
    current.ensure_ok = not errors
    current.last_error = "; ".join(errors)
    return current
