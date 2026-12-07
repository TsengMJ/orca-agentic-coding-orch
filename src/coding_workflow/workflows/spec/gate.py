"""Pure Spec gate table."""

from __future__ import annotations

LOW = {"BugFix", "SmallEnhancement"}


def decide_gate(*, level: str, open_questions: list[str], review_passed: bool, blocked: bool) -> dict:
    auto_advance = (
        (not blocked)
        and review_passed
        and level in LOW
        and not open_questions
    )
    if blocked or not review_passed:
        conclusion = "blocked"
    elif auto_advance:
        conclusion = "auto_advance"
    else:
        conclusion = "wait_human"
    return {"auto_advance": auto_advance, "conclusion": conclusion}
