---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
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
        - "14-ai-development/work-items/AID-2027-083/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "Issue #2025 Owner Option B non-v1 governance specification; pending independent review and approval."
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
    canonical_scope: "Out-of-tree work-item-claims ledger cutover and retirement of in-tree ledger bootstrap (Issue #2025 Owner Option B)"
    canonical_scope_id: "ai-development/out-of-tree-claim-ledger-cutover-policy"
    canonical_scope_keywords:
      - work-item-claims
      - out-of-tree-ledger
      - issue-2025
      - fail-closed
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 仓外 Work Item Claim 投影账本切换与仓内引导路径退役规范（Issue #2025 Owner Option B）

- 状态：`Draft` / `Unverified`（面向 Issue `#2025` / PR `#3927` / `AID-2027-083`）
- 英文镜像：[OUT-OF-TREE-CLAIM-LEDGER-CUTOVER-POLICY.en.md](./OUT-OF-TREE-CLAIM-LEDGER-CUTOVER-POLICY.en.md)
- 权威顺序：依据 ADR-010 与 `WORK-ITEM-ID-CLAIM-CONSISTENCY-PROTOCOL-v1.md`，`refs/heads/aid-claims/<AID>`（通过 HTTP 201 create-only 创建）是 Work Item ID 分配的唯一权威来源；`refs/heads/work-item-claims` 及其 `work-item-claims.yaml` 仅作为只读投影与历史留存账本。

## 1. 范围与 Owner Option B 治理目标

1. 固化 `origin/work-item-claims` 为唯一的仓外投影账本来源。
2. 正式退役旧版未使用的仓内账本引导路径（in-tree ledger bootstrap），消除隐式回退或静默读取仓内历史副本的风险。
3. 保持 `WORK-ITEM-ID-CLAIM-CONSISTENCY-PROTOCOL-v1.{md,en.md}` 历史基线完整可读，不篡改 v1 历史文本。

## 2. Fail-Closed 校验与诊断契约

- 在权威模式（authoritative mode）下，`scripts/ci/check_work_item_uniqueness.py` 必须仅从 `origin/work-item-claims` 读取投影账本，严禁回退至仓内引导路径。
- 当 `origin/work-item-claims` 不可达、缺失或无法解析时，校验器必须立即 Fail-Closed 并输出明确诊断信息，不得静默放行或回落到空账本。
- 涉及 `scripts/ci/check_work_item_uniqueness.py`、`scripts/ci/test_work_item_uniqueness.py` 与 `scripts/ci/test_work_item_claims.py` 的变更必须通过全部单元测试与仓库 6 项必选本地门禁。

## 3. 边界与不变量声明

- 本规范不修改 `crates/**`、`.rs` 源码、`14-ai-development/work-items/INDEX.md` 或分支保护规则集。
- 本规范与英文镜像保持 1:1 语义同步，英文镜像通过 40 位 Git blob SHA 锁定本文件版本。
