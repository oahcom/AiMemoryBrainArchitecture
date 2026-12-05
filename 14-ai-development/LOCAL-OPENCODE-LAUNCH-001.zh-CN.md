# 本地 OpenCode / Agent 启动与上车指南（每日 22:00 CST 发布列车）

- 指南编号：AI-PROMPT-LOCAL-LAUNCH-001
- 版本：1.1
- 状态：ACTIVE

**English counterpart / 英文对应文档：** [LOCAL-OPENCODE-LAUNCH-001.en.md](LOCAL-OPENCODE-LAUNCH-001.en.md)
**OpenCode 自动加载指令：** [根目录 opencode.json](../opencode.json)、[英文护栏](OPENCODE-AGENT-GUARDRAILS-001.en.md)及[中文护栏](OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md)

## 1. 入口认领与基线同步（Fail-Open）
本地 OpenCode / Codex / Claude Code 会话开始任务前：

1. 原子认领目标 GitHub Issue（并以 Fail-Open 方式同步 `baseline-digest:baseline-digest.md` 至 `.aimba/baseline_digest.md`）：
   ```bash
   python3 scripts/ci/claim_issue.py --issue <ISSUE_NUMBER> --session <UNIQUE_SESSION_ID>
   ```
2. 读取 `.aimba/baseline_digest.md`（若存在），确认最新 `main` SHA、必选检查及治理基线。
3. 从 `origin/main` 创建干净分支：`git checkout -b feat/issue-<N>-<slug> origin/main`。

## 2. PR 与机器可校验审查门禁
1. 创建目标为 `main` 的 PR（禁止直接向 `release/*` 提交）。
2. 以下六个准入阻断必选上下文必须在精确最新 HEAD SHA 上通过：
   - `rust-workspace-test`
   - `BMCP conformance suite (hard gate)`
   - `GOV-DOC-001 structural checks`
   - `rt-gates`
   - `crate-layering`
   - `Test reachability`
   仅这六个必选上下文阻断准入；提示性或无关检查不能替代它们。
3. 完成连续 2 次独立冷启动六维度 `APPROVE`，且 `worker_session`、`reviewer_1`、`reviewer_2` 必须是三个互不相同的会话。完整证据对象**只能作为 PR 评论**（`pr.comments`）发布，绝不能放入 PR 正文；其中 `head_sha` 必须等于当前 PR HEAD 的完整 40 位 SHA。
4. 仅在适用准入门禁通过后，才添加 `ready-for-release` 标签。

## 3. 每日 22:00 CST 发布列车
- 严禁直接合并到 `main`；`main` 必须启用 `lock_branch: true`。唯一获准集成路径是每日 22:00 CST 的 `aimba-release-train`。
- 发布列车负责执行受治理的晋级并刷新基线摘要。不得手动解锁、推送或合并 `main`。

## 4. 规范证据 Schema
`<!-- AIMBA_REVIEW_EVIDENCE: {...} -->` 标记必须发布在 PR **评论**（`pr.comments`）中，而非 PR 正文。必须包含生产环境的全部 11 个字段：
```json
{
  "head_sha": "<当前 PR HEAD 的完整 40 位 SHA>",
  "worker_session": "<worker 会话 UUID>",
  "reviewer_1": "<审查者 1 会话 UUID>",
  "reviewer_2": "<审查者 2 会话 UUID>",
  "verdict": "APPROVE_2X",
  "reviewer_1_prompt_sha256": "<审查者 1 精确提示词的已验证 SHA-256>",
  "reviewer_2_prompt_sha256": "<审查者 2 精确提示词的已验证 SHA-256>",
  "reviewer_1_reply_sha256": "<审查者 1 原始回复的已验证 SHA-256>",
  "reviewer_2_reply_sha256": "<审查者 2 原始回复的已验证 SHA-256>",
  "reviewer_1_reply": "<审查者 1 完整原始回复>",
  "reviewer_2_reply": "<审查者 2 完整原始回复>"
}
```
三个会话 ID 必须互不相同。哈希必须针对精确提示词/回复字节计算并独立核验；禁止编造、规范化或伪造证据。

## 5. 规范参考
- [OpenCode Agent 护栏 001（英文）](OPENCODE-AGENT-GUARDRAILS-001.en.md)
- [OpenCode Agent 护栏 001（中文）](OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md)

- [PR-GOVERNANCE-001.md](PR-GOVERNANCE-001.md)
- [全局 ChatGPT 会话契约 v2（英文）](prompts/global/chatgpt-session-contract-v2.en.md)
- [全局 ChatGPT 会话契约 v2（中文）](prompts/global/chatgpt-session-contract-v2.zh-CN.md)
- [Gemini L0 编排器契约 v1（英文）](prompts/global/gemini-l0-orchestrator-contract-v1.en.md)
- [Gemini L0 编排器契约 v1（中文）](prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md)
