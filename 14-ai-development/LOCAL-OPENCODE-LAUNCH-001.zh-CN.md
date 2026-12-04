# 本地 OpenCode / Agent 启动与上车指南（每日 22:00 CST 发布列车）

- 指南编号：AI-PROMPT-LOCAL-LAUNCH-001
- 版本：1.0
- 状态：ACTIVE

**English counterpart / 英文对应文档：** [LOCAL-OPENCODE-LAUNCH-001.en.md](LOCAL-OPENCODE-LAUNCH-001.en.md)

## 1. 入口认领与基线同步（Fail-Open）
在本地 OpenCode / Codex / Claude Code 会话开始开发前：

1. 使用原子认领脚本认领目标 GitHub Issue（同时以 Fail-Open 方式同步 `baseline-digest:baseline-digest.md` 至 `.aimba/baseline_digest.md`）：
   ```bash
   python3 scripts/ci/claim_issue.py \
     --issue <ISSUE_NUMBER> \
     --session <UNIQUE_SESSION_ID>
   ```
2. 读取 `.aimba/baseline_digest.md`（若存在）以获取最新 `main` 基线、必选检查项与当前治理状态。
3. 从 `origin/main` 拉取干净特性分支：`git checkout -b feat/issue-<N>-<slug> origin/main`。

## 2. PR 与机器可校验审查门禁
1. 向 `main` 提交 PR（禁止直接向 `release/*` 提交）。
2. 确保最新 HEAD SHA 上 6 项必选检查全绿：
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `Test reachability`
   - `rust-workspace-test`
   - `rt-gates`
   - `crate-layering`
3. 完成 **连续 2 次独立冷启动 6 维度 `APPROVE` 审查**（`worker_session`、`reviewer_1_session`、`reviewer_2_session` 必须为 3 个互不相同的非空会话 ID），并在 PR 正文或评论中记录匹配当前 HEAD SHA 的 `AIMBA_REVIEW_EVIDENCE` 区块。
4. 为 PR 打上 `ready-for-release` 标签。

## 3. 每日 22:00 CST 发布列车发车
- 禁止直接合并入 `main`（`main` 在发车窗口外保持锁定）。
- 每日 22:00 CST，`vm-43-ubuntu` 发布列车将所有校验通过的 `ready-for-release` PR 批量合入当日 `release/YYYY-MM-DD`（失败自动二分并弹出打 `release-ejected`），全绿后严格 Fast-Forward 合入 `main`，自动创建 `vYYYY.MM.DD` Tag 与 GitHub Release，并触发 `baseline-digest.yml` 刷新全部 Agent 基线。
