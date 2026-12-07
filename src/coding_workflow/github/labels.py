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


def _pull_labels(client: object, number: int) -> list[str]:
    return list(client.get_pull(number)["labels"])  # type: ignore[attr-defined]


def replace_exclusive_status(
    client: object,
    number: int,
    status: str,
    catalog: LabelCatalog | None = None,
    *,
    retries: int = 3,
) -> list[str]:
    current = catalog or load_catalog()
    if status not in current.exclusive_status:
        raise ValueError(f"unknown exclusive status: {status}")
    last_error: Exception | None = None
    for _ in range(max(1, retries)):
        labels = _pull_labels(client, number)
        kept = [name for name in labels if name not in current.exclusive_status]
        next_labels = [*kept, status]
        try:
            client.set_pull_labels(number, next_labels)  # type: ignore[attr-defined]
            written = _pull_labels(client, number)
            statuses = [name for name in written if name in current.exclusive_status]
            if statuses == [status]:
                return written
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    raise RuntimeError(f"exclusive status write failed for PR {number}: {last_error}")


def swap_complexity(
    client: object,
    number: int,
    label: str,
    catalog: LabelCatalog | None = None,
) -> list[str]:
    current = catalog or load_catalog()
    if label not in current.durable_metadata or not label.startswith("Complexity_"):
        raise ValueError(f"unknown complexity label: {label}")
    labels = _pull_labels(client, number)
    kept = [name for name in labels if not name.startswith("Complexity_")]
    next_labels = [*kept, label]
    client.set_pull_labels(number, next_labels)  # type: ignore[attr-defined]
    return _pull_labels(client, number)
