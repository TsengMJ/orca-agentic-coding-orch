"""Open or reuse the draft PR immediately after claim."""

from __future__ import annotations

from coding_workflow.github.issues import branch_for_issue, read_issue, wipe_issue_labels
from coding_workflow.github.pulls import (
    copy_pre_pr_comments,
    find_pr_for_issue,
    publish_draft_pr,
    set_workflow_status,
)
from coding_workflow.paths import issue_run_id, pr_run_id, relocate_run
from coding_workflow.state import load_github_json, write_github_json, write_state
from coding_workflow.paths import run_dir


def recover_publish(client: object, issue_id: int, *, repo: str, root=None) -> dict:
    """If an ongoing issue has no PR, open exactly one and move claimed -> published."""
    return publish_for_issue(client, issue_id, repo=repo, root=root)


def publish_for_issue(client: object, issue_id: int, *, repo: str, root=None) -> dict:
    issue = read_issue(client, issue_id)
    pr = find_pr_for_issue(client, issue_id)
    existing_cache = {}
    if pr is not None:
        existing_cache = load_github_json(run_dir(pr_run_id(repo, int(pr["number"])), root))
    branch = str(existing_cache.get("branch") or (pr or {}).get("branch") or branch_for_issue(issue))
    ensure_branch = getattr(client, "ensure_branch", None)
    if callable(ensure_branch):
        ensure_branch(branch)
    if pr is None:
        pr = publish_draft_pr(client, issue=issue, branch=branch)
        existing_cache = load_github_json(run_dir(pr_run_id(repo, int(pr["number"])), root))
    pr["issue_id"] = issue_id
    pr["branch"] = pr.get("branch") or branch
    set_workflow_status(client, int(pr["number"]), "Spec_Running")
    copy_pre_pr_comments(client, issue_id=issue_id, pr_number=int(pr["number"]))
    wipe_issue_labels(client, issue_id)
    old_id = issue_run_id(repo, issue_id)
    new_id = pr_run_id(repo, int(pr["number"]))
    from coding_workflow.paths import docs_dir

    old_docs = docs_dir(old_id, root)
    old_run = run_dir(old_id, root)
    new_docs = docs_dir(new_id, root)
    new_run = run_dir(new_id, root)
    if old_docs.exists() or old_run.exists():
        try:
            relocate_run(old_id, new_id, root=root)
        except FileExistsError:
            dest_cache = load_github_json(new_run)
            if dest_cache.get("issue") != issue_id:
                raise
    elif new_run.exists() or new_docs.exists():
        dest_cache = load_github_json(new_run)
        if dest_cache.get("issue") not in {None, issue_id}:
            raise FileExistsError(f"relocate target already exists: {new_run}")
        if not dest_cache:
            raise FileExistsError(f"relocate target already exists: {new_run}")
    else:
        new_run.mkdir(parents=True, exist_ok=True)
        new_docs.mkdir(parents=True, exist_ok=True)
    cache_dir = run_dir(new_id, root)
    cache_dir.mkdir(parents=True, exist_ok=True)
    kept_labels = list(existing_cache.get("issue_labels") or issue.get("labels") or [])
    current_labels = list(issue.get("labels") or [])
    if current_labels and current_labels != ["ongoing"] and not existing_cache.get("issue_labels"):
        kept_labels = current_labels
    write_github_json(
        cache_dir,
        repo=repo,
        issue=issue_id,
        pr=int(pr["number"]),
        branch=branch,
        run_id=new_id,
        issue_labels=kept_labels,
        issue_title=str(existing_cache.get("issue_title") or issue.get("title") or ""),
        issue_body=str(existing_cache.get("issue_body") if existing_cache.get("issue_body") is not None else issue.get("body") or ""),
    )
    write_state(
        cache_dir,
        checkpoint="published",
        issue_id=issue_id,
        pr_number=int(pr["number"]),
        branch=branch,
        run_id=new_id,
    )
    pr = client.get_pull(int(pr["number"]))  # type: ignore[attr-defined]
    return {"pr": pr, "branch": branch, "run_id": new_id}
