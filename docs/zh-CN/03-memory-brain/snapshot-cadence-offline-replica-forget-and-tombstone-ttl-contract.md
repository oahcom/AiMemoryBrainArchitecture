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
        - "Issue #3456 (SR19-02)：权威快照节奏、防复活 Tombstone TTL 与离线副本遗忘完成契约（DF-04）中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3456（SR19-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "D/I 联合防复活 Tombstone TTL 不变量、绑定 I-22 RTO 的双触发快照节奏、三态离线副本遗忘完成语义（DF-04）与零明文 MinimalAuditTombstone"
    canonical_scope_id: "memory-brain/snapshot-cadence-offline-replica-forget-tombstone-ttl"
    canonical_scope_keywords:
      - "memory-brain"
      - "snapshot-cadence"
      - "tombstone-ttl"
      - "offline-replica-forget"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md"
    en: "docs/en/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md"
    zh-CN: null
  steward: "Owner D（主责：Memory Brain / Governance / ForgetFence）、Owner I、Owner G、Owner A"
---

# 权威快照节奏、防复活 Tombstone TTL 与离线副本遗忘完成契约（`SR19-02` / `DF-04`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- 源文件版本：d72639111adfc71d7a7b31d6fa9824401424b565
- 英文对应：[Canonical Snapshot Cadence, Anti-Resurrection Tombstone TTL, and Offline Replica Forget Completion Contract](../../en/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3456` / `SR19-02` 的 Stage-1 Pure-Arch 规范契约；绑定既有 `I-16`、`I-20`、`I-22` 与 `GOV-DOC-001`/`002`，严禁新增 `I-25`）。

## 1. 防复活 Tombstone TTL 与双触发逻辑快照节奏

- **Tombstone TTL 硬约束（`I-20`）**：违反 `tombstone_retention_ttl >= max_backup_retention_ttl + safety_margin`（`safety_margin >= 7d`，默认 `30d + 7d = 37d`）的配置必须（MUST）在准入阶段静态拒绝；早于 `now_utc - tombstone_retention_ttl` 的超龄备份在 `RESTORE_FENCE_FILTERING` 下必须（MUST）`FAIL_CLOSED` 拒绝直接挂载。
- **双触发快照节奏（`I-22`）**：`max_commits_between_snapshots = 10000` **或** `max_snapshot_interval_sec = 3600` 先到先触发，且快照节奏参数必须（MUST）按 6 元组 `I-22` RTO 基准（commit 回放速率、快照大小、对象数、并发度、介质 IOPS、目标 RTO 上限）定容。

## 2. 三态离线遗忘完成语义（`DF-04`）与零明文 `MinimalAuditTombstone`

- **三态语义**：`ONLINE_ACKED`（在线副本租约内确认物理擦除）、`OFFLINE_LEASE_EXPIRED_FENCED`（离线租约超时围栏封禁，重连读路径必须（MUST）`FAIL_CLOSED` 返回 `ERR_FENCE_GENERATION_STALE` 直至 `local_applied_fence_generation >= authoritative_forget_fence_generation`）、`IMMUTABLE_BACKUP_REPLAY_FILTERED`（不可变冷备禁就地改写，恢复时必须（MUST）通过 `MinimalAuditTombstone` 过滤阻断复活）。
- **零明文 `MinimalAuditTombstone`**：必须（MUST）仅保留域隔离加盐 HMAC-SHA256 摘要与元数据（`tombstone_digest`、`tenant_id_hash`、`authoritative_forget_fence_generation`、`erased_at_utc`、`ttl_expires_at_utc`），硬禁存储原文、摘要、向量嵌入或原始 PII。

## 3. 可证伪验收门禁（`GATE-SR19-02-01`..`06`）

- `GATE-SR19-02-01`：`tombstone_retention_ttl < max_backup_retention_ttl + 7d` 配置静态拒绝。
- `GATE-SR19-02-02`：超龄备份恢复触发 `FAIL_CLOSED`，合规期备份恢复后已遗忘 ID 复活率 `= 0`。
- `GATE-SR19-02-03`：离线副本重连且 `local_applied_fence_generation < authoritative_forget_fence_generation` 时 100% 返回 `ERR_FENCE_GENERATION_STALE`。
- `GATE-SR19-02-04`：`MinimalAuditTombstone` 序列化扫描零明文 PII/内容/向量泄露。
- `GATE-SR19-02-05`：双触发快照参数在基准负载下恢复耗时满足 `I-22` RTO 预算。
- `GATE-SR19-02-06`：双语镜像与规范锚点一致性通过（`GOV-DOC-001`/`002`）。
