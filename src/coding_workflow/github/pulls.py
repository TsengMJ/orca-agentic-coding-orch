"""Pull request publish, lookup, comments, and workflow labels."""

from __future__ import annotations

import re

from coding_workflow.github.labels import load_catalog, replace_exclusive_status

REFS_RE = re.compile(r"Refs\s+#(\d+)", re.IGNORECASE)


def parse_issue_ref(body: str) -> int | None:
    match = REFS_RE.search(body or "")
    if not match:
        return None
    return int(match.group(1))


def matching_prs(client: object, issue_id: int, *, include_closed: bool = False) -> list[dict]:
    lister = getattr(client, "list_pulls", None) if include_closed else None
    pulls = lister() if callable(lister) else client.list_open_pulls()  # type: ignore[attr-defined]
    matches = []
    for pr in pulls:
        ref = parse_issue_ref(str(pr.get("body") or ""))
        if ref == issue_id or pr.get("issue_id") == issue_id:
            matches.append(pr)
    return matches


def find_pr_for_issue(client: object, issue_id: int) -> dict | None:
    matches = matching_prs(client, issue_id)
    if len(matches) > 1:
        raise RuntimeError(f"multiple open PRs point at issue {issue_id}")
    return matches[0] if matches else None


def publish_draft_pr(
    client: object,
    *,
    issue: dict,
    branch: str,
    base: str = "dev",
) -> dict:
    existing = find_pr_for_issue(client, int(issue["id"]))
    if existing:
        return existing
    body_parts = [
        f"Refs #{issue['id']}",
        "",
        str(issue.get("body") or "").strip(),
    ]
    comments = issue.get("comments") or []
    if comments:
        body_parts.extend(["", "## Issue comments"])
        for comment in comments:
            body_parts.append(f"- {comment.get('author')}: {comment.get('body')}")
    pr = client.create_draft_pull(  # type: ignore[attr-defined]
        title=str(issue.get("title") or f"Issue {issue['id']}"),
        body="\n".join(body_parts).strip() + "\n",
        branch=branch,
        base=base,
    )
    pr["issue_id"] = int(issue["id"])
    if not pr.get("draft"):
        raise RuntimeError("Spec path must open a draft PR")
    if f"Refs #{issue['id']}" not in str(pr.get("body") or ""):
        raise RuntimeError("draft PR body must contain Refs #N")
    return pr


def set_workflow_status(client: object, number: int, status: str) -> list[str]:
    return replace_exclusive_status(client, number, status, load_catalog())


def _kind_from_body(body: str) -> str:
    if body.startswith("## Spec 對抗"):
        return "review_round"
    if body.startswith("## Spec 回饋已記錄"):
        return "system_ack"
    if body.startswith("## "):
        return "system_substage"
    return "human"


def read_comments(client: object, *, source: str, number: int) -> list[dict]:
    if source == "issue":
        raw = client.get_issue(number)["comments"]  # type: ignore[attr-defined]
    elif source == "pr":
        raw = client.get_pull(number)["comments"]  # type: ignore[attr-defined]
    else:
        raise ValueError(f"unknown comment source: {source}")
    comments = []
    for item in raw:
        body = str(item.get("body") or "")
        comments.append(
            {
                "source": source,
                "author": item.get("author") or "",
                "body": body,
                "created_at": item.get("created_at") or "",
                "kind": item.get("kind") or _kind_from_body(body),
            }
        )
    return comments


def add_comment(
    client: object,
    *,
    source: str,
    number: int,
    body: str,
    kind: str,
    retries: int = 3,
) -> dict:
    last_error: Exception | None = None
    for _ in range(max(1, retries)):
        try:
            if source == "issue":
                client.add_issue_comment(number, body, kind=kind)  # type: ignore[attr-defined]
            elif source == "pr":
                client.add_pull_comment(number, body, kind=kind)  # type: ignore[attr-defined]
            else:
                raise ValueError(f"unknown comment source: {source}")
            comments = read_comments(client, source=source, number=number)
            written = comments[-1]
            written["kind"] = kind
            return written
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    raise RuntimeError(f"comment write failed: {last_error}")


def copy_pre_pr_comments(client: object, *, issue_id: int, pr_number: int) -> None:
    comments = read_comments(client, source="issue", number=issue_id)
    system = [item for item in comments if item["kind"] != "human"]
    if not system:
        return
    lines = ["## 開 PR 前系統留言摘要"]
    for item in system:
        lines.append(f"- {item['body']}")
    add_comment(
        client,
        source="pr",
        number=pr_number,
        body="\n".join(lines),
        kind="system_substage",
    )


def block_pull(client: object, number: int, *, reason: str, next_step: str) -> None:
    set_workflow_status(client, number, "Spec_Blocked")
    add_comment(
        client,
        source="pr",
        number=number,
        body=f"## Spec 受阻\n**結果：** {reason}\n**下一步：** {next_step}\n",
        kind="system_substage",
    )


def workflow_status(pr: dict, catalog=None) -> str | None:
    current = catalog or load_catalog()
    found = [name for name in pr.get("labels") or [] if name in current.exclusive_status]
    if len(found) > 1:
        raise RuntimeError("PR has more than one workflow status")
    return found[0] if found else None
