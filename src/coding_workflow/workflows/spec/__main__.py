"""python -m coding_workflow.workflows.spec"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from coding_workflow.agents import call_agent, skip_agents
from coding_workflow.config import load_workflow
from coding_workflow.github.client import LiveGitHub
from coding_workflow.github.commits import commit_spec, product_checkout
from coding_workflow.github.pulls import add_comment, find_pr_for_issue
from coding_workflow.paths import docs_dir
from coding_workflow.review.comments import format_gate_comment, format_review_comment
from coding_workflow.slots import resolve_slot
from coding_workflow.github.issues import read_issue
from coding_workflow.state import ensure_run_dirs, load_github_json
from coding_workflow.workflows.spec.classify import LABELS, apply_grade, classify_issue, upgrade_grade
from coding_workflow.workflows.spec.gate import decide_gate
from coding_workflow.workflows.spec.loop import (
    generate_from_sources,
    mark_generated,
    models_are_distinct,
    record_substage,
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


def _commit_or_fail(
    *,
    repo: str,
    run_id: str,
    spec_path: Path,
    branch: str,
    message: str,
    commit_fn=None,
) -> str:
    if commit_fn is not None:
        sha = str(commit_fn(spec_path, message) or "")
    else:
        checkout = product_checkout(repo)
        if skip_agents() and not (checkout / ".git").exists():
            sha = f"local-{spec_path.stat().st_mtime_ns}"
        else:
            sha = commit_spec(
                repo=repo,
                run_id=run_id,
                spec_path=spec_path,
                branch=branch,
                message=message,
            )
    if not sha:
        raise RuntimeError("spec substage missing commit")
    return sha


def _review_verdict(spec_text: str, n: int, *, model: str, fixture: dict | None) -> dict:
    if fixture is not None:
        return fixture
    if skip_agents():
        missing = [name for name in ("目標", "範圍", "驗收", "失敗", "未決問題") if name not in spec_text]
        return {
            "approved": not missing,
            "blockers": [f"缺少 {name}" for name in missing],
            "suggestions": [],
            "questions": [],
        }
    prompt = (
        "你是 Spec 校驗者。只輸出 JSON："
        '{"blockers":[],"suggestions":[],"questions":[]}。'
        "沒有必須修正的問題即 blockers 為空。規格如下：\n"
        f"{spec_text}"
    )
    raw = call_agent(model, prompt)
    try:
        data = json.loads(raw[raw.find("{") : raw.rfind("}") + 1])
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"review agent output unreadable: {exc}") from exc
    return {
        "approved": not data.get("blockers"),
        "blockers": list(data.get("blockers") or []),
        "suggestions": list(data.get("suggestions") or []),
        "questions": list(data.get("questions") or []),
    }


def _fix_spec(path: Path, last: dict, *, model: str, client: object, issue_id: int, pr_number: int) -> None:
    text = path.read_text(encoding="utf-8")
    if skip_agents():
        blockers = last.get("blockers") or []
        extra = "\n".join(f"- {item}" for item in blockers)
        if "驗收" not in text:
            text += "\n## 驗收\n- 完成後可觀察結果。\n"
        text += f"\n## 調整\n{extra}\n"
        path.write_text(text, encoding="utf-8")
        return
    prompt = (
        "請用繁體中文修正規格，保留目標、範圍、驗收、失敗與邊界、未決問題。只覆寫檔案內容。\n"
        f"必須修正：{last.get('blockers')}\n規格：\n{text}"
    )
    updated = call_agent(model, prompt)
    if not updated.strip():
        raise RuntimeError("fix agent returned empty spec")
    path.write_text(updated, encoding="utf-8")


def run_spec(
    *,
    issue_id: int,
    run_id: str,
    github: object | None = None,
    cfg: dict | None = None,
    review_fixture: dict | None = None,
    commit_fn=None,
) -> dict:
    workflow = cfg or load_workflow()
    repo = str((workflow.get("github") or {}).get("repo") or "")
    client = github or LiveGitHub(repo)
    issue_before = read_issue(client, issue_id)
    owner = resolve_slot(workflow, "A", stage="spec")["model"]
    reviewer = resolve_slot(workflow, "B", stage="spec")["model"]
    published = publish_for_issue(client, issue_id, repo=repo)
    pr_number = int(published["pr"]["number"])
    branch = str(published["branch"])
    run_id = published["run_id"]
    if not models_are_distinct(workflow):
        reject_same_models(client, issue_id)
        from coding_workflow.github.pulls import block_pull

        block_pull(
            client,
            pr_number,
            reason="生成與校驗模型相同，本次 Spec 拒絕開工",
            next_step="改成不同模型後再以 Spec_Approved 放行，或 Abort",
        )
        raise SystemExit("spec generate and review models must differ")
    try:
        return _run_spec_after_publish(
            client=client,
            issue_id=issue_id,
            repo=repo,
            pr_number=pr_number,
            branch=branch,
            run_id=run_id,
            workflow=workflow,
            owner=owner,
            reviewer=reviewer,
            review_fixture=review_fixture,
            commit_fn=commit_fn,
            issue_before=issue_before,
        )
    except Exception as exc:  # noqa: BLE001
        from coding_workflow.github.pulls import block_pull

        labels = list(client.get_pull(pr_number).get("labels") or [])  # type: ignore[attr-defined]
        if "Abort" not in labels:
            block_pull(
                client,
                pr_number,
                reason=str(exc) or "Spec 失敗",
                next_step="人工確認後只能改成 Spec_Approved 或 Abort",
            )
        raise


def _run_spec_after_publish(
    *,
    client: object,
    issue_id: int,
    repo: str,
    pr_number: int,
    branch: str,
    run_id: str,
    workflow: dict,
    owner: str,
    reviewer: str,
    review_fixture: dict | None,
    commit_fn,
    issue_before: dict,
) -> dict:
    ensure_run_dirs(run_id)
    publish_commit = _commit_or_fail(
        repo=repo,
        run_id=run_id,
        spec_path=docs_dir(run_id) / "publish.md",
        branch=branch,
        message=f"spec: publish {run_id}",
        commit_fn=commit_fn,
    ) if (docs_dir(run_id) / "publish.md").exists() else (
        commit_fn(docs_dir(run_id), "publish") if commit_fn else f"publish-{pr_number}"
    )
    record_substage(
        client,
        pr_number=pr_number,
        run_id=run_id,
        kind="publish",
        summary="已開或沿用草稿變更請求",
        commit=str(publish_commit),
        next_step="初判介入等級",
    )
    from coding_workflow.workflows.spec.loop import collect_sources

    sources = collect_sources(client, issue_id=issue_id, pr_number=pr_number)
    from coding_workflow.paths import run_dir as _run_dir

    cache = load_github_json(_run_dir(run_id))
    classify_issue_input = dict(issue_before)
    if cache.get("issue_labels"):
        classify_issue_input["labels"] = list(cache.get("issue_labels") or [])
    if cache.get("issue_title"):
        classify_issue_input["title"] = cache.get("issue_title")
    if cache.get("issue_body") is not None:
        classify_issue_input["body"] = cache.get("issue_body")
    classify_issue_input["comments"] = list(sources["issue"].get("comments") or issue_before.get("comments") or [])
    grade = classify_issue(classify_issue_input)
    existing_complexity = [
        name for name in client.get_pull(pr_number).get("labels") or [] if str(name).startswith("Complexity_")  # type: ignore[attr-defined]
    ]
    if len(existing_complexity) == 1:
        kept = existing_complexity[0]
        grade = {
            **grade,
            "label": kept,
            "level": {label: level for level, label in LABELS.items()}.get(kept, grade["level"]),
        }
    apply_grade(client, pr_number, grade, run_id=run_id)
    spec_path = docs_dir(run_id) / "spec.md"
    if spec_path.is_file():
        from coding_workflow.workflows.spec.loop import fold_sources_into_spec

        fold_sources_into_spec(spec_path, sources)
    else:
        generate_from_sources(client, issue_id=issue_id, pr_number=pr_number, path=spec_path)
    if not skip_agents():
        prompt = (
            "請依 Issue 與留言用繁體中文寫規格，必須含目標、範圍、驗收、失敗與邊界、未決問題。\n"
            f"Issue: {sources['issue']}\nPR comments: {sources['pr_comments']}"
        )
        generated = call_agent(owner, prompt)
        if generated.strip():
            spec_path.write_text(generated, encoding="utf-8")
    gen_commit = _commit_or_fail(
        repo=repo,
        run_id=run_id,
        spec_path=spec_path,
        branch=branch,
        message=f"spec: generate {run_id}",
        commit_fn=commit_fn,
    )
    mark_generated(run_id, spec_path, gen_commit)
    evidence = classify_issue(
        {
            **classify_issue_input,
            "body": spec_path.read_text(encoding="utf-8"),
            "comments": list(classify_issue_input.get("comments") or []),
        }
    )
    if evidence["level"] in {"Architecture", "Security"}:
        upgraded = upgrade_grade(grade, evidence["level"])
        if upgraded["level"] != grade["level"]:
            grade = upgraded
            apply_grade(client, pr_number, grade, run_id=run_id)
    record_substage(
        client,
        pr_number=pr_number,
        run_id=run_id,
        kind="generate",
        summary="已寫出繁體中文規格",
        commit=gen_commit,
        next_step="校驗規格",
    )

    def review_fn(text: str, n: int) -> dict:
        verdict = _review_verdict(text, n, model=reviewer, fixture=review_fixture)
        add_comment(
            client,
            source="pr",
            number=pr_number,
            body=format_review_comment(
                n=n,
                approved=not verdict.get("blockers"),
                blockers=list(verdict.get("blockers") or []),
                suggestions=list(verdict.get("suggestions") or []),
            ),
            kind="review_round",
        )
        return verdict

    def fix_fn(path: Path, last: dict) -> None:
        _fix_spec(path, last, model=owner, client=client, issue_id=issue_id, pr_number=pr_number)
        sha = _commit_or_fail(
            repo=repo,
            run_id=run_id,
            spec_path=path,
            branch=branch,
            message=f"spec: fix {run_id}",
            commit_fn=commit_fn,
        )
        record_substage(
            client,
            pr_number=pr_number,
            run_id=run_id,
            kind="fix",
            summary="已依校驗結果調整規格",
            commit=sha,
            next_step="再次校驗",
        )

    from coding_workflow.github.pulls import read_comments
    from coding_workflow.workflows.spec.loop import next_resume_review

    existing = read_comments(client, source="pr", number=pr_number)
    from coding_workflow.review.comments import parse_review_rounds, used_review_rounds

    rounds = parse_review_rounds(existing)
    used = used_review_rounds(existing) if existing else 0
    from coding_workflow.state import load_state
    from coding_workflow.paths import run_dir

    checkpoint = str(load_state(run_dir(run_id)).get("checkpoint") or "")
    if rounds and rounds[-1].get("approved"):
        looped = {"status": "passed", "used": used, "last": rounds[-1], "checkpoint": "reviewed"}
    elif used >= 3:
        looped = {"status": "blocked", "used": 3, "last": rounds[-1] if rounds else {}, "checkpoint": "reviewed"}
    else:
        if rounds and not rounds[-1].get("approved") and checkpoint != "fixed":
            last = {"approved": False, "blockers": ["延續未通過的校驗"], "n": used}
            fix_fn(spec_path, last)
        looped = run_review_fix_loop(
            client,
            issue_id=issue_id,
            pr_number=pr_number,
            spec_path=spec_path,
            review_fn=review_fn,
            fix_fn=fix_fn,
            start_n=used + 1,
        )
    record_substage(
        client,
        pr_number=pr_number,
        run_id=run_id,
        kind="review",
        summary="已完成校驗迴圈",
        commit=gen_commit,
        next_step="判定閘門",
    )
    from coding_workflow.workflows.spec.loop import reread_gate_inputs, write_spec_end_status

    gate_inputs = reread_gate_inputs(client, pr_number=pr_number, grade=grade, spec_path=spec_path)
    if gate_inputs.get("workflow_status") == "Abort":
        return {
            "run_id": run_id,
            "pr": pr_number,
            "grade": grade,
            "gate": {"auto_advance": False, "conclusion": "blocked"},
            "review": looped,
            "spec_path": str(spec_path),
            "models": {"A": owner, "B": reviewer},
        }
    gate = decide_gate(
        level=grade["level"] if not gate_inputs.get("complexity_label") else {
            "Complexity_BugFix": "BugFix",
            "Complexity_SmallEnhancement": "SmallEnhancement",
            "Complexity_NewFeature": "NewFeature",
            "Complexity_Architecture": "Architecture",
            "Complexity_Security": "Security",
        }.get(gate_inputs["complexity_label"], grade["level"]),
        open_questions=list(gate_inputs.get("open_questions") or grade["open_questions"]),
        review_passed=looped["status"] == "passed",
        blocked=looped["status"] == "blocked",
    )
    write_spec_end_status(client, pr_number, gate["conclusion"], run_id=run_id)
    from coding_workflow.state import write_state
    from coding_workflow.paths import run_dir

    write_state(run_dir(run_id), gate_conclusion=gate["conclusion"], run_id=run_id)
    add_comment(
        client,
        source="pr",
        number=pr_number,
        body=format_gate_comment("review_passed" if looped["status"] == "passed" else "blocked"),
        kind="system_substage",
    )
    return {
        "run_id": run_id,
        "pr": pr_number,
        "grade": grade,
        "gate": gate,
        "review": looped,
        "spec_path": str(spec_path),
        "models": {"A": owner, "B": reviewer},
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
