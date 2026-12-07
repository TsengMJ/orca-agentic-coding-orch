"""Issue reads and claim helpers for the GitHub adapter."""

from __future__ import annotations

import re


def read_issue(client: object, number: int) -> dict:
    issue = client.get_issue(number)  # type: ignore[attr-defined]
    return {
        "id": issue["id"],
        "title": issue.get("title") or "",
        "body": issue.get("body") or "",
        "comments": list(issue.get("comments") or []),
        "state": issue.get("state") or "open",
        "labels": list(issue.get("labels") or []),
    }


def list_open_issues(client: object) -> list[dict]:
    return [read_issue(client, item["id"]) for item in client.list_open_issues()]  # type: ignore[attr-defined]


ONGOING = "ongoing"
READY = "Ready"


def is_claimed(labels: list[str]) -> bool:
    return ONGOING in labels


def is_ready(issue: dict) -> bool:
    labels = list(issue.get("labels") or [])
    return issue.get("state") == "open" and READY in labels and ONGOING not in labels


def claim_issue(client: object, number: int) -> dict:
    issue = read_issue(client, number)
    labels = list(issue["labels"])
    if ONGOING not in labels:
        client.set_issue_labels(number, [*labels, ONGOING])  # type: ignore[attr-defined]
        labels = list(read_issue(client, number)["labels"])
    if READY in labels:
        client.set_issue_labels(number, [name for name in labels if name != READY])  # type: ignore[attr-defined]
    return read_issue(client, number)


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", title.strip().lower()).strip("-")
    return slug or "issue"


def branch_kind(issue: dict) -> str:
    labels = [name.lower() for name in (issue.get("labels") or [])]
    title = str(issue.get("title") or "")
    if "bug" in labels or title.lower().startswith("fix:"):
        return "fix"
    return "feature"


def branch_for_issue(issue: dict) -> str:
    return f"{branch_kind(issue)}/{slugify(str(issue.get('title') or ''))}"


def wipe_issue_labels(client: object, number: int) -> dict:
    """After a PR exists, the Issue keeps only ongoing."""
    client.set_issue_labels(number, [ONGOING])  # type: ignore[attr-defined]
    issue = read_issue(client, number)
    if issue["labels"] != [ONGOING]:
        raise RuntimeError(f"issue {number} labels were not reduced to ongoing")
    return issue
