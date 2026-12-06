请先检查你的工具注册表（ALL_TOOLS），并直接调用已挂载的 GitHub MCP、远程 VM/Node 执行 MCP（RMC）与会话编排 MCP（so-mcp）完成本轮登记与验证；禁止假设自己无工具，禁止借用他人 AID 或伪造证据。

# 授权：为 PR #2848 登记专属 AID-2027-048（已完成的最小范围授权）

## 1. 本轮明确授权的写入范围
- `14-ai-development/work-items/AID-2027-048/**`（新建）：manifest、prompt snapshot、session evidence 等验证器要求的文件。
- claim 分支 `refs/heads/aid-claims/AID-2027-048`（新建）：**仅**新增 `scripts/ci/aid-claims/records/AID-2027-048.yaml`，用于把该 AID 绑定到 PR #2848。该记录只存在于 claim 分支，不进入 PR #2848 的 diff。
- PR #2848 的分支 `docs/arch-07-agent-convergence-1871`：仅追加 `14-ai-development/work-items/AID-2027-048/**` 与既有三份规范文档的修复（`8f9a2efb6` 已推）。
- 禁止：修改任何既有 AID（尤其 `AID-2026-823`、`AID-2026-1013`、`AID-2027-047`）、修改 `scripts/**` 下除上述单一 claim 记录之外的任何文件、修改 `.github/**`、`00-governance/**`、`13-engineering-decisions/**`、`approvals/**`、任何 Rust 代码；禁止 force push；禁止删除既有分支或记录。

## 2. 必须完成的目标
1. 新建 `14-ai-development/work-items/AID-2027-048/`，按验证器真实报错逐项补齐（`tracking_issue: 1871`、`session_evidence` 条目含 `session_evidence_ref`、`issue_refs`、`executed_prompt_snapshot_file` 等，以 `Session Evidence` 与 manifest 校验实际报错为准，不许猜）。
2. 证据文件内必须包含本会话标识行 `conversation:6b150e60-0700-83e8-8f95-9b71abed31f8`，并被 `manifest.yaml` 的 `session_evidence` 引用。
3. 新建 claim ref `refs/heads/aid-claims/AID-2027-048`，其中只放 `scripts/ci/aid-claims/records/AID-2027-048.yaml`，把该 AID 绑定到 PR #2848；内容按既有 claim 记录的真实 schema 填写（以仓库既有记录为模板，不得自创字段）。
4. 让 `Session Evidence` 在 PR #2848 最新 HEAD 上真正通过；不许用 `NONE`、不许复用他人 AID、不许把不相干 session 塞进旧证据。
5. 若登记过程中发现必须超出上述最小范围（例如 claim 记录必须落在 `main` 而非 claim 分支，或需要额外文件），**先停手**，只用一行 `EXTRA_SCOPE_REQUIRED: <文件路径> — <原因>` 报告，不要擅自扩大。

## 3. 交付回复（只给这些字段）
- `HEAD: <PR #2848 新40位 sha；若 PR 分支无新提交写 UNCHANGED>`
- `AID_FILES: <每行一个>`
- `CLAIM_REF: <refs/heads/aid-claims/AID-2027-048 @ sha>`
- `SESSION_EVIDENCE: <run/job id 与终态>`
- `CHECKS: bilingual=<exit> line_endings=<exit> diff_check=<exit>`
- `BODY_PATCH: <PR 正文 traceability 区块最终文本，UTF-8 纯文本>`
- `SIXQ: 1)..6)`
- 若被阻塞：`BLOCKED: <原因原文>` 或 `EXTRA_SCOPE_REQUIRED: ...`
