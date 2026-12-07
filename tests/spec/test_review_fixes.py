from __future__ import annotations

import os
import unittest

from coding_workflow.github.pulls import find_pr_for_issue
from coding_workflow.paths import docs_dir, run_dir
from coding_workflow.review.comments import format_review_comment
from coding_workflow.server.scheduler import handle_human_gate, handle_pr_feedback, persist_claim, pr_tick, recover_ongoing
from coding_workflow.state import write_state
from coding_workflow.workflows.spec.__main__ import run_spec
from coding_workflow.workflows.spec.publish import publish_for_issue
from tests.fakes.github import FakeGitHub


class ReviewFixTest(unittest.TestCase):
    def setUp(self) -> None:
        os.environ["CODING_WORKFLOW_SKIP_AGENTS"] = "1"

    def test_recovery_dest_conflict_blocks_instead_of_crashing(self) -> None:
        from coding_workflow.paths import docs_dir, run_dir
        from coding_workflow.state import write_github_json

        gh = FakeGitHub()
        gh.add_issue(5, title="export", body="csv", labels=["ongoing"])
        dest = run_dir("TsengMJ-agentic_wallet-pr-1")
        dest.mkdir(parents=True, exist_ok=True)
        docs_dir("TsengMJ-agentic_wallet-pr-1").mkdir(parents=True, exist_ok=True)
        write_github_json(dest, repo="TsengMJ/agentic_wallet", issue=99, pr=1, branch="fix/other", run_id="TsengMJ-agentic_wallet-pr-1")
        persist_claim("TsengMJ/agentic_wallet", gh.get_issue(5))
        recover_ongoing(gh, repo="TsengMJ/agentic_wallet")
        self.assertEqual(len(gh.pulls), 1)
        self.assertIn("Spec_Blocked", next(iter(gh.pulls.values()))["labels"])

    def test_closed_matching_pr_is_blocked_and_not_reopened(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, title="export", labels=["ongoing"])
        gh.add_pr(9, issue_id=5, body="Refs #5", labels=["Spec_Running"], state="closed")
        recover_ongoing(gh, repo="TsengMJ/agentic_wallet")
        self.assertEqual(len(gh.pulls), 1)
        self.assertIn("Spec_Blocked", gh.get_pull(9)["labels"])

    def test_unlabeled_backlog_is_not_treated_as_half_claim(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(8, title="backlog", labels=["bug"])
        from coding_workflow.server.scheduler import recover_half_claims

        recovered = recover_half_claims(gh, repo="TsengMJ/agentic_wallet")
        self.assertEqual(recovered, [])
        self.assertEqual(gh.get_issue(8)["labels"], ["bug"])

    def test_scheduler_publish_then_spec_keeps_bug_grade(self) -> None:
        from coding_workflow.jobs import JobRegistry
        from coding_workflow.server.dispatcher import Dispatcher
        from coding_workflow.server.scheduler import issue_tick
        from coding_workflow.server.settings import server_settings

        gh = FakeGitHub()
        gh.add_issue(4, title="Login timeout", body="button does nothing", labels=["Ready", "bug"])
        dispatcher = Dispatcher(JobRegistry(1), spawn=lambda *a, **k: type("P", (), {"pid": 1, "poll": lambda self: 0})())
        issue_tick(dispatcher, server_settings(), gh, ensure_ok=True)
        result = run_spec(issue_id=4, run_id="x", github=gh, commit_fn=lambda *_a, **_k: "sha")
        self.assertEqual(result["grade"]["level"], "BugFix")
        self.assertIn("Complexity_BugFix", gh.get_pull(result["pr"])["labels"])
        self.assertTrue(str(gh.get_pull(result["pr"])["branch"]).startswith("fix/"))

    def test_bug_label_survives_publish_wipe_for_classify(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(4, title="Login timeout", body="button broken", labels=["ongoing", "bug"])
        result = run_spec(issue_id=4, run_id="x", github=gh, commit_fn=lambda *_a, **_k: "sha")
        self.assertEqual(result["grade"]["level"], "BugFix")
        self.assertIn("Complexity_BugFix", gh.get_pull(result["pr"])["labels"])

    def test_resume_keeps_existing_complexity(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(4, title="Add export", body="csv", labels=["ongoing"])
        published = publish_for_issue(gh, 4, repo="TsengMJ/agentic_wallet")
        gh.set_pull_labels(int(published["pr"]["number"]), ["Spec_Running", "Complexity_BugFix"])
        result = run_spec(issue_id=4, run_id=published["run_id"], github=gh, commit_fn=lambda *_a, **_k: "sha")
        self.assertIn("Complexity_BugFix", gh.get_pull(result["pr"])["labels"])
        self.assertNotIn("Complexity_NewFeature", gh.get_pull(result["pr"])["labels"])

    def test_resume_after_failed_review_fixes_before_next_review(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(4, title="Add export", body="csv", labels=["ongoing", "bug"])
        published = publish_for_issue(gh, 4, repo="TsengMJ/agentic_wallet")
        pr = int(published["pr"]["number"])
        spec_path = docs_dir(published["run_id"]) / "spec.md"
        spec_path.parent.mkdir(parents=True, exist_ok=True)
        spec_path.write_text("# 規格\n## 目標\ncsv\n## 範圍\nx\n## 驗收\ny\n## 失敗\nz\n## 未決問題\n- 無\n", encoding="utf-8")
        gh.add_pull_comment(pr, format_review_comment(n=1, approved=False, blockers=["缺驗收"], suggestions=[]), kind="review_round")
        write_state(run_dir(published["run_id"]), checkpoint="reviewed", run_id=published["run_id"])
        before = spec_path.read_text(encoding="utf-8")
        run_spec(
            issue_id=4,
            run_id=published["run_id"],
            github=gh,
            commit_fn=lambda *_a, **_k: "sha",
            review_fixture={"approved": True, "blockers": [], "suggestions": []},
        )
        after = spec_path.read_text(encoding="utf-8")
        self.assertNotEqual(before, after)
        bodies = [item["body"] for item in gh.get_pull(pr)["comments"]]
        self.assertTrue(any("第 2/3 輪" in body for body in bodies))
        self.assertTrue(any("Spec 子階段 · fix" in body for body in bodies))

    def test_new_issue_comment_is_folded_into_spec(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(4, title="Add export", body="csv", labels=["ongoing", "bug"])
        published = publish_for_issue(gh, 4, repo="TsengMJ/agentic_wallet")
        run_spec(issue_id=4, run_id=published["run_id"], github=gh, commit_fn=lambda *_a, **_k: "sha")
        gh.issues[4]["comments"].append({"author": "mj", "body": "MUST support CSV export", "created_at": "t2"})
        run_spec(
            issue_id=4,
            run_id=published["run_id"],
            github=gh,
            commit_fn=lambda *_a, **_k: "sha",
            review_fixture={"approved": False, "blockers": ["再補留言"], "suggestions": []},
        )
        text = (docs_dir(published["run_id"]) / "spec.md").read_text(encoding="utf-8")
        self.assertIn("MUST support CSV export", text)

    def test_same_models_block_instead_of_staying_running(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(4, title="Add export", body="csv", labels=["ongoing"])
        cfg = {
            "github": {"repo": "TsengMJ/agentic_wallet"},
            "stage_models": {"spec": {"A": "composer-2.5", "B": "composer-2.5"}},
            "slots": {"A": {"model": "composer-2.5"}, "B": {"model": "composer-2.5"}},
        }
        with self.assertRaises(SystemExit):
            run_spec(issue_id=4, run_id="x", github=gh, cfg=cfg, commit_fn=lambda *_a, **_k: "sha")
        pr = find_pr_for_issue(gh, 4)
        self.assertIsNotNone(pr)
        self.assertIn("Spec_Blocked", pr["labels"])

    def test_approved_and_abort_comments_are_written_once(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(3, issue_id=1, labels=["Spec_Approved", "Complexity_NewFeature"])
        pr_tick(gh)
        pr_tick(gh)
        bodies = [item["body"] for item in gh.get_pull(3)["comments"]]
        self.assertEqual(sum("human_override" in body for body in bodies), 1)
        gh.set_pull_labels(3, ["Abort", "Complexity_NewFeature"])
        handle_human_gate(gh, 3)
        handle_human_gate(gh, 3)
        bodies = [item["body"] for item in gh.get_pull(3)["comments"]]
        self.assertEqual(sum("Spec 已中止" in body for body in bodies), 1)

    def test_issue_workflow_label_after_pr_is_conflict(self) -> None:
        gh = FakeGitHub()
        gh.add_issue(5, title="export", labels=["ongoing", "Spec_Running"])
        gh.add_pr(9, issue_id=5, body="Refs #5", labels=["Spec_Running", "Complexity_BugFix"])
        recover_ongoing(gh, repo="TsengMJ/agentic_wallet")
        self.assertIn("Spec_Blocked", gh.get_pull(9)["labels"])

    def test_later_done_comment_gets_another_ack(self) -> None:
        gh = FakeGitHub()
        gh.add_pr(
            3,
            issue_id=1,
            labels=["Spec_Done", "Complexity_NewFeature"],
            comments=[{"author": "mj", "body": "第一次", "created_at": "t", "kind": "human"}],
        )
        handle_pr_feedback(gh, 3, spec_text="原稿")
        gh.pulls[3]["comments"].append({"author": "mj", "body": "第二次", "created_at": "t2", "kind": "human"})
        handle_pr_feedback(gh, 3, spec_text="原稿")
        acks = [item for item in gh.get_pull(3)["comments"] if "Spec 回饋已記錄" in item["body"]]
        self.assertGreaterEqual(len(acks), 2)
        self.assertIn("Spec_Done", gh.get_pull(3)["labels"])


if __name__ == "__main__":
    unittest.main()
