"""In-memory GitHub stand-in for Spec-stage tests."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field


def _comment(author: str, body: str, *, created_at: str = "2026-12-07T00:00:00Z") -> dict:
    return {"author": author, "body": body, "created_at": created_at}


@dataclass
class FakeGitHub:
    repo: str = "TsengMJ/agentic_wallet"
    labels: set[str] = field(default_factory=set)
    issues: dict[int, dict] = field(default_factory=dict)
    pulls: dict[int, dict] = field(default_factory=dict)
    next_pr: int = 1
    fail_ensure: set[str] = field(default_factory=set)
    fail_comments: bool = False
    fail_exclusive: bool = False
    calls: list[tuple[str, tuple]] = field(default_factory=list)

    def add_issue(
        self,
        number: int,
        *,
        title: str = "Issue",
        body: str = "",
        labels: list[str] | None = None,
        comments: list[dict] | None = None,
        state: str = "open",
    ) -> dict:
        issue = {
            "id": number,
            "title": title,
            "body": body,
            "state": state,
            "labels": list(labels or []),
            "comments": list(comments or []),
        }
        self.issues[number] = issue
        return issue

    def add_pr(
        self,
        number: int,
        *,
        issue_id: int,
        title: str = "PR",
        body: str = "",
        labels: list[str] | None = None,
        comments: list[dict] | None = None,
        branch: str = "feature/issue",
        draft: bool = True,
        state: str = "open",
    ) -> dict:
        pr = {
            "number": number,
            "issue_id": issue_id,
            "title": title,
            "body": body,
            "state": state,
            "draft": draft,
            "branch": branch,
            "labels": list(labels or []),
            "comments": list(comments or []),
        }
        self.pulls[number] = pr
        self.next_pr = max(self.next_pr, number + 1)
        return pr

    def list_repo_labels(self) -> list[str]:
        self.calls.append(("list_repo_labels", ()))
        return sorted(self.labels)

    def create_label(self, name: str) -> None:
        self.calls.append(("create_label", (name,)))
        if name in self.fail_ensure:
            raise RuntimeError(f"cannot create label {name}")
        self.labels.add(name)

    def list_open_issues(self) -> list[dict]:
        self.calls.append(("list_open_issues", ()))
        return [deepcopy(item) for item in self.issues.values() if item["state"] == "open"]

    def get_issue(self, number: int) -> dict:
        self.calls.append(("get_issue", (number,)))
        if number not in self.issues:
            raise RuntimeError(f"issue {number} not found")
        return deepcopy(self.issues[number])

    def set_issue_labels(self, number: int, labels: list[str]) -> None:
        self.calls.append(("set_issue_labels", (number, tuple(labels))))
        self.issues[number]["labels"] = list(labels)

    def add_issue_comment(
        self,
        number: int,
        body: str,
        *,
        author: str = "coding-workflow",
        kind: str | None = None,
    ) -> None:
        self.calls.append(("add_issue_comment", (number, body)))
        if self.fail_comments:
            raise RuntimeError("comment write failed")
        item = _comment(author, body)
        if kind:
            item["kind"] = kind
        self.issues[number]["comments"].append(item)

    def list_open_pulls(self) -> list[dict]:
        self.calls.append(("list_open_pulls", ()))
        return [deepcopy(item) for item in self.pulls.values() if item["state"] == "open"]

    def list_pulls(self) -> list[dict]:
        self.calls.append(("list_pulls", ()))
        return [deepcopy(item) for item in self.pulls.values()]

    def get_pull(self, number: int) -> dict:
        self.calls.append(("get_pull", (number,)))
        if number not in self.pulls:
            raise RuntimeError(f"pr {number} not found")
        return deepcopy(self.pulls[number])

    def ensure_branch(self, branch: str, base: str = "dev") -> None:
        self.calls.append(("ensure_branch", (branch, base)))

    def create_draft_pull(
        self,
        *,
        title: str,
        body: str,
        branch: str,
        base: str = "dev",
    ) -> dict:
        self.calls.append(("create_draft_pull", (title, branch, base)))
        number = self.next_pr
        self.next_pr += 1
        issue_id = 0
        if "Refs #" in body:
            try:
                issue_id = int(body.split("Refs #", 1)[1].split()[0].strip(".,;"))
            except ValueError:
                issue_id = 0
        return self.add_pr(
            number,
            issue_id=issue_id,
            title=title,
            body=body,
            branch=branch,
            labels=[],
            comments=[],
            draft=True,
        )

    def set_pull_labels(self, number: int, labels: list[str]) -> None:
        self.calls.append(("set_pull_labels", (number, tuple(labels))))
        if self.fail_exclusive:
            raise RuntimeError("exclusive label write failed")
        self.pulls[number]["labels"] = list(labels)

    def add_pull_comment(
        self,
        number: int,
        body: str,
        *,
        author: str = "coding-workflow",
        kind: str | None = None,
    ) -> None:
        self.calls.append(("add_pull_comment", (number, body)))
        if self.fail_comments:
            raise RuntimeError("comment write failed")
        item = _comment(author, body)
        if kind:
            item["kind"] = kind
        self.pulls[number]["comments"].append(item)
