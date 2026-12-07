"""One Spec review round."""

from __future__ import annotations


def judge_review(verdict: dict, *, n: int) -> dict:
    blockers = list(verdict.get("blockers") or [])
    suggestions = list(verdict.get("suggestions") or [])
    questions = list(verdict.get("questions") or [])
    approved = len(blockers) == 0
    return {
        "n": n,
        "approved": approved,
        "blockers": blockers,
        "suggestions": suggestions,
        "questions": questions,
    }


def next_review_action(result: dict, *, used: int) -> str:
    if result.get("approved"):
        return "pass"
    if used >= 3:
        return "blocked"
    return "fix"
