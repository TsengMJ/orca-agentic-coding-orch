"""Spec generate / review / fix loop."""

from __future__ import annotations

from pathlib import Path

from coding_workflow.github.issues import read_issue
from coding_workflow.github.pulls import read_comments
from coding_workflow.review.loop import judge_review, next_review_action
from coding_workflow.slots import resolve_slot


def models_are_distinct(cfg: dict) -> bool:
    stage = (cfg.get("stage_models") or {}).get("spec") or {}
    owner = stage.get("A")
    reviewer = stage.get("B")
    if not owner or not reviewer:
        owner = resolve_slot(cfg, "A", stage="spec")["model"]
        reviewer = resolve_slot(cfg, "B", stage="spec")["model"]
    return str(owner) != str(reviewer)


def collect_sources(client: object, *, issue_id: int, pr_number: int | None) -> dict:
    issue = read_issue(client, issue_id)
    pr_comments = read_comments(client, source="pr", number=pr_number) if pr_number else []
    return {
        "issue": issue,
        "issue_comments": list(issue.get("comments") or []),
        "pr_comments": [item for item in pr_comments if item.get("kind") == "human" or item.get("author") != "coding-workflow"],
    }


def generate_from_sources(client: object, *, issue_id: int, pr_number: int, path: Path) -> str:
    sources = collect_sources(client, issue_id=issue_id, pr_number=pr_number)
    return generate_spec(path, issue=sources["issue"], pr_comments=sources["pr_comments"])


def fold_sources_into_spec(path: Path, sources: dict) -> str:
    """Put newly reread human comments into the current spec before the next round."""
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    comments = list((sources.get("issue") or {}).get("comments") or []) + list(sources.get("pr_comments") or [])
    extras = []
    for item in comments:
        body = str(item.get("body") or "").strip()
        kind = item.get("kind", "human")
        if not body or body in text:
            continue
        if kind not in {"human", None} and item.get("author") == "coding-workflow":
            continue
        extras.append(body)
    if extras:
        text = text.rstrip() + "\n\n## 補充留言\n" + "\n".join(f"- {item}" for item in extras) + "\n"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return text


def generate_spec(path: Path, *, issue: dict, pr_comments: list[dict]) -> str:
    comments = list(issue.get("comments") or []) + list(pr_comments)
    human = [item for item in comments if item.get("kind", "human") == "human" or item.get("author") != "coding-workflow"]
    comment_lines = [f"- {item.get('body')}" for item in human] or ["- 未發現補充留言"]
    title = str(issue.get("title") or "").strip() or "（標題空白）"
    body = str(issue.get("body") or "").strip() or "（內文空白）"
    questions = []
    if not str(issue.get("title") or "").strip() or not str(issue.get("body") or "").strip():
        questions.append("Issue 內容不完整，最終目標待確認")
    question_lines = [f"- {item}" for item in questions] or ["- 無"]
    text = "\n".join(
        [
            f"# 規格：{title}",
            "",
            "## 目標",
            body,
            "",
            "## 範圍",
            "以 Issue 正文與留言為準，只處理本次可觀察行為。",
            "",
            "## 驗收",
            "- 完成後可依 Issue 目標與留言中的限制核對結果。",
            "",
            "## 失敗與邊界",
            "- 讀不到 Issue 或留言時停止自動前進。",
            "",
            "## 來源",
            f"- Issue #{issue.get('id')}",
            *comment_lines,
            "",
            "## 未決問題",
            *question_lines,
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text


def mark_generated(run_id: str, spec_path: Path, commit: str, *, root=None) -> None:
    from coding_workflow.paths import run_dir
    from coding_workflow.state import write_state

    cache = run_dir(run_id, root)
    cache.mkdir(parents=True, exist_ok=True)
    write_state(
        cache,
        checkpoint="generated",
        spec_path=str(spec_path),
        spec_commit=commit,
        language="zh-Hant",
        run_id=run_id,
    )


def substage_complete(record: dict) -> bool:
    return bool(record.get("commit") and record.get("comment") and record.get("completed_at") and record.get("kind"))


def record_substage(
    client: object,
    *,
    pr_number: int,
    run_id: str,
    kind: str,
    summary: str,
    commit: str,
    next_step: str,
) -> dict:
    from coding_workflow.github.pulls import add_comment
    from coding_workflow.review.comments import format_substage_comment
    from coding_workflow.state import utc_now

    comment = format_substage_comment(
        run_id=run_id,
        kind=kind,
        summary=summary,
        commit=commit,
        next_step=next_step,
    )
    record = {
        "kind": kind,
        "commit": commit,
        "comment": comment,
        "completed_at": utc_now() if commit and comment else "",
    }
    if not substage_complete(record):
        raise RuntimeError(f"substage {kind} incomplete: missing commit or comment")
    add_comment(client, source="pr", number=pr_number, body=comment, kind="system_substage")
    return record


def _open_questions_from_spec(text: str) -> list[str] | None:
    if "## 未決問題" not in text:
        return None
    section = text.split("## 未決問題", 1)[1]
    if "\n## " in section:
        section = section.split("\n## ", 1)[0]
    questions: list[str] = []
    for line in section.splitlines():
        item = line.strip()
        if not item.startswith("- "):
            continue
        value = item[2:].strip()
        if value and value not in {"無", "無。"}:
            questions.append(value)
    return questions


def reread_gate_inputs(client: object, *, pr_number: int, grade: dict, spec_path: Path | None = None) -> dict:
    pr = client.get_pull(pr_number)  # type: ignore[attr-defined]
    complexity = [name for name in pr.get("labels") or [] if str(name).startswith("Complexity_")]
    from coding_workflow.github.pulls import workflow_status

    questions = list(grade.get("open_questions") or [])
    if spec_path is not None and spec_path.is_file():
        parsed = _open_questions_from_spec(spec_path.read_text(encoding="utf-8"))
        if parsed is not None:
            questions = parsed
    return {
        "complexity_label": complexity[0] if len(complexity) == 1 else "",
        "open_questions": questions,
        "workflow_status": workflow_status(pr),
        "labels": list(pr.get("labels") or []),
    }


def write_spec_end_status(client: object, pr_number: int, conclusion: str, *, run_id: str) -> str:
    """Spec may write Spec_Done or Spec_Blocked. Plan_* belongs to the control plane."""
    from coding_workflow.github.pulls import set_workflow_status
    from coding_workflow.paths import run_dir
    from coding_workflow.state import write_state

    if conclusion == "wait_human":
        set_workflow_status(client, pr_number, "Spec_Done")
        checkpoint = "waiting_human"
        status = "Spec_Done"
    elif conclusion == "blocked":
        set_workflow_status(client, pr_number, "Spec_Blocked")
        checkpoint = "blocked"
        status = "Spec_Blocked"
    else:
        checkpoint = "reviewed"
        status = "Spec_Running"
    write_state(run_dir(run_id), checkpoint=checkpoint, run_id=run_id)
    return status


def next_resume_review(comments: list[dict]) -> int:
    from coding_workflow.review.comments import used_review_rounds

    from coding_workflow.review.comments import parse_review_rounds

    rounds = parse_review_rounds(comments)
    used = used_review_rounds(comments)
    if rounds and rounds[-1].get("approved"):
        return used
    if used >= 3:
        return used
    return used + 1


def run_review_rounds(verdicts: list[dict]) -> dict:
    used = 0
    last = {"approved": False, "blockers": ["no review"], "n": 0}
    for index, verdict in enumerate(verdicts, start=1):
        if index > 3:
            return {"status": "blocked", "used": 3, "last": last}
        used = index
        last = judge_review(verdict, n=index)
        action = next_review_action(last, used=used)
        if action == "pass":
            return {"status": "passed", "used": used, "last": last}
        if action == "blocked":
            return {"status": "blocked", "used": used, "last": last}
    if used >= 3 and not last.get("approved"):
        return {"status": "blocked", "used": used, "last": last}
    return {"status": "passed" if last.get("approved") else "blocked", "used": used, "last": last}


def run_review_fix_loop(
    client: object,
    *,
    issue_id: int,
    pr_number: int,
    spec_path: Path,
    review_fn,
    fix_fn,
    start_n: int = 1,
) -> dict:
    """Reread comments before review/fix. Stop on pass. Never open a 4th review."""
    used = start_n - 1
    last = {"approved": False, "blockers": ["no review"], "n": used}
    checkpoint = "generated"
    while used < 3:
        sources = collect_sources(client, issue_id=issue_id, pr_number=pr_number)
        fold_sources_into_spec(spec_path, sources)
        used += 1
        last = judge_review(review_fn(spec_path.read_text(encoding="utf-8"), used), n=used)
        action = next_review_action(last, used=used)
        if action == "pass":
            checkpoint = "reviewed"
            return {"status": "passed", "used": used, "last": last, "checkpoint": checkpoint}
        if action == "blocked" or used >= 3:
            checkpoint = "reviewed"
            return {"status": "blocked", "used": used, "last": last, "checkpoint": checkpoint}
        sources = collect_sources(client, issue_id=issue_id, pr_number=pr_number)
        fold_sources_into_spec(spec_path, sources)
        fix_fn(spec_path, last)
        checkpoint = "fixed"
    return {"status": "blocked", "used": used, "last": last, "checkpoint": checkpoint}
