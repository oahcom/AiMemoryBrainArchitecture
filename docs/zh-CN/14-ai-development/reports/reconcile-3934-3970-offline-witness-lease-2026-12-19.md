---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/reconcile-3934-3970-offline-witness-lease-2026-12-19.md"
    en: "docs/en/14-ai-development/reports/reconcile-3934-3970-offline-witness-lease-2026-12-19.md"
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
        - "14-ai-development/reports/reconcile-3934-3970-offline-witness-lease-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-19"
      last_verification_note: "已核验 #3934 与 #3970 涉及的三语合约在 origin/main 与 origin/release/2026-12-19 逐字节一致。"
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
    canonical_scope: "release/2026-12-19 上同文件归并 PR #3934 与 #3970 的 supersedes 对账审计记录。"
    canonical_scope_id: "ai-development/reconcile-3934-3970-offline-witness-lease-2026-12-19"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "release-train"
      - "release-2026-12-19"
      - "pr-3934"
      - "pr-3970"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Supersedes 对账审计记录 — 同文件归并 `#3934` 与 `#3970`（`release/2026-12-19`）

## 1. 核验基线与同文件归并原因

- 已在 `vm-43-ubuntu` 的隔离 `/tmp` 工作区中，针对 `origin/release/2026-12-19`（`c862553ea3ad53339837afb3aa94e633b6776de3`）与 `origin/main`（`b1a7655e65f71af5e8c4ae68e69ef16acb66e988`）完成核验。
- **同文件归并原因**：PR `#3934`（`6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`）与 PR `#3970`（`b215d378f9b45cf82b0e633b2b93dbe2ce55b84c`）修改完全相同的三语合约文件（`10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` 及 `docs/en/`、`docs/zh-CN/` 镜像），且 `#3970` 直接建立在 `#3934` 之上，按规范归并为单一 PR 消除同文件串联冲突。

## 2. 冲突分析与语义保留

- 上述三份合约文件在 `origin/main` 与 `origin/release/2026-12-19` 之间的差异为 `0` 字节（逐字节一致）。
- 直接检查 `origin/main` 正文确认两笔 PR 的全部规范语义均已完整落地，并与后续 `#4247`（SSOT-6）演进一致：
  - `#3934`：`TIER_3_OS_KEYCHAIN_ONLY = 0` ms 故障关闭离线租约上限。
  - `#3970`：`TIER_1_HW_MONOTONIC_NV = [TO_VALIDATE]` 与 `TIER_2_HW_KEY_ATTESTED_NO_NV = [TO_VALIDATE]` 未校准上限（仅校准后的 Tiers 1–2 允许，Tiers 3–4 禁止）。

## 3. 被替代提交清单

| PR | 被替代 SHA | 处置结论 |
|---|---|---|
| `#3934` | `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4` | 已 100% 落地，且 `origin/main` 与 `origin/release/2026-12-19` 逐字节一致。 |
| `#3970` | `b215d378f9b45cf82b0e633b2b93dbe2ce55b84c` | 已 100% 落地，且 `origin/main` 与 `origin/release/2026-12-19` 逐字节一致。 |

## 4. 范围与重放安全性

- 本次仅新增规范报告及 EN/zh-CN 镜像，零冲突路径，确保干净 cherry-pick 到 `origin/main`。
