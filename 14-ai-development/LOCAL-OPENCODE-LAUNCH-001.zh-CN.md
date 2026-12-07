---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: guide
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
---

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
2. 获取并确认最新活跃的 `origin/release/YYYY-MM-DD` 集成分支；读取 `.aimba/baseline_digest.md`（若存在）以获取治理/检查信息，但只要发布分支活跃，就不得将其中的 `main` SHA 作为常规开发基线。
3. 只要存在活跃发布分支，就必须从该最新分支创建干净工作分支，例如：`git checkout -b feat/issue-<N>-<slug> origin/release/YYYY-MM-DD`。仅在符合 `PR-GOVERNANCE-001` §11 例外（不存在活跃发布分支、发布列车基础设施修复或事先明确批准的紧急例外）时才可使用 `origin/main`。

## 2. PR 与机器可校验审查门禁

1. 常规 PR 必须以最新活跃的 `release/YYYY-MM-DD` 分支为目标（不得以 `main` 为目标）。创建/更新 PR 前必须刷新并核实最新活跃发布分支。只有实际合入该分支后，变更才算登上发布列车。
2. 确保以下 6 项必选检查在最新 PR HEAD SHA 上全部通过：
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `Test reachability`
   - `rust-workspace-test`
   - `rt-gates`
   - `crate-layering`
3. 完成连续 2 次独立冷启动 6 维度审查。`worker_session`、`reviewer_1`、`reviewer_2` 必须是 `so-mcp` SQLite 中真实存在的、互不相同的 UUID；两名审查员必须分别通过冷启动 `session.create` 新建会话。
4. 发给每名审查员的 prompt 必须同时包含 `oahcom/AiMemoryBrainArchitecture`、`PR #<N>`、精确 40 位 `head_sha` 和审查意图词（例如 `review`）。审查员必须审查该精确 HEAD。
5. 每名审查员必须在普通正文末尾单独输出一行 `Final Verdict: APPROVE` 或 `Final Verdict: REJECT`；该行不得位于代码块或引用块中。仅当连续两名独立审查员均给出 `Final Verdict: APPROVE` 时，PR 才具备上车资格。给出 `APPROVE` 时，不得写非 `APPROVE` 的 `Status:`、`Conclusion:`、`Decision:` 或 `结论:` 键值行，也不得出现 `cannot approve`、`不予批准` 等禁用否定短语。协调方汇总三个 UUID 后，仅可在 PR 评论（`pr.comments`）写入以下证据，不得写入 PR 正文：
   `<!-- AIMBA_REVIEW_EVIDENCE: {"head_sha":"<40-char-sha>","worker_session":"<uuid>","reviewer_1":"<uuid>","reviewer_2":"<uuid>","verdict":"APPROVE_2X"} -->`
6. 规范性文档必须提供语义一致的中英双语配对文件；PR 正文必须包含 `BILINGUAL-MANIFEST: COMPLETE`。
7. 满足以上条件后方可添加 `ready-for-release`。添加该标签后立即冻结分支，严禁再次 push。

### `release-ejected` 后重新上车

被 `release-ejected` 弹出后，必须依次完成：
1. 基于最新活跃的 `origin/release/YYYY-MM-DD` 变基，并解决冲突、修复由冲突引入的问题。仅在符合 §11 明确例外时才可基于 `origin/main`。
2. 将修复后的新提交推送到 PR 分支，产生新的精确 `head_sha`。
3. 针对新 HEAD 重新运行全部 6 项必选 CI 检查，确认全部通过。
4. 针对新的精确 `head_sha` 重新执行 2/2 独立冷启动审查；审查 prompt 必须包含仓库、PR 编号、新 SHA 和 `review` 意图词。
5. 协调方将匹配新 `head_sha`、三个真实且互异 UUID 的证据评论写入 `pr.comments`。
6. 移除 `release-ejected`，重新添加 `ready-for-release`；此后再次冻结分支，严禁 push。

## 3. 每日 22:00 CST 发布列车发车
- 禁止直接合并入 `main`（`main` 在发车窗口外保持锁定）。
- 每日 22:00 CST，`vm-43-ubuntu` 发布列车将所有校验通过的 `ready-for-release` PR 批量合入当日 `release/YYYY-MM-DD`（失败自动二分并弹出打 `release-ejected`），全绿后严格 Fast-Forward 合入 `main`，自动创建 `vYYYY.MM.DD` Tag 与 GitHub Release，并触发 `baseline-digest.yml` 刷新全部 Agent 基线。
