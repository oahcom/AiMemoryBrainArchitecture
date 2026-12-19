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
        - "Issue #3604 (SR23-05)：权威读快照租约、围栏前进中止与有界抑制传播图遍历契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3604（SR23-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "逻辑游标权威读快照租约（不钉死底层日志/MVCC）、安全优先于快照稳定性的围栏前进中止语义与两阶段分批抑制图遍历游标"
    canonical_scope_id: "memory-brain/canonical-read-snapshot-bounded-suppression-traversal"
    canonical_scope_keywords:
      - "canonical-read-snapshot"
      - "fence-advance-abort"
      - "bounded-suppression"
      - "sr23-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md"
    en: "docs/en/03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---

# 权威读快照租约、围栏前进中止与有界抑制传播图遍历契约（`SR23-05`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md)
- 源文件版本：cd1d7a8cd64a5e0404ef98fc0ea41142dec8c7b8
- 英文对应：[Canonical Read Snapshot Lease, Fence-Advance Abort, and Bounded Suppression Traversal Contract](../../en/03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3604` / `SR23-05` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`）。

## 1. 逻辑读快照租约与围栏前进中止

- `CanonicalReadSnapshotHandleV1`（与 `commit-cursor-semantics.md` §3.1/§10.1 对齐）绑定 `(snapshot_id, tenant_id, workspace_id, snapshot_commit_cursor, forget_fence_gen, permission_epoch, default_read_snapshot_lease_ms: 5000 [TO_VALIDATE], max_read_snapshot_ttl_ms: 30000, handle_mac)`，默认租约 `5000 ms [TO_VALIDATE]`、权威硬上限 `max_read_snapshot_ttl = 30s`（`30000 ms`，严禁超越），强制 No-Renewal Policy（过期句柄必须重新获取）与 `LOGICAL_CURSOR_ONLY`（不钉死底层日志/MVCC 事务）。
- `SnapshotFenceRevalidationAndExpiryContractV1` 执行逐跳前向重校验（`max_read_hops: 8 [TO_VALIDATE]`），并与 `commit-cursor-semantics.md` §3.1 建立 1:1 映射：遗忘围栏推进必须中止（子码 `ERR_SNAP_FENCE_ADVANCE_ABORT`，归属规范类 `SNAPSHOT_EXPIRED`），权限纪元推进必须中止（子码 `ERR_SNAP_PERM_EPOCH_REVOKED`，归属规范类 `EPOCH_FENCED`），过期或超 `30s` 硬上限必须返回 `ERR_SNAP_EXPIRED_REACQUIRE`（规范类 `SNAPSHOT_EXPIRED`）且严禁静默降级为 `READ COMMITTED`。

## 2. 两阶段有界抑制游标与门禁（`GATE-SR23-05-01`..`06`）

- `BoundedSuppressionGraphTraversalCursorV1`（与 `archived-restore-evidence-expiry-and-suppression-traversal-contract.md` §2 统一单一状态机）：Phase 0（`FENCE_ARMED`）`O(1)` 原子挂起 `ActiveSuppressionFence`；Phase 1（`DRAINING_CHUNKED_FENCED`）执行确定性防环字典序分批 BFS（持久化 `checkpoint_frontier_cursor`、`visited` 集与 `cycle_edges_detected`，`[TO_VALIDATE]` 上限含 `max_traversal_depth: 16`、`max_visited_nodes` / `max_total_nodes_per_job: 100000`、`max_traversal_wall_clock_ms`、`500` 节点/批、`2000` 边/批、前沿 `4096`、间隔 `20ms`）；任一上限溢出严禁静默截断，原子转入 `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` 并经 Tier 1 分块排空或重试耗尽后升级至 Tier 2 `SCOPE_QUARANTINE_FENCED`（别名 `FAILED_NEEDS_INTERVENTION`，P0 告警），`COMPLETED` 前严禁撤除 `ActiveSuppressionFence`。
- **10 项显式错误码**：`ERR_SNAP_EXPIRED_REACQUIRE`、`ERR_SNAP_FENCE_ADVANCE_ABORT`、`ERR_SNAP_PERM_EPOCH_REVOKED`、`ERR_SNAP_INVALID_OR_TAMPERED`、`ERR_SNAP_HOP_BUDGET_EXCEEDED`、`ERR_SUPP_TRAV_BATCH_TIMEOUT`、`ERR_SUPP_TRAV_BACKPRESSURE_PAUSED`、`ERR_SUPP_TRAV_DEPTH_LIMIT_EXCEEDED`、`ERR_SUPP_TRAV_NODE_CAP_EXCEEDED`、`ERR_SUPP_TRAV_LEASE_CONFLICT`。
- **验收门禁**：
  - `GATE-SR23-05-01`：`LOGICAL_CURSOR_ONLY` 租约不阻塞日志检查点或后台 compaction/VACUUM。
  - `GATE-SR23-05-02`：读期间遗忘围栏或权限纪元推进时，立即以对应安全错误中止（零旧数据泄漏）。
  - `GATE-SR23-05-03`：快照过期返回 `ERR_SNAP_EXPIRED_REACQUIRE`，零静默降级为 `READ COMMITTED`。
  - `GATE-SR23-05-04`：深/宽抑制遍历执行批次/前沿/深度上限并支持幂等重启（`I-16`）。
  - `GATE-SR23-05-05`：`SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` 与 `SCOPE_QUARANTINE_FENCED`（`FAILED_NEEDS_INTERVENTION`）状态均保持 `ActiveSuppressionFence` 武装（`I-20`）。
  - `GATE-SR23-05-06`：EN/ZH-CN 镜像对齐满足 `I-23`/`I-24`。
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
