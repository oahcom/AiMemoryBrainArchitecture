---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-452/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring snapshot; prompt provenance and final repository verification are not independently verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-452"
      - "PR #1752"
      - "durable AID claim occupancy"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 任务：PR #1752 收敛裁决与 Session Evidence 补齐

仓库：`oahcom/AiMemoryBrainArchitecture`

PR：`#1752`

目标 head：`be89a16f1f4efe00d182cbf499e3b1bada0048cb`

目标 base：`68ea15d87f83712bf723af41c6efff4aeb6b7d49`

## 任务目标

为 PR #1752 完成两个 required 红项的治理收敛：

1. 解决 GOV-DOC-001 对 `scripts/ci/aid-claims/AUTHORITY.md` 的拒绝。
2. 修正 Session Evidence 中把 PR #1733 当作 Issue 引用的问题，并建立完整的 AI-assisted Work Item 证据链。

## 裁决

### AUTHORITY 文件

将：

`scripts/ci/aid-claims/AUTHORITY.md`

改名为：

`scripts/ci/aid-claims/AUTHORITY.txt`

不将其移动到受治理 Markdown 根，不新增双语文档，不引入 document_metadata 要求。

理由：该文件没有代码引用，门禁对根外新增 Markdown 无条件拒绝，改用纯文本扩展名即可消除这一结构性冲突。

### Work Item

使用：

`AID-2026-452`

声明：

- `AI-assisted work: YES`
- `Work Item ID: AID-2026-452`
- `Session evidence reference(s):` 指向本 Work Item 的 session-evidence.md。
- `Related issue(s): #1750, #1759`

两个关联 Issue 均采用 `LEGACY_UNDECLARED`，不修改它们的正文。

### 证据范围

必须保留：

- PR #1752 的实现事实。
- Repository hygiene 已经通过的实测事实。
- GOV-DOC-001 原始失败及其结构性原因。
- PR #1733 是 PR 而不是 Issue 的区别。
- #1750 和 #1759 的历史声明状态。
- Prompt snapshot 的实际 SHA-256 和字节数。

不得声称：

- 最终 exact-Head CI 已通过。
- 独立审查已经完成。
- Owner 已经接受。
- 尚未执行的命令已经成功。

## 交付边界

本 Work Item 记录 PR #1752 的 AI 辅助作者工作及其证据，不授权修改既有 Issue 正文，不授权修改其他 Work Item 的 manifest 或 claim ref，不授权修改 branch protection 或 required contexts。
