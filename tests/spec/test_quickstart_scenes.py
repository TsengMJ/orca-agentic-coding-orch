from __future__ import annotations

import os
import unittest
from pathlib import Path

from coding_workflow.github.labels import ensure_labels, load_catalog, replace_exclusive_status
from coding_workflow.github.pulls import add_comment
from coding_workflow.jobs import JobRegistry
from coding_workflow.paths import docs_dir
from coding_workflow.review.comments import format_review_comment
from coding_workflow.server.dispatcher import Dispatcher
from coding_workflow.server.scheduler import (
    apply_gate_labels,
    handle_human_gate,
    handle_pr_feedback,
    issue_tick,
    persist_claim,
    pr_tick,
    recover_half_claims,
    recover_ongoing,
)
from coding_workflow.server.settings import server_settings
from coding_workflow.state import write_state
from coding_workflow.workflows.spec.__main__ import run_spec
from coding_workflow.workflows.spec.classify import classify_issue, upgrade_grade
from coding_workflow.workflows.spec.gate import decide_gate
from coding_workflow.workflows.spec.loop import generate_spec, next_resume_review, reread_gate_inputs
from tests.fakes.github import FakeGitHub


def _dispatcher() -> Dispatcher:
    return Dispatcher(JobRegistry(1), spawn=lambda *a, **k: type("P", (), {"pid": 1, "poll": lambda self: 0})())


class QuickstartScenesTest(unittest.TestCase):
    def test_scene_1_ensure_labels_and_exclusive_replace(self) -> None:
        gh = FakeGitHub()
        catalog = ensure_labels(gh, load_catalog())
        self.assertTrue(catalog.ensure_ok)
        self.assertIn("ongoing", gh.labels)
        self.assertIn("Complexity_BugFix", gh.labels)
        gh.add_pr(1, issue_id=1, labels=["Spec_Running", "Complexity_BugFix"])
        replace_exclusive_status(gh, 1, "Spec_Done", load_catalog())
        self.assertIn("Complexity_BugFix", gh.get_pull(1)["labels"])

        failed = FakeGitHub(fail_ensure={"ongoing"})
        result = ensure_labels(failed, load_catalog())
        self.assertFalse(result.ensure_ok)
        self.assertIn("ongoing", result.last_error)
        failed.add_issue(2, title="blocked start", labels=["Ready"])
        tick = issue_tick(_dispatcher(), server_settings(), failed, ensure_ok=False)
        self.assertEqual(tick["reason"], "label-ensure-failed")
        self.assertEqual(failed.get_issue(2)["labels"], ["Ready"])

    def test_scene_2_claim_opens_pr_before_spec(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(
            4,
            title="Add export",
            body="短",
            labels=["Ready", "bug"],
            comments=[{"author": "mj", "body": "必須含 CSV", "created_at": "t"}],
        )
        issue_tick(_dispatcher(), server_settings(), gh, ensure_ok=True)
        self.assertEqual(gh.get_issue(4)["labels"], ["ongoing"])
        self.assertEqual(len(gh.pulls), 1)
        pr = next(iter(gh.pulls.values()))
        self.assertIn("Refs #4", pr["body"])
        self.assertTrue(pr["branch"].startswith("fix/"))
        self.assertFalse((docs_dir("TsengMJ-agentic_wallet-pr-1") / "spec.md").exists())

        os.environ["CODING_WORKFLOW_SKIP_AGENTS"] = "1"
        result = run_spec(
            issue_id=4,
            run_id="TsengMJ-agentic_wallet-pr-1",
            github=gh,
            commit_fn=lambda *_a, **_k: "sha-spec",
        )
        text = Path(result["spec_path"]).read_text(encoding="utf-8")
        self.assertIn("必須含 CSV", text)
        self.assertTrue(any("\u4e00" <= ch <= "\u9fff" for ch in text))

    def test_scene_3_gate_table(self) -> None:
        self.assertEqual(
            decide_gate(level="BugFix", open_questions=[], review_passed=True, blocked=False)["conclusion"],
            "auto_advance",
        )
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Spec_Running", "Complexity_BugFix"])
        apply_gate_labels(gh, 3, conclusion="auto_advance")
        self.assertIn("Plan_Running", gh.get_pull(3)["labels"])
        self.assertIn("Complexity_BugFix", gh.get_pull(3)["labels"])
        self.assertEqual(
            decide_gate(level="NewFeature", open_questions=[], review_passed=True, blocked=False)["conclusion"],
            "wait_human",
        )
        self.assertEqual(
            decide_gate(level="Security", open_questions=[], review_passed=True, blocked=False)["conclusion"],
            "wait_human",
        )
        self.assertEqual(
            decide_gate(level="Architecture", open_questions=[], review_passed=True, blocked=False)["conclusion"],
            "wait_human",
        )
        upgraded = upgrade_grade(
            classify_issue({"title": "fix: typo", "body": "label", "labels": ["bug"], "comments": []}),
            "Architecture",
        )
        self.assertEqual(
            decide_gate(
                level=upgraded["level"],
                open_questions=list(upgraded.get("open_questions") or []),
                review_passed=True,
                blocked=False,
            )["conclusion"],
            "wait_human",
        )

        auto = FakeGitHub()
        auto.add_pr(8, issue_id=2, labels=["Spec_Running", "Complexity_BugFix"])
        run_id = "TsengMJ-agentic_wallet-pr-8"
        from coding_workflow.paths import run_dir

        cache = run_dir(run_id)
        cache.mkdir(parents=True, exist_ok=True)
        write_state(cache, gate_conclusion="auto_advance", run_id=run_id)
        pr_tick(auto)
        self.assertIn("Plan_Running", auto.get_pull(8)["labels"])
        self.assertIn("Complexity_BugFix", auto.get_pull(8)["labels"])

    def test_scene_4_done_and_blocked_do_not_rerun(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(
            3,
            issue_id=1,
            labels=["Spec_Done", "Complexity_NewFeature"],
            comments=[{"author": "mj", "body": "請改", "created_at": "t", "kind": "human"}],
        )
        handle_pr_feedback(gh, 3, spec_text="原稿")
        self.assertIn("Spec_Done", gh.get_pull(3)["labels"])
        self.assertTrue(any("Spec 回饋已記錄" in c["body"] for c in gh.get_pull(3)["comments"]))
        gh.set_pull_labels(3, ["Spec_Blocked", "Complexity_NewFeature"])
        handle_pr_feedback(gh, 3, spec_text="原稿")
        self.assertIn("Spec_Blocked", gh.get_pull(3)["labels"])
        gh.set_pull_labels(3, ["Spec_Approved", "Complexity_NewFeature"])
        result = handle_human_gate(gh, 3)
        self.assertFalse(result["rerun_spec"])
        self.assertTrue(any("human_override" in c["body"] for c in gh.get_pull(3)["comments"]))

    def test_scene_5_recover_ongoing_before_ready(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(1, title="in flight", labels=["ongoing"])
        gh.add_issue(2, title="new", labels=["Ready"])
        recovered = recover_ongoing(gh, repo="TsengMJ/agentic_wallet")
        self.assertEqual(len(gh.pulls), 1)
        self.assertEqual(recovered[0]["action"], "published")
        self.assertNotIn("Ready", gh.get_issue(1)["labels"])

        existing = FakeGitHub()
        existing.add_issue(1, title="renamed", labels=["ongoing"])
        existing.add_pr(9, issue_id=1, body="Refs #1", labels=["Spec_Running", "Complexity_BugFix"])
        recover_ongoing(existing, repo="TsengMJ/agentic_wallet")
        self.assertEqual(list(existing.pulls), [9])

        body = format_review_comment(n=1, approved=False, blockers=["缺驗收"], suggestions=[])
        self.assertEqual(next_resume_review([{"body": body}]), 2)

        live = FakeGitHub()
        live.add_issue(5, title="export", labels=["ongoing"])
        live.add_pr(9, issue_id=5, body="Refs #5", labels=["Spec_Running"])
        registry = JobRegistry(1)

        class FakeProc:
            pid = 4242

            def poll(self):
                return None

        registry.add("spec:TsengMJ-agentic_wallet-pr-9", FakeProc())  # type: ignore[arg-type]
        attached = recover_ongoing(live, repo="TsengMJ/agentic_wallet", registry=registry)
        self.assertTrue(any(item.get("action") == "attach" for item in attached))
        self.assertFalse(any(item.get("dispatch") == "spec" for item in attached))

        for status in ("Spec_Done", "Spec_Blocked", "Spec_Approved", "Plan_Running"):
            terminal = FakeGitHub()
            terminal.add_issue(5, title="done", labels=["ongoing"])
            terminal.add_pr(9, issue_id=5, body="Refs #5", labels=[status, "Complexity_NewFeature"])
            result = recover_ongoing(terminal, repo="TsengMJ/agentic_wallet")
            self.assertFalse(any(item.get("dispatch") == "spec" for item in result))

    def test_scene_6_conflict_half_claim_and_abort(self) -> None:
        gh = FakeGitHub()
        issue = gh.add_issue(5, title="half", labels=["bug"])
        persist_claim("TsengMJ/agentic_wallet", issue)
        recover_half_claims(gh, repo="TsengMJ/agentic_wallet")
        self.assertIn("ongoing", gh.get_issue(5)["labels"])
        gh.add_pr(8, issue_id=5, body="Refs #5", labels=["Abort", "Complexity_BugFix"])
        apply_gate_labels(gh, 8, conclusion="auto_advance")
        self.assertIn("Abort", gh.get_pull(8)["labels"])
        self.assertNotIn("Plan_Running", gh.get_pull(8)["labels"])

        conflict = FakeGitHub()
        conflict.add_issue(5, title="export", labels=["ongoing"])
        conflict.add_pr(9, issue_id=5, body="Refs #5", labels=["Spec_Running", "Complexity_BugFix", "Complexity_Security"])
        recover_ongoing(conflict, repo="TsengMJ/agentic_wallet")
        self.assertIn("Spec_Blocked", conflict.get_pull(9)["labels"])

        failing = FakeGitHub(fail_comments=True)
        failing.add_pr(1, issue_id=2)
        with self.assertRaises(RuntimeError):
            add_comment(failing, source="pr", number=1, body="x", kind="system_substage")

        for status in ("Spec_Running", "Spec_Done", "Spec_Blocked"):
            abort = FakeGitHub()
            abort.add_pr(3, issue_id=1, labels=[status, "Complexity_BugFix"])
            abort.set_pull_labels(3, ["Abort", "Complexity_BugFix"])
            result = handle_human_gate(abort, 3)
            self.assertEqual(result["action"], "abort")
            self.assertFalse(result["advance"])


class GateRereadTest(unittest.TestCase):
    def test_gate_rereads_open_questions_from_spec(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Spec_Running", "Complexity_BugFix"])
        path = docs_dir("gate-reread") / "spec.md"
        generate_spec(
            path,
            issue={"id": 1, "title": "fix", "body": "", "comments": []},
            pr_comments=[],
        )
        grade = {"level": "BugFix", "open_questions": []}
        inputs = reread_gate_inputs(gh, pr_number=3, grade=grade, spec_path=path)
        self.assertTrue(inputs["open_questions"])


if __name__ == "__main__":
    unittest.main()
