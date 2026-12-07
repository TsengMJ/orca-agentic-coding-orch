"""Pull request publish, lookup, comments, and workflow labels."""

from __future__ import annotations

import re

from coding_workflow.github.labels import LabelCatalog, load_catalog, replace_exclusive_status

REFS_RE = re.compile(r"Refs\s+#(\d+)", re.IGNORECASE)


def parse_issue_ref(body: str) -> int | None:
    match = REFS_RE.search(body or "")
    if not match:
        return None
    return int(match.group(1))


def find_pr_for_issue(client: object, issue_id: int) -> dict | None:
    matches = []
    for pr in client.list_open_pulls():  # type: ignore[attr-defined]
        ref = parse_issue_ref(str(pr.get("body") or ""))
        if ref == issue_id or pr.get("issue_id") == issue_id:
            matches.append(pr)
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
