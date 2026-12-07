"""Five-level intervention classification for Spec."""

from __future__ import annotations

LEVELS = (
    "BugFix",
    "SmallEnhancement",
    "NewFeature",
    "Architecture",
    "Security",
)

LABELS = {
    "BugFix": "Complexity_BugFix",
    "SmallEnhancement": "Complexity_SmallEnhancement",
    "NewFeature": "Complexity_NewFeature",
    "Architecture": "Complexity_Architecture",
    "Security": "Complexity_Security",
}

RANK = {name: index for index, name in enumerate(LEVELS)}

SECURITY_WORDS = (
    "auth",
    "oauth",
    "password",
    "permission",
    "wallet",
    "payment",
    "secret",
    "token",
    "權限",
    "錢包",
    "支付",
    "登入",
)
ARCHITECTURE_WORDS = ("architecture", "schema", "migration", "data flow", "架構", "資料流", "遷移")
BUG_WORDS = ("bug", "fix", "crash", "broken", "錯誤", "修復", "壞掉")
SMALL_WORDS = ("typo", "copy", "label", "small", "微調", "文案")


def _text(issue: dict) -> str:
    comments = " ".join(str(item.get("body") or "") for item in issue.get("comments") or [])
    return " ".join(
        [
            str(issue.get("title") or ""),
            str(issue.get("body") or ""),
            comments,
            " ".join(issue.get("labels") or []),
        ]
    ).lower()


def _open_questions(issue: dict) -> list[str]:
    title = str(issue.get("title") or "").strip()
    body = str(issue.get("body") or "").strip()
    questions: list[str] = []
    if not title or not body:
        questions.append("Issue 標題或內文空白，最終目標仍不清楚")
    if "screenshot" in body.lower() or body.startswith("!["):
        questions.append("需求主要在截圖裡，文字目標不足")
    if "但是" in body and "不要" in body:
        questions.append("需求互相矛盾")
    return questions


def classify_issue(issue: dict) -> dict:
    text = _text(issue)
    questions = _open_questions(issue)
    if any(word in text for word in SECURITY_WORDS):
        level = "Security"
        reason = "涉及安全、權限、資產或登入相關變更"
    elif any(word in text for word in ARCHITECTURE_WORDS):
        level = "Architecture"
        reason = "涉及架構、資料流或遷移"
    elif any(word in text for word in BUG_WORDS) or "bug" in (issue.get("labels") or []):
        level = "BugFix"
        reason = "主要是修復既有錯誤"
    elif any(word in text for word in SMALL_WORDS):
        level = "SmallEnhancement"
        reason = "小幅增強，沒有新模組或架構變化"
    else:
        level = "NewFeature"
        reason = "新增功能或行為"
    if questions and RANK[level] < RANK["NewFeature"]:
        level = "NewFeature"
        reason = "需求仍模糊，至少需要人類確認"
    return {
        "level": level,
        "label": LABELS[level],
        "reason": reason,
        "open_questions": questions,
    }


def apply_grade(client: object, pr_number: int, grade: dict, *, run_id: str, root=None) -> list[str]:
    from coding_workflow.github.labels import swap_complexity
    from coding_workflow.paths import run_dir
    from coding_workflow.state import write_state

    labels = swap_complexity(client, pr_number, grade["label"])
    cache = run_dir(run_id, root)
    cache.mkdir(parents=True, exist_ok=True)
    write_state(
        cache,
        checkpoint="classified",
        level=grade["level"],
        complexity_label=grade["label"],
        open_questions=list(grade.get("open_questions") or []),
        run_id=run_id,
    )
    return labels


def upgrade_grade(current: dict, new_level: str) -> dict:
    if new_level not in RANK:
        raise ValueError(f"unknown level: {new_level}")
    if RANK[new_level] <= RANK[current["level"]]:
        return dict(current)
    updated = dict(current)
    updated["level"] = new_level
    updated["label"] = LABELS[new_level]
    updated["reason"] = f"等級上修為 {new_level}"
    return updated
