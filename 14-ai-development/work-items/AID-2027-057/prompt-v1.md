P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

请先检查你的工具注册表（ALL_TOOLS），并直接调用已挂载的 GitHub MCP、远程 VM/Node 执行 MCP（RMC）与会话编排 MCP（so-mcp）完成登记与验证；禁止假设自己无工具。

# Owner 正式澄清与授权：使用 `AID-2027-057`，执行 `claim_work_item.py` 与 `--repair-projection`

## 1. Owner 原文要点（视为授权，不再是越界）
1. `scripts/ci/claim_work_item.py` 只写远端独立分支引用 `refs/heads/aid-claims/AID-<id>` 与 `refs/heads/work-item-claims`（权威 ledger），不会修改本 PR 分支下的任何 `scripts/**` 文件。因此之前报告的 `EXTRA_SCOPE_REQUIRED: refs/heads/work-item-claims:registry/work-item-claims.yaml` 已获正式授权。
2. 本 PR diff 允许新增：`14-ai-development/work-items/AID-2027-057/{manifest.yaml,prompt-v1.md,session-evidence.md}` 与 `INDEX.md` 一行（均在 Session Evidence 特例路径内）。
3. 官方分配全局唯一编号 `AID-2027-057`（放弃 `AID-2027-048`；不要删除已建的 048 残留，若会造成冲突请说明）。若已持有无冲突自有 AID，可直接 `--repair-projection`。
4. GitHub REST 额度于 `17:56:38 (+08:00)` 重置后立即执行 `claim_work_item.py` 与 `--repair-projection`；等待期间不许 IDLE，状态查询一律用 GraphQL（`gh api graphql` 或 GitHub MCP GraphQL 能力）。

## 2. 必须完成的动作
1. 在 `vm-43-ubuntu` 的仓库工作树上，基于 PR #2848 当前分支 HEAD 继续：
   - 新建 `14-ai-development/work-items/AID-2027-057/`：`manifest.yaml`（`tracking_issue: 1871`、`session_evidence` 含 `session_evidence_ref`、`issue_refs`、`executed_prompt_snapshot_file` 等，以验证器真实报错为准逐项补齐）、`prompt-v1.md`（本轮真实提示词快照，含 P0 工具提醒原文与本任务）、`session-evidence.md`（必须含 `conversation:6b150e60-0700-83e8-8f95-9b71abed31f8` 等验证器要求的行）。
   - `INDEX.md` 增加一行登记 `AID-2027-057`。
2. 运行 `python3 scripts/ci/claim_work_item.py`（使用 `AID-2027-057` 绑定 PR #2848）与 `--repair-projection`，直到 claim ref 与 `refs/heads/work-item-claims` ledger 投影一致、不再报 `WORK_ITEM_PROJECTION_INCOMPLETE` / `CLAIM_INVALID`。
3. 推送 PR 分支（追加 commit，不 force push），让 `Session Evidence` 在最新 HEAD 上真正通过。
4. 若仍有范围或验证阻塞，必须如实报告，不得伪造 claim、session 或 CI 终态。

## 3. 交付回复
- `HEAD: <PR #2848 新40位 sha>`
- `AID: AID-2027-057`
- `AID_FILES: <每行一个>`
- `CLAIM_REF: <ref sha>`
- `LEDGER: <refs/heads/work-item-claims @ sha，是否 repair 后一致>`
- `SESSION_EVIDENCE: <run/job id 与终态>`
- `CHECKS: bilingual=<exit> line_endings=<exit> diff_check=<exit>`
- `BODY_PATCH: <PR 正文 traceability 区块最终文本，UTF-8 无 BOM 纯文本>`
- `SIXQ: 1)..6)`
- 若仍阻塞：`BLOCKED: <原文>`
