# Quickstart: Spec 階段分流與恢復

## 前置

- 產品倉由 `config/workflow.yaml` 的 `github.repo` 決定
- 自動驗證使用假 GitHub 與固定 classify／review fixture；不要把活模型當 CI 門
- 新控制面：`uv run python -m coding_workflow.server`，健康檢查預設 `http://127.0.0.1:8766/health`
- 驗收只跑新控制面；不要啟動舊 `scripts/workflow_server.py` 來接手 Spec 或 Plan
- 標籤契約見 [contracts/github-labels.md](./contracts/github-labels.md)
- 工作流契約見 [contracts/spec-workflow.md](./contracts/spec-workflow.md)
- 留言契約見 [contracts/review-comments.md](./contracts/review-comments.md)
- 本地單元驗證：`uv run pytest tests -q`

## 1. 啟動補齊標籤

1. 假產品倉缺少 `ongoing` 或 `Complexity_BugFix`。
2. 啟動控制面或跑 ensure。
3. 預期：契約標籤被補齊，健康檢查 `ensure_ok=true`。
4. 讓建立失敗。預期：不領取新的 Ready Issue，並露出失敗名稱。
5. 互斥替換 `Spec_Running` → `Spec_Done` 後，`Complexity_*` 仍在。

**自動驗證（2026-12-07）**：`tests/spec/test_quickstart_scenes.py::test_scene_1_ensure_labels_and_exclusive_replace` 通過。ensure 補齊 `ongoing` 與 `Complexity_BugFix`；`fail_ensure=ongoing` 時 `ensure_ok=false` 且不領 Ready；互斥替換後複雜度標籤仍在。

## 2. 領取後立刻開 PR

1. 假 Issue 正文很短，留言裡寫了目標效果，並帶 `Ready` 與 `bug`。
2. 跑一次領取。
3. 預期：先有 `ongoing`，再沒有 `Ready`；PR 開出後 Issue 只留 `ongoing`。
4. 預期：規格尚未寫完前已有草稿 PR，正文含 `Refs #<issue>`，分支為 `fix/<slug>`。
5. 固定 fixture 產出的 `spec.md` 必須用到該則留言，且為繁體中文。

**自動驗證（2026-12-07）**：`test_scene_2_claim_opens_pr_before_spec` 通過。領取後 Issue 只留 `ongoing`，草稿 PR 含 `Refs #4` 且分支為 `fix/`，規格寫出前沒有 `spec.md`。`skip_agents` 產出的規格含「必須含 CSV」與中文。

## 3. 閘門標籤

用純函式閘門表，不跑活模型：

- 低介入、校驗通過、無未決問題 → 控制面寫 `Plan_Running`，`Complexity_*` 保留
- New Feature 以上，或仍有未決問題 → `Spec_Done`
- Security 放行只靠 `Spec_Approved`
- 閘門前若等級已上修，不得自動前進

**自動驗證（2026-12-07）**：`test_scene_3_gate_table` 通過。BugFix 無未決問題為 `auto_advance`，控制面 `pr_tick` 寫 `Plan_Running` 並保留 `Complexity_BugFix`。NewFeature／Architecture／Security 為 `wait_human`。等級上修後不得自動前進。

## 4. 一輪結束後不重跑

1. PR 停在 `Spec_Done`，再留一則修改意見。
2. 預期：狀態仍是 `Spec_Done`，出現 `Spec 回饋已記錄` ack，規格不被改寫。
3. PR 因 3 次校驗未通過變成 `Spec_Blocked`，再只留言不改標籤。
4. 預期：維持 `Spec_Blocked`，不回到 `Spec_Running`。
5. 把該 PR 改成 `Spec_Approved`。
6. 預期：不重跑 Spec，並留下 `human_override` 閘門紀錄。即使規格不完整也一樣。

**自動驗證（2026-12-07）**：`test_scene_4_done_and_blocked_do_not_rerun` 通過。`Spec_Done`／`Spec_Blocked` 只寫 ack，不改回 `Spec_Running`；改成 `Spec_Approved` 後不重跑 Spec，並留下 `human_override`。

## 5. 重啟恢復

1. 恢復掃描先於新的 Ready 領取。
2. 無 PR 的 `ongoing` Issue：先補開恰好一張，正文含 `Refs #N`。
3. 已有 PR：沿用，不開第二張；`run_id` 以 pr-run_id 為準。
4. 已有第 1 次校驗未通過留言時，下一動是調整後的第 2 次校驗。
5. 脫離行程仍存活時，不重派。
6. 已是 `Spec_Done`、`Spec_Blocked`、`Spec_Approved` 或 `Plan_Running` 時，不得再派 Spec。

**自動驗證（2026-12-07）**：`test_scene_5_recover_ongoing_before_ready` 通過。先恢復無 PR 的 `ongoing` 並補開恰好一張；已有 PR 沿用；第 1 次校驗未通過後下一動是第 2 次；存活行程 attach 不重派；終態標籤不重派 Spec。

## 6. 衝突、半成功與中止

1. PR 上兩個 `Complexity_*`，或 Issue 在 PR 開出後又出現 `Spec_Running`：標 `Spec_Blocked`。
2. `Ready` 已摘、`ongoing` 未加上：恢復能找回該 Issue，不得靜默遺失。
3. 留言或互斥打標重試後仍失敗：該子階段不算完成，並進入受阻。
4. 分別在 `Spec_Running`、`Spec_Done`、`Spec_Blocked` 改成 `Abort`：停止，不進入下一階段。
5. 閘門寫入前若已是 `Abort`，不得再寫 `Plan_Running`。

**自動驗證（2026-12-07）**：`test_scene_6_conflict_half_claim_and_abort` 通過。半成功領取可找回 `ongoing`；兩個 `Complexity_*` 標 `Spec_Blocked`；留言寫入失敗視為未完成；`Spec_Running`／`Spec_Done`／`Spec_Blocked` 改 `Abort` 後停止；閘門前已是 `Abort` 不寫 `Plan_Running`。

## 7. 手動 dogfood（非 CI 門）

只啟動新控制面，用真實 Issue 重跑場景 2 到 4。只確認協作面看得到標籤、繁中留言與草稿 PR。活模型分類結果不作為自動通過條件。閘門打開後若 `plan` 尚未遷入，PR 應停在 `Plan_Running` 或 `Spec_Approved`，不得改去呼叫舊 Plan 入口。

## 8. 子階段證據

每一次生成、校驗、調整結束後，應同時看到產品倉 PR 分支上的新提交與 PR 上的繁體中文留言。缺一項則該子階段不算完成。校驗若只有建議項、沒有必須修正的問題，該次校驗算通過。若把生成與校驗配成同一模型，Spec 不得開始，並留下可觀察說明。
