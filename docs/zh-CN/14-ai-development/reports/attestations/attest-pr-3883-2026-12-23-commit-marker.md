---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/attestations/attest-pr-3883-2026-12-23-commit-marker.md"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/reports/attestations/attest-pr-3883-2026-12-23-commit-marker.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-23"
      last_verification_note: "1-to-1 retroactive attestation carrier repair for historical commit 0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7 (PR #3883, Issue #3779) on release/2026-12-23 (base c631797fb39538b44a75080ed5dfe7484f95d7bc); prior carrier PR #4537 omitted the structured marker from its squash commit message."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "1-to-1 retroactive attestation carrier repair record for PR #3883 (Issue #3779) on release/2026-12-23."
    canonical_scope_id: "ai-development/retroactive-attestation-pr-3883-2026-12-23-commit-marker"
    canonical_scope_keywords:
      - "retroactive-attestation"
      - "commit-marker-repair"
      - "pr-3883"
      - "issue-3779"
      - "release-2026-12-23"
      - "release-train"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 追溯认证记录 — PR `#3883`（`release/2026-12-23`）— 提交消息标记修复

## 1. 基线校验

- 基线分支：`release/2026-12-23`
- 已验证基线 HEAD：`c631797fb39538b44a75080ed5dfe7484f95d7bc`
- 目标历史 PR：`#3883`（将 `IDEMPOTENCY_CONFLICT` 与终态 `ABORTED_ROLLBACK_DETECTED` 隔离，关联 `#3779`）
- 关联 Issue：`#3779`
- 目标历史提交 SHA：`0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7`
- 历史合入时间：`2026-12-11T05:43:43Z`（合入 `release/2026-12-11`）
- 先前载体 PR：`#4537`（于 `2026-12-23T05:30:04Z` 合并为 `6fecd78400798178b54bebf6f83a8d741819ac46`；其默认 squash 提交消息遗漏了结构化标记，因此本 PR 在 PR 正文与合并提交消息中重新携带该标记）
- 认证粒度：**单 PR 严格绑定 1 个历史提交**（遵循 `#4432` 一对一认证边界）。

## 2. 认证的严格祖先提交（1）

| 目标 SHA | 历史 PR | `c631797f` 严格祖先 | 改动文件数 / 后续叠加提交数 | 变更范围摘要 |
| :--- | :--- | :--- | :--- | :--- |
| `0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7` | `#3883` | 是 | 3 个文件 / 511 次后续提交 | 在 `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`、`docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` 与 `docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`（+14/-11）中将 `IDEMPOTENCY_CONFLICT` 与终态 `ABORTED_ROLLBACK_DETECTED` 隔离（`#3779`），冲突重复请求不篡改原持久化记录、回执与门控，并更新一致性测试向量 `F-05`。 |

## 3. 边界声明

- 仅为同一历史提交新增三份三语提交消息载体记录；对既有文件、`crates/**`、`scripts/**` 与 `.github/workflows/**` 均为零修改。
- 不触碰 `main`，不声称 Owner 批准。
- 结构化认证标记（`Aimba-Attests-Commit: 0d5ff5206b7dd7d7a15e03408cce79a3cf6656d7`）写入 PR 正文与提交尾注；本修复 PR 必须连同 PR 正文一起 squash 合并（1 对 1 范围）。
