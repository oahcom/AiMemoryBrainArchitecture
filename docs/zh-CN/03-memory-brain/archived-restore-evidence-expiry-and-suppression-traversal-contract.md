---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3518 (SR21-05)：归档记忆恢复前置校验、证据过期隔离与有界抑制依赖图遍历契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3518（SR21-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "归档记忆恢复失败封闭前置校验顺序、过期证据隔离与防环有界抑制图遍历（闭合 memory-lifecycle-manager 恢复预检与抑制遍历章节）"
    canonical_scope_id: "memory-brain/archived-restore-evidence-expiry-suppression-traversal"
    canonical_scope_keywords:
      - "archived-restore"
      - "evidence-expiry"
      - "suppression-traversal"
      - "sr21-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md"
    en: "docs/en/03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---

# 归档记忆恢复前置校验、证据过期隔离与有界抑制依赖图遍历契约（`SR21-05`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md)
- 源文件版本：87b071e74b7bfd8d787845a556f935291d87957a
- 英文对应：[Archived Restore Prechecks, Evidence Expiry Quarantine, and Bounded Suppression Traversal Contract](../../en/03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3518` / `SR21-05` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-05`、`I-06`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`，不变量集合保持不变）。

## 1. 归档恢复前置校验与证据过期隔离

- 严格 Fail-Closed 顺序：(1) `provenance_parent_ids` 溯源完整性（`ERR_RESTORE_PROVENANCE_UNVERIFIABLE`）；(2) 实时 `caller_scope_id` + `current_permission_epoch`（`ERR_RESTORE_SCOPE_OR_EPOCH_DENIED`）；(3) 传递祖先 `evaluated_forget_fence_gen`（`FORGOTTEN_OR_REVOKED_BLOCKED` / `ERR_RESTORE_BLOCKED_BY_FORGET_OR_REVOKED_EVIDENCE`）；(4) `EXPIRED_REQUIRES_REVALIDATION` 仅置正交恢复隔离态 `RestoreDisposition = RESTORED_NEEDS_REVALIDATION` 并派发 `Owner E` `revalidation_ticket_id`（此时 `MemoryLifecycle` 保持 `Archived`，严禁作为第 8 项 `MemoryLifecycle` 状态，`I-06`）；仅 `VALID_CURRENT` 允许原子 CAS `Archived -> Active`（并发冲突返 `ERR_RESTORE_CONCURRENT_FENCE_OR_EPOCH_CONFLICT`）。

## 2. 有界抑制依赖图遍历与门禁（`GATE-SR21-05-01`..`06`）

- 与 `03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md` §3 共享单一规范有界抑制遍历状态机与 `ERR_SUPP_TRAV_*` 错误码体系：Phase 0 `FENCE_ARMED`（`O(1)` 原子安装 `ActiveSuppressionFence`）-> Phase 1 `DRAINING_CHUNKED_FENCED`（确定性防环字典序 BFS、`visited` 集、`cycle_edges_detected` 与持久化 `checkpoint_frontier_cursor`）-> `COMPLETED`；统一 `[TO_VALIDATE]` 上限（`max_traversal_depth: 16`、`max_visited_nodes` / `max_total_nodes_per_job: 100000`、`max_traversal_wall_clock_ms` 及分批上限 `500/2000/4096/20ms`）；溢出严禁静默截断，原子转入 `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` 并两级升级至 `DRAINING_CHUNKED_FENCED` 与 `SCOPE_QUARANTINE_FENCED`（别名 `FAILED_NEEDS_INTERVENTION`，P0 告警），`COMPLETED` 前严禁撤除 `ActiveSuppressionFence`。
- `GATE-SR21-05-01..06` 验证 3 跳僵尸恢复阻断、过期证据隔离、Epoch/CAS 竞态、防环 BFS、溢出围栏封闭及崩溃恢复与 `I-23`/`I-24`。
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
