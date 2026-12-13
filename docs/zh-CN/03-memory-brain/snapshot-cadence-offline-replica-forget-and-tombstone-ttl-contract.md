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
      archival_reason: null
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
- 源文件版本：cb3bed8abc7b377d54316181339608a2f0b72f2e
- 英文对应：[Snapshot Cadence, Anti-Resurrection Tombstone TTL, and Offline Replica Forget Disposition Contract](../../en/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- 状态：`Draft` / `Non-Canonical` / `Unverified`（面向 Issue `#3456` / `SR19-02` 的 Pure-Architecture Stage-1 伴随契约；待 Owner D / Owner I 联合批准）
- 权威与边界：通过零冲突 Stage-1 伴随契约拟议收口 `03-memory-brain/canonical-memory-store.md`、`03-memory-brain/memory-lifecycle-manager.md` 与 `01-system-architecture/data-flows.md`（`DF-04`）中的 4 处显式 `OPEN` / `PENDING` 未决项（Stage-2 最小反链延后；零触碰 `#3254`）。向 `SR19-01`/`SR19-03`/`SR19-06` 导出单调 64-bit `authoritative_forget_fence_generation`，并显式继承按 `ForgetOperation ID` 幂等且单调安装围栏的 `I-16` 语义。严格绑定规范不变量 `I-16`、`I-20`、`I-22` 与 `GOV-DOC-001`/`GOV-DOC-002`；**不**引入超越 `I-24` 的顶层不变量。

## 1. 拟议 D/I 联合防复活 Tombstone TTL 不变量（`I-20`）

- **拟议硬保留不等式（待 Owner D/I 联合批准；与 `09-security-governance/forget-anti-rollback-recovery-addendum.md` §3 `AntiResurrectionRetentionAttestation` 及 `AID-2026-001` §4 统一）**：`tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms + safety_margin_ms`（其中 `safety_margin_ms >= 0`，推荐运维安全余量 `7d [TO_VALIDATE]`，严格保证 `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` 以在 `I-20` 下封闭离线见证租约窗口内的复活风险）且 `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`。该联合不等式仍处于 **Pending Joint Owner D/I Ratification**（在 Owner D 与 Owner I 显式联合批准前不构成已批准规范要求）；获双方批准后，违反任一边界的配置 MUST 在准入阶段 fail-closed 静态拒绝。
- **Owner I 未知/无界备份隔离**：沿用 Owner I 防回滚策略，任何未知、无界、非正或未经证明的 `max_backup_retention_ttl` 上限 MUST 失败封闭并进入隔离态（`QUARANTINE_FAIL_STOP` / `RestoreFenced`）；在经证明的有限正上限验证通过前，恢复激活 MUST 保持阻断。
- **恢复围栏过滤（`RESTORE_FENCE_FILTERING`）**：任何时间戳早于 `now_utc - tombstone_retention_ttl` 的备份快照 MUST 以 `FAIL_CLOSED` 拒绝直接挂载，以确保已遗忘记录永不复活。
- **禁止 Tombstone 提前垃圾回收（`NO_EARLY_TOMBSTONE_GC`）**：`ttl_expires_at_utc` 自 `erased_at_utc` 起按 UTC 秒计（`ttl_expires_at_utc = erased_at_utc + tombstone_retention_ttl`）。在 `now_utc < ttl_expires_at_utc` 期间，或当任何仍保留的备份快照或尚未收敛的离线副本回放路径仍可能重新引入已遗忘记录时，规范 `Tombstone` 或其必需的恢复围栏 / `MinimalAuditTombstone` 投影 MUST NOT 被垃圾回收；任何提前 GC 尝试 MUST 失败封闭（`ERR_TOMBSTONE_TTL_ACTIVE`）。

## 2. 双触发逻辑快照节奏与 `I-22` RTO 绑定

- **双触发节奏（`OR` 逻辑，先到先触发）**：
  - `max_commits_between_snapshots = 10000 [TO_VALIDATE]` **或** `max_snapshot_interval_sec = 3600 [TO_VALIDATE]`。
- **六元组 `I-22` RTO 预算绑定**：快照节奏参数 MUST 依据六元组恢复画像 `(commit_replay_rate, snapshot_bytes, object_count, replay_concurrency, storage_iops, target_rto_upper_bound)` 定容，使崩溃或冷恢复在可复现基准负载（`10000` 次提交、`1 GiB` 快照、`100000` 对象、`4` 并发回放、`3000` IOPS NVMe）下严格满足 `target_rto_upper_bound <= 300s [TO_VALIDATE]`。

## 3. 三态离线副本遗忘处置与隔离语义（`DF-04`）

| 副本状态 | 规范处置与完成边界 |
|---|---|
| `ONLINE_ACKED` | **擦除已确认（计入完成证据）**：在线副本在有效租约窗口内按 `I-16`（以 `ForgetOperation ID` 幂等）完成物理/加密擦除并确认。 |
| `OFFLINE_LEASE_EXPIRED_FENCED` | **仅属失败封闭访问抑制/隔离（绝非全局遗忘完成）**：离线副本租约到期后由权威端标记围栏封禁。其重连时读路径 MUST `FAIL_CLOSED` 返回 `ERR_FENCE_GENERATION_STALE`，直至追平满足 `local_applied_fence_generation >= authoritative_forget_fence_generation`。租约过期或围栏封禁 MUST NOT 满足或自动推进全局遗忘完成；全局遗忘完成需依 Owner D/I 联合完成规则提供物理/加密擦除证据。 |
| `IMMUTABLE_BACKUP_REPLAY_FILTERED` | **不可变冷备恢复过滤**：不可变冷备禁止就地改写；任何恢复 MUST 通过规范 Tombstone / `MinimalAuditTombstone` 围栏过滤以阻断复活。 |

## 4. 零明文 `MinimalAuditTombstone` 投影模式

`MinimalAuditTombstone` 是派生自且严格区别于 `03-memory-brain/canonical-memory-store.md` §9 冻结的规范 `Tombstone` 记录（保留 `partition_id`、`target_type`、`forget_operation_id`、`target_set_digest`、`i_permission_epoch` 及相关治理字段，绝不替代或缩减规范 Tombstone）的**零明文审计摘要投影**。`MinimalAuditTombstone` MUST 仅存储域隔离加盐 HMAC-SHA256 摘要与非敏感审计元数据：`{ tombstone_digest, tenant_id_hash, authoritative_forget_fence_generation, erased_at_utc, ttl_expires_at_utc }`。严禁存储原文内容、摘要、向量嵌入或原始 PII（`I-20`）。

## 5. 可证伪验收门禁（`GATE-SR19-02-01`..`07`）

1. **`GATE-SR19-02-01`**：任何（在 D/I 联合批准后）违反 `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms + safety_margin_ms`（推荐运维余量 `7d [TO_VALIDATE]`）或 `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`，或存在未知/无界/非正/未经证明 `max_backup_retention_ttl_ms` 上限的配置，均静态拒绝或失败封闭隔离（`I-20`）。
2. **`GATE-SR19-02-02`**：超龄备份恢复触发 `FAIL_CLOSED`；合规期备份恢复后已遗忘 ID 复活率 `= 0`。
3. **`GATE-SR19-02-03`**：离线副本重连且 `local_applied_fence_generation < authoritative_forget_fence_generation` 时 100% 返回 `ERR_FENCE_GENERATION_STALE`，且 `OFFLINE_LEASE_EXPIRED_FENCED` 绝不推进全局遗忘完成。
4. **`GATE-SR19-02-04`**：`MinimalAuditTombstone` 序列化扫描确认零明文 PII、内容、摘要或向量嵌入泄露，同时保持与规范 §9 `Tombstone` 的兼容性。
5. **`GATE-SR19-02-05`**：在可复现基准负载（`10000` 次提交、`1 GiB` 快照、`100000` 对象、`4` 并发回放、`3000` IOPS）下冷/崩溃恢复满足 `target_rto_upper_bound <= 300s [TO_VALIDATE]`（`I-22`）。
6. **`GATE-SR19-02-06`**：`docs/en/` 与 `docs/zh-CN/` 镜像通过双语一致性与规范锚点完整性校验（`GOV-DOC-001`/`GOV-DOC-002`）。
7. **`GATE-SR19-02-07`**：在 `now_utc >= ttl_expires_at_utc` 之前（或当合规期备份或尚未收敛的离线副本回放路径仍存在时）尝试垃圾回收规范 `Tombstone` 或其恢复围栏 / `MinimalAuditTombstone` 投影时，100% 失败封闭拒绝并返回 `ERR_TOMBSTONE_TTL_ACTIVE`。
