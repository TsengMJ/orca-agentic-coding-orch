from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pytest

from tests.fakes.github import FakeGitHub


@pytest.fixture
def skip_agents(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CODING_WORKFLOW_SKIP_AGENTS", "1")


@pytest.fixture
def fake_github() -> FakeGitHub:
    return FakeGitHub()


@pytest.fixture
def classify_fixture() -> dict:
    return {
        "level": "BugFix",
        "label": "Complexity_BugFix",
        "reason": "只修既有錯誤",
        "open_questions": [],
    }


@pytest.fixture
def review_pass_fixture() -> dict:
    return {"approved": True, "blockers": [], "suggestions": ["可再補例子"]}


@pytest.fixture
def review_fail_fixture() -> dict:
    return {
        "approved": False,
        "blockers": ["缺少可觀察驗收條件"],
        "suggestions": [],
    }
