---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-544/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Transcribed task book plus the re-dispatch supplement; the platform prompt transmission was not exported, so provenance is not independently verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-544"
      - "PR_BOUND"
      - "issue association"
      - "branch negation"
      - "schema v2 compatibility"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 任务 C：PR binding 补强（Issue 关联 + 分支否定校验）

## 环境
- Windows PowerShell，**禁止 WSL**（不得 wsl / wsl.exe / 裸 bash）。
- 仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`，**自建独立 worktree**。
- REST 配额常年 403：优先 GraphQL；claim/PR 创建这类写操作做完就停。
- **不要用 `python -c "..."` 跑带引号的代码**，写成 `.py` 文件再运行；落盘用 python `open(...,encoding="utf-8")`。

## 背景（已裁定）
- `#1844` 已合入 main，是 claim→PR 绑定的 canonical 机制：append-only `PR_BOUND` 事件，绑定 claim ref object SHA，恰好一个有效事件才授权，多个匹配视为 ambiguous 不授权。
- 裁定明确：**先合 #1844，再独立补强**，不把补强塞进 #1844。
- 要补的两项（第五/六轮裁决）：
  1. **Issue 关联**：binding 必须记录 `issue_number`，且 writer 必须验证**目标 PR 与该 Issue 存在真实关联**。只记录一个 Issue 编号不算验证。
  2. **分支一致性否定校验**：PR head branch 与 claim 的 `source_branch` 不一致 → 拒绝绑定；**相等也不能单独构成授权**。
- 另需正反测试，至少覆盖："同分支 + 错误 Issue"、"正确 Issue + 错误分支"、"Issue 未关联该 PR"。

## 关键设计约束（必须先想清楚再动手）
`PR_BOUND` 事件已经存在于 main 上（至少 AID-2026-465 有一条）。如果把 `issue_number` 直接变成**无条件必填**，可能让既有事件失效，把已经授权的绑定打回未授权。

所以：
- 先盘点 main 上**现存**的 `PR_BOUND` 事件有多少条、它们的 claim 是否带 `issue_number`。
- 设计成**向后兼容**的规则（例如：claim 有 `issue_number` 时事件必须携带且匹配；claim 没有时不允许凭空补一个 Issue 号），并在协议文档里写清楚为什么这样选。
- 若盘点后发现无论如何都会破坏既有事件，**停下来回报**，不要擅自让既有绑定失效。

## 交付物
- 受控 writer 的校验补强 + 事件 schema 的必要字段说明。
- checker 侧授权判定：分支不一致拒绝；Issue 关联不成立拒绝；**相等不构成授权**（不能把 source_branch 相等当成 PR 身份证明）。
- 正反测试（至少上述三种 + 一条既有事件兼容性回归）。
- 协议文档更新（zh/en 都要，说明新增校验与兼容规则）。
- 一张 PR，走正常流程。

## 自己的 PR 怎么过门禁（重要）
你的工作项需要 claim。**允许的顺序**：先建分支 → 先开 Draft PR → `claim_work_item.py --id <AID> --pull-request <N> --issue <Issue>` 创建时直接绑定 → 再推实现。
- AID 必须走受控流程；申请前先 `git ls-remote` 看最新已占用编号，避免与并行任务撞号（本仓有多个并行代理）。
- Issue 必须真实存在且覆盖本次工作；Issue 创建时就要写 `AI-assisted work: YES` 与 evidence 路径，再与 PR 关联（temporal check 自 2026-12-01T00:00:00Z 起已生效）。
- claim 失败就停下来回报，不要绕。

## 绝对禁止
- 不改写/删除任何既有 A claim。
- 不手工改 B ledger。
- 不动 `required-context-audit` / `red-required-merges` 相关文件（那是别的 PR 的地盘）。
- 不把 `INCOMPLETE` 当 PASS。
- 不 force-push 他人分支。

## 回报
- 分支、head、PR 号
- 现存 `PR_BOUND` 事件盘点结果与兼容性方案
- 新增校验的代码位置与测试输出（含兼容性回归）
- 本 PR 自身 claim 结果
- 未做/做不了的部分与原因

## 重派补充（2026-12-01，上游 429 中断后重派）

- Windows PowerShell，禁止 WSL。
- 仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`，自建独立 worktree。
- `#1844` 已合入 main，绑定机制实际入口是 `scripts/ci/bind_claim_to_pull_request.py`，事件写在
  `refs/heads/aid-claim-events/<AID>/<event_id>`，以 claim commit 为唯一 parent、create-only，
  schema 必填 7 字段：`work_item_id`、`event_type`、`actor`、`created_at`、`reason`、`related_pr`、
  `claim_ref_sha`。以这个已合入实现为基线做补强，不另造一套。
- 已确认现存 `PR_BOUND` 事件涉及 `AID-2026-448`、`AID-2026-465`、`AID-2026-522`；先精确盘点再定
  兼容策略，`issue_number` 不能无条件必填。
- 不碰 `required-context-audit` 相关文件。
- 完成后按任务书「回报」清单回报。
