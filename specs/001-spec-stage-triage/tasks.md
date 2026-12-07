# Tasks: Spec 階段分流與恢復

**Input**: Design documents from `/specs/001-spec-stage-triage/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: 本功能要求測試。憲法要求排程、分發、恢復、適配器、工作流狀態與留言寫回都要有對應測試。計畫要求每一切片有 pytest。先寫失敗測試，再寫實作。

**Commit / push**: 每一項任務完工後，必須只提交該任務範圍的變更，並把該提交 push 到遠端。未 push 不得勾選完成，也不得開始下一項。

**Organization**: 任務依使用者故事分組，便於獨立實作與驗證。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 可平行（不同檔、不依賴未完成任務）
- **[Story]**: 僅使用者故事階段使用 `[US1]` / `[US2]` / `[US3]`
- 描述必須含確切檔案路徑

## Path Conventions

- 新實作：`src/coding_workflow/`、`tests/`
- 本功能文件：`specs/001-spec-stage-triage/`
- 舊 `scripts/` 可留著，但不得當新控制面執行入口

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 先過憲法閘門，再建立新版本目錄、設定與假 GitHub 測試骨架

- [X] T001 以 `/speckit-constitution` 修訂 `.specify/memory/constitution.md`：寫入低介入可跳過規格人類批准，以及 `Spec_Done`／`Spec_Blocked` 期間留言只記錄不重審；未完成不得開始後續實作。完工後提交並 push
- [X] T002 [P] 建立 `src/coding_workflow/github/__init__.py` 空套件。完工後提交並 push
- [X] T003 [P] 建立 `src/coding_workflow/review/__init__.py` 空套件。完工後提交並 push
- [X] T004 [P] 建立 `src/coding_workflow/workflows/spec/__init__.py` 空套件。完工後提交並 push
- [X] T005 [P] 建立測試目錄骨架 `tests/github/`、`tests/spec/`、`tests/server/`、`tests/fakes/`。完工後提交並 push
- [X] T006 在 `config/workflow.yaml` 新增 Spec 標籤目錄：`ongoing` 與五個 `Complexity_*` 放在獨立鍵，不併入會被互斥清掉的工作流狀態集合。對應 `data-model.md` 的 `LabelCatalog.exclusive_status` 與 `LabelCatalog.durable_metadata`。完工後提交並 push
- [X] T007 讓 `src/coding_workflow/config.py` 與 `src/coding_workflow/server/settings.py` 讀取 T006 的兩份標籤目錄。完工後提交並 push
- [X] T008 在 `tests/fakes/github.py` 建立假 GitHub：可列出／改 Issue 與 PR 標籤、讀寫留言、開草稿 PR、模擬 ensure 失敗與留言失敗。完工後提交並 push
- [X] T009 在 `tests/conftest.py` 提供 `skip_agents`、固定 classify fixture、固定 review fixture，供後續測試不依賴活模型。完工後提交並 push

**Checkpoint**: 憲法已對齊；新套件與假 GitHub 可被測試匯入

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 標籤、適配器、留言、run_id、健康檢查。所有使用者故事都依賴本階段

**⚠️ CRITICAL**: 本階段完成前不得開始使用者故事實作

### Tests for Foundational

- [X] T010 [P] 撰寫失敗測試 `tests/github/test_label_catalog.py`：`LabelCatalog.exclusive_status` 與 `LabelCatalog.durable_metadata` 必須分開。完工後提交並 push
- [X] T011 [P] 撰寫失敗測試 `tests/github/test_ensure_labels.py`：缺標先建立；`LabelCatalog.ensure_ok` 為假時 `LabelCatalog.last_error` 留下失敗名稱。完工後提交並 push
- [X] T012 [P] 撰寫失敗測試 `tests/github/test_exclusive_status.py`：互斥替換後 `PullRequest.workflow_status` 只剩一個，且 `PullRequest.complexity_label` 仍在。完工後提交並 push
- [X] T013 [P] 撰寫失敗測試 `tests/github/test_complexity_swap.py`：上修後只留一個 `PullRequest.complexity_label`。完工後提交並 push
- [X] T014 [P] 撰寫失敗測試 `tests/github/test_issue_read.py`：讀取 `Issue.id`、`Issue.title`、`Issue.body`、`Issue.comments`、`Issue.state`、`Issue.labels`。完工後提交並 push
- [X] T015 [P] 撰寫失敗測試 `tests/github/test_claim_order.py`：先加 `ongoing` 再摘 `Ready`；兩標並存以 `ongoing` 為準。完工後提交並 push
- [X] T016 [P] 撰寫失敗測試 `tests/github/test_branch_before_wipe.py`：清 `Issue.labels` 前依 `bug` 或 `fix:` 決定 `PullRequest.branch`。完工後提交並 push
- [X] T017 [P] 撰寫失敗測試 `tests/github/test_pr_publish.py`：無 PR 則開草稿；有則沿用；`PullRequest.draft` 為真；`PullRequest.body` 含 `Refs #<issue>`。完工後提交並 push
- [X] T018 [P] 撰寫失敗測試 `tests/github/test_comments.py`：`Comment.source`、`Comment.author`、`Comment.body`、`Comment.created_at`、`Comment.kind` 可讀可寫；寫入失敗視為未完成。完工後提交並 push
- [X] T019 [P] 撰寫失敗測試 `tests/github/test_github_json.py`：`WorkflowRun` 的 `github.json` 快取含 `repo`、`issue`、`pr`、`branch`、`run_id`。完工後提交並 push
- [X] T020 [P] 撰寫失敗測試 `tests/github/test_run_id_relocate.py`：`WorkflowRun.run_id` 從 issue-id 改掛 pr-id；目標目錄已存在則失敗。完工後提交並 push
- [X] T021 [P] 撰寫失敗測試 `tests/server/test_health_ensure.py`：`/health` 露出 `ensure_ok` 與失敗名稱。完工後提交並 push

### Implementation for Foundational

- [X] T022 在 `src/coding_workflow/github/labels.py` 實作 `data-model.md` 的 `LabelCatalog.exclusive_status` 與 `LabelCatalog.durable_metadata` 讀取。完工後提交並 push
- [X] T023 在 `src/coding_workflow/github/labels.py` 實作 ensure-labels，寫入 `data-model.md` 的 `LabelCatalog.ensure_ok` 與 `LabelCatalog.last_error`。完工後提交並 push
- [X] T024 在 `src/coding_workflow/github/labels.py` 實作互斥替換：只清 `data-model.md` 的 `LabelCatalog.exclusive_status`，保留 `PullRequest.complexity_label`。重試後仍失敗則回報失敗，不得假裝完成。完工後提交並 push
- [X] T025 在 `src/coding_workflow/github/labels.py` 實作複雜度置換，保證同時只有一個 `data-model.md` 的 `PullRequest.complexity_label`。完工後提交並 push
- [X] T026 在 `src/coding_workflow/github/issues.py` 實作讀取 `data-model.md` 的 `Issue.id`、`Issue.title`、`Issue.body`、`Issue.comments`、`Issue.state`、`Issue.labels`。讀取失敗不得當成沒有 Ready。完工後提交並 push
- [X] T027 在 `src/coding_workflow/github/issues.py` 實作領取：先寫 `data-model.md` 的 `Issue.labels` 為 `ongoing`，再移除 `Ready`。完工後提交並 push
- [X] T028 在 `src/coding_workflow/github/issues.py` 實作清標前分支判定，產出 `data-model.md` 的 `PullRequest.branch` 與 `WorkflowRun.branch`。完工後提交並 push
- [X] T029 在 `src/coding_workflow/github/issues.py` 實作 PR 開出後把 `data-model.md` 的 `Issue.labels` 收成只留 `ongoing`。完工後提交並 push
- [X] T030 在 `src/coding_workflow/github/pulls.py` 實作依 `Refs #N` 尋找進行中 PR，對上 `data-model.md` 的 `PullRequest.number` 與 `PullRequest.issue_id`。完工後提交並 push
- [X] T031 在 `src/coding_workflow/github/pulls.py` 實作立刻開或沿用草稿 PR：寫入 `data-model.md` 的 `PullRequest.draft`、`PullRequest.body`、`PullRequest.state`。同一 Issue 不得再開第二張。完工後提交並 push
- [X] T032 在 `src/coding_workflow/github/pulls.py` 實作 PR 標 `data-model.md` 的 `PullRequest.workflow_status=Spec_Running`。完工後提交並 push
- [X] T033 在 `src/coding_workflow/github/pulls.py` 實作讀寫 `data-model.md` 的 `Comment.source`、`Comment.author`、`Comment.body`、`Comment.created_at`、`Comment.kind`。寫入失敗則該次進度未完成。完工後提交並 push
- [X] T034 在 `src/coding_workflow/github/pulls.py` 實作把開 PR 前的系統留言摘要補到 PR 的 `data-model.md` `PullRequest.comments`。完工後提交並 push
- [X] T035 在 `src/coding_workflow/state.py` 寫入與讀取 `data-model.md` 的 `WorkflowRun.github.json` 快取欄位。衝突時以平台為準。完工後提交並 push
- [X] T036 在 `src/coding_workflow/paths.py` 實作 `data-model.md` 的 `WorkflowRun.run_id` 改掛 `aac/docs/` 與 `aac/.run/`；目標已存在不得覆寫。完工後提交並 push
- [X] T037 在 `src/coding_workflow/jobs.py` 增加 run_id 重綁，讓改掛後工作登錄不再指向舊 id。完工後提交並 push
- [X] T038 在 `src/coding_workflow/server/health.py` 露出 `LabelCatalog.ensure_ok` 與 `LabelCatalog.last_error`。完工後提交並 push
- [X] T039 在 `src/coding_workflow/server/supervisor.py` 啟動時先 ensure-labels；`ensure_ok` 為假則不領 Ready、不做會改標籤的恢復寫入。完工後提交並 push
- [X] T040 更新 `src/coding_workflow/workflows/registry.py` 與 `src/coding_workflow/server/dispatcher.py`：`spec` 套件可匯入後才允許分發；仍不得回退舊 `scripts/` 入口。完工後提交並 push
- [X] T041 跑 `uv run pytest tests/github tests/server/test_health_ensure.py -q`，確認 Phase 2 測試通過。完工後提交並 push

**Checkpoint**: 假 GitHub 上可補標、領取、開 PR、改掛 run_id；健康檢查看得到 ensure 結果

---

## Phase 3: User Story 1 - 從 Ready Issue 產出可審規格並判定介入等級 (Priority: P1) 🎯 MVP

**Goal**: 巡檢領取 Ready Issue，立刻開或沿用草稿 PR，產出繁體中文規格，打上介入等級與複雜度標籤，並在校驗後給出自動前進或等人結論

**Independent Test**: 只準備一張 Ready Issue。巡檢後、規格寫出前已有對應 PR。Issue 只留 `ongoing`。跑完後有繁中規格、一個介入等級、恰好一個 `Complexity_*`，以及要人介入或可自動前進的結論

### Tests for User Story 1

> 先寫這些測試，確認失敗後再實作

- [X] T042 [P] [US1] 撰寫失敗測試 `tests/server/test_issue_poll_claim.py`：Ready 被領成 `ongoing`，同一 Issue 不會開工兩次。完工後提交並 push
- [X] T043 [P] [US1] 撰寫失敗測試 `tests/spec/test_publish_before_spec.py`：規格尚未寫出前已有草稿 PR，`Issue.labels` 只留 `ongoing`。完工後提交並 push
- [X] T044 [P] [US1] 撰寫失敗測試 `tests/spec/test_classify.py`：`InterventionGrade.level`、`InterventionGrade.label`、`InterventionGrade.reason`；空白／截圖／矛盾／未決問題至少升到需人類確認。完工後提交並 push
- [X] T045 [P] [US1] 撰寫失敗測試 `tests/spec/test_classify_upgrade.py`：`InterventionGrade` 只上修不下修；上修後換 `Complexity_*`。完工後提交並 push
- [X] T046 [P] [US1] 撰寫失敗測試 `tests/spec/test_generate_spec.py`：`SpecDocument.path`、`SpecDocument.language`、`SpecDocument.sources` 含正文與留言；無留言須註明。完工後提交並 push
- [X] T047 [P] [US1] 撰寫失敗測試 `tests/spec/test_reread_comments.py`：生成／調整／校驗開始前重讀 `Issue.comments` 與 PR 人類回饋。完工後提交並 push
- [X] T048 [P] [US1] 撰寫失敗測試 `tests/review/test_review_round.py`：`ReviewRound.n`、`ReviewRound.approved`、`ReviewRound.blockers`、`ReviewRound.suggestions`、`ReviewRound.questions`；無 blocker 即通過；最多 3 次。完工後提交並 push
- [X] T049 [P] [US1] 撰寫失敗測試 `tests/review/test_comment_grammar.py`：校驗留言符合 `contracts/review-comments.md` 的 `ReviewRound` 文法。完工後提交並 push
- [X] T050 [P] [US1] 撰寫失敗測試 `tests/spec/test_same_model_reject.py`：生成與校驗模型相同則不得開始。完工後提交並 push
- [X] T051 [P] [US1] 撰寫失敗測試 `tests/spec/test_substage_record.py`：`SubstageRecord.kind`、`SubstageRecord.commit`、`SubstageRecord.comment`、`SubstageRecord.completed_at`；缺 commit 或繁中留言則未完成。完工後提交並 push
- [X] T052 [P] [US1] 撰寫失敗測試 `tests/spec/test_incomplete_issue_still_specs.py`：不完整 Issue 仍寫出 `SpecDocument` 必填欄位與未決問題。完工後提交並 push

### Implementation for User Story 1

- [X] T053 [US1] 在 `src/coding_workflow/server/scheduler.py` 實作 Issue 巡檢：只從 open + `Ready` 且沒有 `ongoing` 的工作項開工。完工後提交並 push
- [X] T054 [US1] 在 `src/coding_workflow/server/scheduler.py` 呼叫領取，寫入 `data-model.md` 的 `WorkflowRun.checkpoint=claimed` 與 `WorkflowRun.issue_id`。完工後提交並 push
- [X] T055 [US1] 在 `src/coding_workflow/server/dispatcher.py` 以 `coding_workflow.workflows.spec` 分發已領取 Issue；`data-model.md` 的 `WorkflowRun.run_id` 此時可用 issue-id。完工後提交並 push
- [X] T056 [US1] 在 `src/coding_workflow/workflows/spec/publish.py` 立刻開或沿用 PR，寫入 `data-model.md` 的 `PullRequest.number`、`PullRequest.issue_id`、`PullRequest.branch`。完工後提交並 push
- [X] T057 [US1] 在 `src/coding_workflow/workflows/spec/publish.py` 於 PR 成功後改掛 `data-model.md` 的 `WorkflowRun.run_id` 為 pr-id，並更新 `WorkflowRun.pr_number` 與 `WorkflowRun.checkpoint=published`。完工後提交並 push
- [X] T058 [US1] 在 `src/coding_workflow/workflows/spec/classify.py` 實作 `data-model.md` 的五級 `InterventionGrade.level` 與對應 `InterventionGrade.label`、`InterventionGrade.reason`。完工後提交並 push
- [X] T059 [US1] 在 `src/coding_workflow/workflows/spec/classify.py` 實作 `data-model.md` 的 `InterventionGrade.open_questions` 與上修規則；寫入 `PullRequest.complexity_label` 並設 `WorkflowRun.checkpoint=classified`。完工後提交並 push
- [X] T060 [US1] 在 `src/coding_workflow/workflows/spec/loop.py` 實作生成前重讀 `data-model.md` 的 `Issue.comments` 與 `PullRequest.comments`。完工後提交並 push
- [X] T061 [US1] 在 `src/coding_workflow/workflows/spec/loop.py` 寫出 `data-model.md` 的 `SpecDocument.path`、`SpecDocument.language`、`SpecDocument.sources`、`SpecDocument.required`。提交到產品倉 PR 分支，並設 `WorkflowRun.checkpoint=generated`。完工後提交並 push
- [X] T062 [P] [US1] 在 `src/coding_workflow/review/comments.py` 實作校驗輪次、子階段、ack、閘門留言格式，對應 `data-model.md` 的 `ReviewRound.comment grammar` 與 `contracts/review-comments.md`。完工後提交並 push
- [X] T063 [US1] 在 `src/coding_workflow/review/loop.py` 實作一輪校驗：填 `data-model.md` 的 `ReviewRound.n`、`ReviewRound.approved`、`ReviewRound.blockers`、`ReviewRound.suggestions`、`ReviewRound.questions`；無 blocker 即通過。完工後提交並 push
- [X] T064 [US1] 在 `src/coding_workflow/workflows/spec/loop.py` 串接校驗：開始前重讀留言；未通過且未滿 3 次則調整後再校驗；通過即停。設 `data-model.md` 的 `WorkflowRun.checkpoint` 為 `reviewed` 或 `fixed`。完工後提交並 push
- [X] T065 [US1] 在 `src/coding_workflow/workflows/spec/loop.py` 於第 3 次仍未通過時結束迴圈，結論為 blocked，不得開第 4 次。`data-model.md` 的 `ReviewRound.n` 上限為 3。完工後提交並 push
- [X] T066 [US1] 在 `src/coding_workflow/slots.py` 與 `src/coding_workflow/workflows/spec/__main__.py` 檢查 `stage_models.spec` 兩側模型不同；相同則拒絕開工並留言。完工後提交並 push
- [X] T067 [US1] 在 `src/coding_workflow/workflows/spec/loop.py` 為 `data-model.md` 的 `SubstageRecord.kind`、`SubstageRecord.commit`、`SubstageRecord.comment`、`SubstageRecord.completed_at` 留下提交與繁中留言；缺一項不得進入下一步。完工後提交並 push
- [X] T068 [US1] 在 `src/coding_workflow/workflows/spec/__main__.py` 接上 publish → classify → generate → review／fix，並輸出閘門結論 `auto_advance` | `wait_human` | `blocked`。完工後提交並 push
- [X] T069 [US1] 跑 `uv run pytest tests/spec tests/review tests/server/test_issue_poll_claim.py -q`，確認 US1 測試通過。完工後提交並 push

**Checkpoint**: US1 可獨立跑完：Ready → ongoing → 立刻 PR → 繁中規格 → 複雜度標籤 → 校驗迴圈結束

---

## Phase 4: User Story 2 - 中斷或重啟後接回進行中的 Spec (Priority: P2)

**Goal**: 恢復時先對 `ongoing` Issue 查 PR，接續檢查點，不重開第二張 PR，不重算已用校驗次數

**Independent Test**: 讓進行中 Issue 分別處於尚無 PR 與已有 PR。模擬中斷後恢復，確認不重複開工，且從已完成檢查點繼續

### Tests for User Story 2

- [X] T070 [P] [US2] 撰寫失敗測試 `tests/server/test_recover_no_pr.py`：`ongoing` 且無 PR 時先補開恰好一張，不重打回 Ready。完工後提交並 push
- [X] T071 [P] [US2] 撰寫失敗測試 `tests/server/test_recover_existing_pr.py`：已有 PR 則沿用，依 `Refs #N` 或 `WorkflowRun.pr_number` 對應，不開第二張。完工後提交並 push
- [X] T072 [P] [US2] 撰寫失敗測試 `tests/server/test_recover_terminal_labels.py`：`Spec_Done`、`Spec_Approved`、`Spec_Blocked`、`Plan_Running`、`Abort` 不得再派 Spec。完工後提交並 push
- [X] T073 [P] [US2] 撰寫失敗測試 `tests/server/test_recover_mismatch.py`：Issue 與 PR 對不上、PR 已關閉、或兩張 PR 都指向同一 Issue 時，標 `Spec_Blocked`。完工後提交並 push
- [X] T074 [P] [US2] 撰寫失敗測試 `tests/server/test_recover_review_budget.py`：已有第 1 次未通過留言時，下一動是第 2 次校驗；無法解析的校驗留言不得把次數當 0。完工後提交並 push
- [X] T075 [P] [US2] 撰寫失敗測試 `tests/server/test_recover_complexity.py`：恢復時沿用既有 `PullRequest.complexity_label`。完工後提交並 push
- [X] T076 [P] [US2] 撰寫失敗測試 `tests/server/test_recover_live_pid.py`：脫離行程仍存活則只 attach，不重派。完工後提交並 push
- [X] T077 [P] [US2] 撰寫失敗測試 `tests/server/test_recover_half_claim.py`：`Ready` 已摘、`ongoing` 未加上的開放 Issue 必須能被找回。完工後提交並 push
- [X] T078 [P] [US2] 撰寫失敗測試 `tests/server/test_recover_before_claim.py`：同一巡檢先恢復 `ongoing`，再領新 `Ready`。完工後提交並 push

### Implementation for User Story 2

- [X] T079 [US2] 在 `src/coding_workflow/server/scheduler.py` 列出 `ongoing` Issue，對上 `data-model.md` 的 `WorkflowRun.issue_id`。完工後提交並 push
- [X] T080 [US2] 在 `src/coding_workflow/server/scheduler.py` 用 `Refs #N` 或已存 `data-model.md` 的 `PullRequest.number` 找 PR，寫回 `WorkflowRun.pr_number`。完工後提交並 push
- [X] T081 [US2] 在 `src/coding_workflow/workflows/spec/publish.py` 讓恢復路徑在無 PR 時只補開一張，並把 `data-model.md` 的 `WorkflowRun.checkpoint` 從 claimed 推到 published。完工後提交並 push
- [X] T082 [US2] 在 `src/coding_workflow/server/scheduler.py` 依 `data-model.md` 的 `WorkflowRun.checkpoint` 與 `PullRequest.workflow_status` 決定接續、等待或受阻；平台標籤優先於本地 checkpoint。完工後提交並 push
- [X] T083 [US2] 在 `src/coding_workflow/review/comments.py` 解析已用 `data-model.md` 的 `ReviewRound.n`；格式不符則回報進度衝突。完工後提交並 push
- [X] T084 [US2] 在 `src/coding_workflow/workflows/spec/loop.py` 恢復時從已用 `data-model.md` `ReviewRound.n` 的下一輪接續，不重跑已通過輪次。完工後提交並 push
- [X] T085 [US2] 在 `src/coding_workflow/server/scheduler.py` 恢復時沿用 `data-model.md` 的 `InterventionGrade.label` 對應的既有複雜度標籤。完工後提交並 push
- [X] T086 [US2] 在 `src/coding_workflow/jobs.py` 與 `src/coding_workflow/server/scheduler.py` 檢查脫離 pid；仍存活則不重派同一 `data-model.md` 的 `WorkflowRun.run_id`。完工後提交並 push
- [X] T087 [US2] 在 `src/coding_workflow/server/scheduler.py` 找回半成功領取的開放 Issue，補上 `ongoing` 或標受阻，不得靜默遺失。完工後提交並 push
- [X] T088 [US2] 在 `src/coding_workflow/server/scheduler.py` 固定巡檢順序：先恢復，再領新 Ready。完工後提交並 push
- [X] T089 [US2] 跑 `uv run pytest tests/server -q`，確認 US2 測試通過。完工後提交並 push

**Checkpoint**: 重啟後不會重開 PR，也不會重跑已結束的 Spec

---

## Phase 5: User Story 3 - 開發人員依介入等級決定是否放行 (Priority: P3)

**Goal**: 對外看得到等級、未決問題、校驗次數與閘門結論。低介入可自動前進；需確認等級停在 `Spec_Done`；失敗與 3 次未通過進入 `Spec_Blocked`。人類放行或中止可推進或停止

**Independent Test**: 各準備一張低介入與一張需人類確認的 Issue，只檢查 Spec 完成後的標籤、複雜度、未決問題與是否等待放行

### Tests for User Story 3

- [X] T090 [P] [US3] 撰寫失敗測試 `tests/spec/test_gate_table.py`：`InterventionGrade.auto_advance` 只在低介入、無未決問題、校驗通過時為真。完工後提交並 push
- [X] T091 [P] [US3] 撰寫失敗測試 `tests/server/test_gate_plan_running.py`：自動前進時控制面把 `PullRequest.workflow_status` 從 `Spec_Running` 改成 `Plan_Running`，保留 `Complexity_*`。完工後提交並 push
- [X] T092 [P] [US3] 撰寫失敗測試 `tests/server/test_gate_spec_done.py`：New Feature 以上或仍有 `InterventionGrade.open_questions` 時停在 `Spec_Done`，未 `Spec_Approved` 不得開始下一階段。完工後提交並 push
- [X] T093 [P] [US3] 撰寫失敗測試 `tests/server/test_gate_security.py`：Security 等級同樣只靠 `Spec_Approved` 放行。完工後提交並 push
- [X] T094 [P] [US3] 撰寫失敗測試 `tests/spec/test_gate_upgrade_blocks_auto.py`：閘門前若已上修，`InterventionGrade.auto_advance` 為假。完工後提交並 push
- [X] T095 [P] [US3] 撰寫失敗測試 `tests/server/test_blocked_and_reason.py`：失敗或 3 次未通過進入 `Spec_Blocked`，並留下原因與下一步。完工後提交並 push
- [X] T096 [P] [US3] 撰寫失敗測試 `tests/server/test_done_comment_ack.py`：`Spec_Done` 期間修改意見只寫 ack，不改規格，不改回 `Spec_Running`。完工後提交並 push
- [X] T097 [P] [US3] 撰寫失敗測試 `tests/server/test_blocked_comment_ack.py`：`Spec_Blocked` 期間只留言則維持受阻。完工後提交並 push
- [X] T098 [P] [US3] 撰寫失敗測試 `tests/server/test_approved_advances.py`：`Spec_Done` 或 `Spec_Blocked` 改成 `Spec_Approved` 後接受當前 Spec、不重跑，並寫 `PullRequest.spec_gate_record=human_override`。完工後提交並 push
- [X] T099 [P] [US3] 撰寫失敗測試 `tests/server/test_abort_stops.py`：`Spec_Running`、`Spec_Done`、`Spec_Blocked` 改成 `Abort` 後停止。完工後提交並 push
- [X] T100 [P] [US3] 撰寫失敗測試 `tests/server/test_gate_reread_abort.py`：寫閘門前若已是 `Abort`，不得再寫 `Plan_Running`。完工後提交並 push
- [X] T101 [P] [US3] 撰寫失敗測試 `tests/server/test_plan_not_migrated.py`：`plan` 未遷入時，閘門打開後 fail-closed，PR 停在 `Plan_Running` 或 `Spec_Approved`，不呼叫舊 Plan 入口。完工後提交並 push
- [X] T102 [P] [US3] 撰寫失敗測試 `tests/server/test_observable_gate.py`：協作面看得到規格位置、`InterventionGrade.level`、`PullRequest.complexity_label`、`InterventionGrade.open_questions`、已用 `ReviewRound.n`、等待或自動前進。完工後提交並 push

### Implementation for User Story 3

- [X] T103 [US3] 在 `src/coding_workflow/workflows/spec/gate.py` 實作純函式閘門表，計算 `data-model.md` 的 `InterventionGrade.auto_advance` 與結論 `auto_advance` | `wait_human` | `blocked`。完工後提交並 push
- [X] T104 [US3] 在 `src/coding_workflow/workflows/spec/loop.py` 於閘門前重讀 `data-model.md` 的 `PullRequest.complexity_label`、`InterventionGrade.open_questions`、`PullRequest.workflow_status`。完工後提交並 push
- [X] T105 [US3] 在 `src/coding_workflow/workflows/spec/loop.py` 寫入 `Spec_Done` 或 `Spec_Blocked`，並設 `data-model.md` 的 `WorkflowRun.checkpoint` 為 `waiting_human` 或 `blocked`。`spec` 不得寫 `Plan_*`。完工後提交並 push
- [X] T106 [US3] 在 `src/coding_workflow/server/scheduler.py` 於 `auto_advance` 時寫 `Plan_Running`，保留 `data-model.md` 的 `PullRequest.complexity_label`，設 `WorkflowRun.checkpoint=advanced`。完工後提交並 push
- [X] T107 [US3] 在 `src/coding_workflow/review/comments.py` 寫入閘門紀錄：`review_passed` | `human_override` | `blocked`，對應 `data-model.md` 的 `PullRequest.spec_gate_record`。完工後提交並 push
- [X] T108 [US3] 在 `src/coding_workflow/server/scheduler.py` 讀取人類 `Spec_Approved`：不重跑 Spec，寫 `data-model.md` 的 `PullRequest.spec_gate_record=human_override` 或沿用通過紀錄，再嘗試分發下一階段。完工後提交並 push
- [X] T109 [US3] 在 `src/coding_workflow/server/scheduler.py` 讀取 `Abort`：設 `data-model.md` 的 `WorkflowRun.checkpoint=aborted`，不進入下一階段。完工後提交並 push
- [X] T110 [US3] 在 `src/coding_workflow/server/scheduler.py` 處理 `Spec_Done`／`Spec_Blocked` 期間人類留言：寫 ack，不改 `data-model.md` 的 `SpecDocument.path` 內容，不改回 `Spec_Running`。完工後提交並 push
- [X] T111 [US3] 在 `src/coding_workflow/server/dispatcher.py` 於 `plan` 未遷移時 fail-closed，並留下可觀察說明。完工後提交並 push
- [X] T112 [US3] 在 `src/coding_workflow/github/pulls.py` 於失敗、衝突、無法判斷下一步時寫 `data-model.md` 的 `PullRequest.workflow_status=Spec_Blocked` 與下一步說明。完工後提交並 push
- [X] T113 [US3] 跑 `uv run pytest tests/spec/test_gate_table.py tests/server -q`，確認 US3 測試通過。完工後提交並 push

**Checkpoint**: 低介入自動前進到 `Plan_Running`；需確認項停在 `Spec_Done`；放行與中止只由新控制面讀取

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 跨故事文件、全量測試與 quickstart 自動場景

- [X] T114 [P] 更新 `docs/github-collab.md`，寫明新版本 Spec 標籤變化、`ongoing`、`Complexity_*`，以及舊 server 不再是執行路徑。完工後提交並 push
- [X] T115 [P] 更新 `README.md` 的控制面啟動說明，改為 `uv run python -m coding_workflow.server` 與健康埠 `8766`。完工後提交並 push
- [X] T116 在 `tests/spec/test_new_runtime_only.py` 證明新控制面不呼叫舊 `scripts/workflow_server.py` 或舊 Spec 入口。完工後提交並 push
- [X] T117 跑 `uv run pytest tests -q`，確認全量測試通過。完工後提交並 push
- [ ] T118 依 `specs/001-spec-stage-triage/quickstart.md` 跑場景 1 到 6 的自動驗證，並把結果記在 `specs/001-spec-stage-triage/quickstart.md` 對應段落。完工後提交並 push
- [ ] T119 確認 `src/coding_workflow/` 新路徑會開產品倉 PR，且忽略舊設定 `github.open_pr: false` 作為 Spec 入口開關。測試放在 `tests/spec/test_open_pr_required.py`。完工後提交並 push
- [ ] T120 確認 `github.max_jobs` 仍為同時 Spec 上限，測試放在 `tests/server/test_max_jobs.py`。完工後提交並 push

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 無依賴。T001 必須先完成，否則後續實作違反憲法第 6 條
- **Foundational (Phase 2)**: 依賴 Setup。擋住所有使用者故事
- **User Stories (Phase 3+)**: 都依賴 Foundational
  - US1 是 MVP
  - US2 依賴 US1 的領取、開 PR、校驗留言
  - US3 依賴 US1 的閘門結論與標籤寫入
- **Polish (Phase 6)**: 依賴已完成的使用者故事

### User Story Dependencies

- **User Story 1 (P1)**: Foundational 完成後可開始
- **User Story 2 (P2)**: 依賴 US1 的 PR、`run_id`、校驗留言格式
- **User Story 3 (P3)**: 依賴 US1 的校驗結果與複雜度標籤；不依賴 US2 才能測閘門表，但整合測試應在 US1 之後

### Within Each User Story

- 測試必須先寫且先失敗
- 適配器與狀態先於工作流
- 工作流先於控制面分發
- 故事完成後再做下一優先級

### Parallel Opportunities

- T002、T003、T004、T005 可平行
- T010 到 T021 的失敗測試可平行
- US1 的 T042 到 T052 可平行
- US2 的 T070 到 T078 可平行
- US3 的 T090 到 T102 可平行
- T114、T115 可平行
- 同一檔案上的實作任務不可平行

---

## Parallel Example: User Story 1

```bash
# 先平行寫失敗測試
Task: "T042 tests/server/test_issue_poll_claim.py"
Task: "T043 tests/spec/test_publish_before_spec.py"
Task: "T044 tests/spec/test_classify.py"
Task: "T048 tests/review/test_review_round.py"

# 再依序實作
Task: "T053 scheduler 巡檢"
Task: "T056 publish 立刻開 PR"
Task: "T058 classify"
Task: "T061 generate spec"
```

---

## Parallel Example: User Story 2

```bash
Task: "T070 tests/server/test_recover_no_pr.py"
Task: "T071 tests/server/test_recover_existing_pr.py"
Task: "T074 tests/server/test_recover_review_budget.py"
Task: "T076 tests/server/test_recover_live_pid.py"
```

---

## Parallel Example: User Story 3

```bash
Task: "T090 tests/spec/test_gate_table.py"
Task: "T091 tests/server/test_gate_plan_running.py"
Task: "T096 tests/server/test_done_comment_ack.py"
Task: "T099 tests/server/test_abort_stops.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. 完成 Phase 1，含憲法修訂與 push
2. 完成 Phase 2 基礎適配器
3. 完成 Phase 3 US1
4. **停下驗證**：Ready Issue 能產出規格、等級與 PR 標籤
5. 每一項任務結束都先 commit 再 push

### Incremental Delivery

1. Setup + Foundational → 適配器可測
2. US1 → 獨立驗證 → push（MVP）
3. US2 → 獨立驗證恢復 → push
4. US3 → 獨立驗證閘門 → push
5. Polish → 全量測試與 quickstart

### Per-task completion rule

對每一個 `Txxx`：

1. 只改該任務列出的檔案與必要測試
2. 跑該任務相關測試
3. `git add` 該任務檔案
4. `git commit`，訊息說明為何做這項
5. `git push`
6. 確認遠端已有該提交後，才把任務勾成完成

未 push 的任務視為未完成。

---

## Notes

- `[P]` = 不同檔、無未完成依賴
- `[USn]` 對應 `spec.md` 使用者故事
- 舊 `scripts/` 不刪、不接回新控制面
- `data-model.md` 的受限欄位已在對應實作任務引用
- 所有任務都要求完工後提交並 push
