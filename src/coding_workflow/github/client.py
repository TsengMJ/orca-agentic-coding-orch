"""Live GitHub CLI adapter. Tests inject FakeGitHub instead."""

from __future__ import annotations

import json
import subprocess
from typing import Any


class LiveGitHub:
    def __init__(self, repo: str) -> None:
        self.repo = repo

    def _gh(self, args: list[str], *, input_text: str | None = None) -> str:
        cmd = ["gh", *args]
        proc = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            input=input_text,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "gh failed")
        return proc.stdout

    def list_repo_labels(self) -> list[str]:
        raw = self._gh(["label", "list", "--repo", self.repo, "--json", "name", "--limit", "200"])
        return [item["name"] for item in json.loads(raw or "[]")]

    def create_label(self, name: str) -> None:
        self._gh(["label", "create", name, "--repo", self.repo, "--force"])

    def list_open_issues(self) -> list[dict[str, Any]]:
        raw = self._gh(
            [
                "issue",
                "list",
                "--repo",
                self.repo,
                "--state",
                "open",
                "--limit",
                "100",
                "--json",
                "number,title,body,labels,state",
            ]
        )
        issues = []
        for item in json.loads(raw or "[]"):
            number = int(item["number"])
            issues.append(self.get_issue(number))
        return issues

    def get_issue(self, number: int) -> dict[str, Any]:
        raw = self._gh(
            [
                "issue",
                "view",
                str(number),
                "--repo",
                self.repo,
                "--json",
                "number,title,body,labels,state,comments",
            ]
        )
        item = json.loads(raw)
        comments = []
        for comment in item.get("comments") or []:
            comments.append(
                {
                    "author": ((comment.get("author") or {}).get("login")) or "",
                    "body": comment.get("body") or "",
                    "created_at": comment.get("createdAt") or "",
                }
            )
        return {
            "id": int(item["number"]),
            "title": item.get("title") or "",
            "body": item.get("body") or "",
            "state": str(item.get("state") or "OPEN").lower(),
            "labels": [label["name"] for label in item.get("labels") or []],
            "comments": comments,
        }

    def set_issue_labels(self, number: int, labels: list[str]) -> None:
        current = set(self.get_issue(number)["labels"])
        wanted = set(labels)
        for name in wanted - current:
            self._gh(["issue", "edit", str(number), "--repo", self.repo, "--add-label", name])
        for name in current - wanted:
            self._gh(["issue", "edit", str(number), "--repo", self.repo, "--remove-label", name])

    def add_issue_comment(self, number: int, body: str, *, kind: str | None = None) -> None:
        self._gh(["issue", "comment", str(number), "--repo", self.repo, "--body", body])

    def list_pulls(self) -> list[dict[str, Any]]:
        raw = self._gh(
            [
                "pr",
                "list",
                "--repo",
                self.repo,
                "--state",
                "all",
                "--limit",
                "100",
                "--json",
                "number,title,body,labels,state,isDraft,headRefName",
            ]
        )
        pulls = []
        for item in json.loads(raw or "[]"):
            pulls.append(self.get_pull(int(item["number"])))
        return pulls

    def list_open_pulls(self) -> list[dict[str, Any]]:
        raw = self._gh(
            [
                "pr",
                "list",
                "--repo",
                self.repo,
                "--state",
                "open",
                "--limit",
                "100",
                "--json",
                "number,title,body,labels,state,isDraft,headRefName",
            ]
        )
        pulls = []
        for item in json.loads(raw or "[]"):
            pulls.append(self.get_pull(int(item["number"])))
        return pulls

    def get_pull(self, number: int) -> dict[str, Any]:
        raw = self._gh(
            [
                "pr",
                "view",
                str(number),
                "--repo",
                self.repo,
                "--json",
                "number,title,body,labels,state,isDraft,headRefName,comments",
            ]
        )
        item = json.loads(raw)
        comments = []
        for comment in item.get("comments") or []:
            comments.append(
                {
                    "author": ((comment.get("author") or {}).get("login")) or "",
                    "body": comment.get("body") or "",
                    "created_at": comment.get("createdAt") or "",
                }
            )
        body = item.get("body") or ""
        issue_id = 0
        if "Refs #" in body:
            try:
                issue_id = int(body.split("Refs #", 1)[1].split()[0].strip(".,;"))
            except ValueError:
                issue_id = 0
        return {
            "number": int(item["number"]),
            "issue_id": issue_id,
            "title": item.get("title") or "",
            "body": body,
            "state": str(item.get("state") or "OPEN").lower(),
            "draft": bool(item.get("isDraft")),
            "branch": item.get("headRefName") or "",
            "labels": [label["name"] for label in item.get("labels") or []],
            "comments": comments,
        }

    def ensure_branch(self, branch: str, base: str = "dev") -> None:
        try:
            self._gh(["api", f"repos/{self.repo}/git/ref/heads/{branch}"])
            return
        except RuntimeError:
            pass
        sha = json.loads(self._gh(["api", f"repos/{self.repo}/git/ref/heads/{base}"]))["object"]["sha"]
        self._gh(
            [
                "api",
                f"repos/{self.repo}/git/refs",
                "--method",
                "POST",
                "--raw-field",
                f"ref=refs/heads/{branch}",
                "--raw-field",
                f"sha={sha}",
            ]
        )

    def create_draft_pull(self, *, title: str, body: str, branch: str, base: str = "dev") -> dict[str, Any]:
        self.ensure_branch(branch, base=base)
        raw = self._gh(
            [
                "pr",
                "create",
                "--repo",
                self.repo,
                "--title",
                title,
                "--body",
                body,
                "--head",
                branch,
                "--base",
                base,
                "--draft",
            ]
        )
        number = int(raw.rstrip("/").split("/")[-1])
        return self.get_pull(number)

    def set_pull_labels(self, number: int, labels: list[str]) -> None:
        current = set(self.get_pull(number)["labels"])
        wanted = set(labels)
        for name in wanted - current:
            self._gh(["pr", "edit", str(number), "--repo", self.repo, "--add-label", name])
        for name in current - wanted:
            self._gh(["pr", "edit", str(number), "--repo", self.repo, "--remove-label", name])

    def add_pull_comment(self, number: int, body: str, *, kind: str | None = None) -> None:
        self._gh(["pr", "comment", str(number), "--repo", self.repo, "--body", body])
