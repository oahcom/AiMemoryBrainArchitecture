---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/reconcile-3964-storage-physical-consistency-2026-12-19.md"
    en: "docs/en/14-ai-development/reports/reconcile-3964-storage-physical-consistency-2026-12-19.md"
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
        - "14-ai-development/reports/reconcile-3964-storage-physical-consistency-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-19"
      last_verification_note: "已针对 origin/main 与 origin/release/2026-12-19 完成 PR #3964 冲突对账核验。"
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
    canonical_scope: "release/2026-12-19 上 PR #3964 的 supersedes 对账审计记录。"
    canonical_scope_id: "ai-development/reconcile-3964-storage-physical-consistency-2026-12-19"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "release-train"
      - "release-2026-12-19"
      - "pr-3964"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Supersedes 对账审计记录 — `#3964`（`release/2026-12-19`）

## 1. 核验基线

- 已在 `vm-43-ubuntu` 的隔离 `/tmp` 工作区中，针对 `origin/release/2026-12-19`（`c862553ea3ad53339837afb3aa94e633b6776de3`）与 `origin/main`（`b1a7655e65f71af5e8c4ae68e69ef16acb66e988`）完成核验。
- 被替代合并提交：`a7dc812d0652d9a92a816c543fd199899481d746`（`#3964`，`docs(storage): close OPEN-STORAGE-01 pointer in storage-physical-consistency-contract (#3118)`）。

## 2. 冲突分析与后续演进链路

- 将 `#3964` 重放至 `origin/main` 时，会在 `docs/en/` 与 `docs/zh-CN/` 两份 `storage-physical-consistency-contract.md` 镜像的 `Source revision` 处与已落地 `origin/main` 的 `#4296`（`0b2a8c5e89`）冲突。
- 同时，`#3964` 原本硬编码指向了尚未晋级 `origin/main` 的草案路径 `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`，该断链已在 `release/2026-12-19` 上被后续修复 `#4172`（`f88fc61f81`）替换为指向 Issue `#3118` 与 §2.3 的自包含说明。
- 替代原始 `#3964` 提交可解除重放阻塞，完整保留 `origin/main` 上已收敛的 `#4296`，且避免重新引入未晋级断链路径。

## 3. 被替代提交清单

| PR | 被替代 SHA | 处置结论 |
|---|---|---|
| `#3964` | `a7dc812d0652d9a92a816c543fd199899481d746` | 与 `origin/main` 上 `#4296` 冲突且原断链已被 `#4172` 修正；通过零冲突对账记录安全替代。 |

## 4. 范围与重放安全性

- 本次仅新增规范报告及 EN/zh-CN 镜像，零冲突路径，确保干净 cherry-pick 到 `origin/main`。
