---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3456 (SR19-02)：拟议快照节奏、防复活 Tombstone TTL 与离线副本遗忘处置契约（DF-04）中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3456（SR19-02）的拟议规范契约中文镜像；待 Owner D/I 联合批准与运行时验证。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archived_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "拟议 D/I 联合防复活 Tombstone TTL 不变量、绑定 I-22 RTO 的双触发快照节奏、三态离线副本遗忘处置语义（DF-04）与零明文 MinimalAuditTombstone 投影"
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

# 快照节奏、防复活 Tombstone TTL 与离线副本遗忘处置契约（`SR19-02` / `DF-04`）

- 源规范：[根级规范文档](../../../03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- 源文件版本：abd6d7f726a414fa13872735fc31e84817807dbd
- 英文对应：[Snapshot Cadence, Anti-Resurrection Tombstone TTL, and Offline Replica Forget Disposition Contract](../../en/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- 状态：`Draft` / `Non-Canonical` / `Unverified`（面向 Issue `#3456` / `SR19-02` 的 Stage-1 Pure-Arch 伴随契约，待 Owner D/I 联合批准；继承按 `ForgetOperation ID` 幂等的 `I-16` 语义，绑定 `I-20`、`I-22` 与 `GOV-DOC-001`/`002`，严禁新增 `I-25`）。

## 1. 拟议防复活 Tombstone TTL 与双触发逻辑快照节奏

- **拟议 Tombstone TTL 硬约束（`I-20`，待 Owner D/I 联合批准）**：强制 `tombstone_retention_ttl >= max_backup_retention_ttl + safety_margin`（`safety_margin >= 7d [TO_VALIDATE]`，默认 `30d + 7d = 37d [TO_VALIDATE]`）；未知、无界、非正或未经证明的 `max_backup_retention_ttl` 上限 MUST 失败封闭进入隔离态（`QUARANTINE_FAIL_STOP` / `RestoreFenced`）；早于 `now_utc - tombstone_retention_ttl` 的超龄备份在 `RESTORE_FENCE_FILTERING` 下 MUST `FAIL_CLOSED` 拒绝直接挂载。
- **双触发快照节奏（`I-22`）**：`max_commits_between_snapshots = 10000 [TO_VALIDATE]` **或** `max_snapshot_interval_sec = 3600 [TO_VALIDATE]` 先到先触发，绑定 6 元组 `I-22` RTO 基准（commit 回放速率、快照大小、对象数、并发度、介质 IOPS、目标 RTO 上限），在可复现基准负载（`10000` 次提交、`1 GiB` 快照、`100000` 对象、`4` 并发回放、`3000` IOPS NVMe）下满足 `target_rto_upper_bound <= 300s [TO_VALIDATE]`。

## 2. 三态离线遗忘处置语义（`DF-04`）与零明文 `MinimalAuditTombstone` 投影

- **三态处置语义**：`ONLINE_ACKED`（在线副本在租约内按 `I-16` `ForgetOperation ID` 幂等完成物理/加密擦除并确认，计入完成证据）、`OFFLINE_LEASE_EXPIRED_FENCED`（**仅属失败封闭访问抑制/隔离态，绝非全局遗忘完成态**；离线租约超时围栏封禁，重连读路径 MUST `FAIL_CLOSED` 返回 `ERR_FENCE_GENERATION_STALE` 直至 `local_applied_fence_generation >= authoritative_forget_fence_generation`，租约过期或围栏封禁 MUST NOT 自动推进全局遗忘完成）、`IMMUTABLE_BACKUP_REPLAY_FILTERED`（不可变冷备禁就地改写，恢复时通过规范 Tombstone / `MinimalAuditTombstone` 过滤阻断复活）。
- **零明文 `MinimalAuditTombstone` 投影**：派生自且严格区别于 `canonical-memory-store.md` §9 冻结的规范 `Tombstone` 记录（保留 `partition_id`、`target_type`、`forget_operation_id`、`target_set_digest`、`i_permission_epoch` 等字段，绝不替代或缩减规范 Tombstone），仅保留域隔离加盐 HMAC-SHA256 摘要与审计元数据（`tombstone_digest`、`tenant_id_hash`、`authoritative_forget_fence_generation`、`erased_at_utc`、`ttl_expires_at_utc`），硬禁存储原文、摘要、向量嵌入或原始 PII。

## 3. 可证伪验收门禁（`GATE-SR19-02-01`..`06`）

- `GATE-SR19-02-01`：`tombstone_retention_ttl < max_backup_retention_ttl + 7d [TO_VALIDATE]` 静态拒绝，未知/无界/非正备份保留上限失败封闭隔离。
- `GATE-SR19-02-02`：超龄备份恢复触发 `FAIL_CLOSED`，合规期备份恢复后已遗忘 ID 复活率 `= 0`。
- `GATE-SR19-02-03`：离线副本重连且 `local_applied_fence_generation < authoritative_forget_fence_generation` 时 100% 返回 `ERR_FENCE_GENERATION_STALE`，且 `OFFLINE_LEASE_EXPIRED_FENCED` 绝不推进全局遗忘完成。
- `GATE-SR19-02-04`：`MinimalAuditTombstone` 序列化扫描零明文 PII/内容/向量泄露，且保持与规范 §9 `Tombstone` 的兼容性。
- `GATE-SR19-02-05`：在可复现基准负载（`10000` 次提交、`1 GiB`、`100000` 对象、`4` 并发、`3000` IOPS）下冷/崩溃恢复满足 `target_rto_upper_bound <= 300s [TO_VALIDATE]`（`I-22`）。
- `GATE-SR19-02-06`：双语镜像与规范锚点一致性通过（`GOV-DOC-001`/`002`）。
