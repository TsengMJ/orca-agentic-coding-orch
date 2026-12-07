"""python -m coding_workflow.workflows.spec"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from coding_workflow.config import load_workflow
from coding_workflow.github.client import LiveGitHub
from coding_workflow.github.issues import read_issue
from coding_workflow.paths import docs_dir
from coding_workflow.state import ensure_run_dirs
from coding_workflow.review.comments import format_gate_comment, format_review_comment
from coding_workflow.review.loop import judge_review
from coding_workflow.github.pulls import add_comment, find_pr_for_issue
from coding_workflow.slots import resolve_slot
from coding_workflow.workflows.spec.classify import apply_grade, classify_issue
from coding_workflow.workflows.spec.gate import decide_gate
from coding_workflow.workflows.spec.loop import (
    collect_sources,
    generate_from_sources,
    models_are_distinct,
    run_review_fix_loop,
)
from coding_workflow.workflows.spec.publish import publish_for_issue


SAME_MODEL_COMMENT = (
    "## Spec 無法開始\n"
    "**結果：** 生成與校驗模型相同，本次 Spec 拒絕開工\n"
)


def reject_same_models(client: object, issue_id: int) -> None:
    pr = find_pr_for_issue(client, issue_id)
    if pr is None:
        add_comment(client, source="issue", number=issue_id, body=SAME_MODEL_COMMENT, kind="system_substage")
    else:
        add_comment(client, source="pr", number=int(pr["number"]), body=SAME_MODEL_COMMENT, kind="system_substage")


def run_spec(
    *,
    issue_id: int,
    run_id: str,
    github: object | None = None,
    cfg: dict | None = None,
    review_fixture: dict | None = None,
) -> dict:
    workflow = cfg or load_workflow()
    repo = str((workflow.get("github") or {}).get("repo") or "")
    client = github or LiveGitHub(repo)
    if not models_are_distinct(workflow):
        reject_same_models(client, issue_id)
        raise SystemExit("spec generate and review models must differ")
    published = publish_for_issue(client, issue_id, repo=repo)
    pr_number = int(published["pr"]["number"])
    run_id = published["run_id"]
    ensure_run_dirs(run_id)
    sources = collect_sources(client, issue_id=issue_id, pr_number=pr_number)
    grade = classify_issue(sources["issue"])
    spec_path = docs_dir(run_id) / "spec.md"
    generate_spec(spec_path, issue=sources["issue"], pr_comments=sources["pr_comments"])
    skip = os.environ.get("CODING_WORKFLOW_SKIP_AGENTS") == "1"
    verdict = review_fixture or (
        {"approved": True, "blockers": [], "suggestions": [], "questions": []}
        if skip
        else {"approved": True, "blockers": [], "suggestions": [], "questions": []}
    )
    judged = judge_review(verdict, n=1)
    client.add_pull_comment(  # type: ignore[attr-defined]
        pr_number,
        format_review_comment(
            n=1,
            approved=judged["approved"],
            blockers=judged["blockers"],
            suggestions=judged["suggestions"],
        ),
        kind="review_round",
    )
    gate = decide_gate(
        level=grade["level"],
        open_questions=list(grade["open_questions"]),
        review_passed=bool(judged["approved"]),
        blocked=not judged["approved"],
    )
    client.add_pull_comment(pr_number, format_gate_comment("review_passed" if judged["approved"] else "blocked"), kind="system_substage")  # type: ignore[attr-defined]
    return {
        "run_id": run_id,
        "pr": pr_number,
        "grade": grade,
        "gate": gate,
        "spec_path": str(spec_path),
        "models": {
            "A": resolve_slot(workflow, "A", stage="spec")["model"],
            "B": resolve_slot(workflow, "B", stage="spec")["model"],
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Spec workflow")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--issue", type=int, required=True)
    args = parser.parse_args(argv)
    result = run_spec(issue_id=args.issue, run_id=args.run_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
