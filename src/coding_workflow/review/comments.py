"""Frozen Spec comment grammar."""

from __future__ import annotations

import re

REVIEW_RE = re.compile(
    r"## Spec 對抗 · 第 (?P<n>[123])/3 輪\n\*\*結果：\*\* (?P<result>通過|未通過)",
)


def format_review_comment(
    *,
    n: int,
    approved: bool,
    blockers: list[str],
    suggestions: list[str],
) -> str:
    result = "通過" if approved else "未通過"
    lines = [f"## Spec 對抗 · 第 {n}/3 輪", f"**結果：** {result}"]
    if blockers:
        lines.append("**必須修正：**")
        lines.extend(f"- {item}" for item in blockers)
    if suggestions:
        lines.append("**建議：**")
        lines.extend(f"- {item}" for item in suggestions)
    return "\n".join(lines) + "\n"


def parse_review_rounds(comments: list[dict]) -> list[dict]:
    rounds: list[dict] = []
    for item in comments:
        match = REVIEW_RE.search(str(item.get("body") or ""))
        if not match:
            continue
        rounds.append(
            {
                "n": int(match.group("n")),
                "approved": match.group("result") == "通過",
            }
        )
    return rounds


def used_review_n(comments: list[dict]) -> int:
    """Return the highest parsed review round. Unparseable review comments are a progress conflict."""
    return used_review_rounds(comments)


def used_review_rounds(comments: list[dict]) -> int:
    rounds = parse_review_rounds(comments)
    if not rounds:
        bodies = [str(item.get("body") or "") for item in comments]
        if any("Spec 對抗" in body for body in bodies):
            raise RuntimeError("unparseable review comments")
        return 0
    return max(item["n"] for item in rounds)


def format_ack_comment() -> str:
    return "## Spec 回饋已記錄\n**結果：** 只記錄，不重跑 Spec\n"


def format_gate_comment(result: str) -> str:
    if result not in {"review_passed", "human_override", "blocked"}:
        raise ValueError(result)
    return f"## Spec 閘門\n**結果：** {result}\n"


def write_gate_record(client: object, pr_number: int, result: str) -> dict:
    from coding_workflow.github.pulls import add_comment

    return add_comment(
        client,
        source="pr",
        number=pr_number,
        body=format_gate_comment(result),
        kind="system_substage",
    )


def format_substage_comment(*, run_id: str, kind: str, summary: str, commit: str, next_step: str) -> str:
    return (
        f"## Spec 子階段 · {kind}\n"
        f"- run_id: `{run_id}`\n"
        f"- 做了什麼：{summary}\n"
        f"- 證據：`{commit}`\n"
        f"- 下一步：{next_step}\n"
    )
