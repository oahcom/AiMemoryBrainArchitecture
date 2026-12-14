---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "consistency-recovery normative contract: content-addressed-blob-gc-and-schema-migration-contract"
    canonical_scope_id: "consistency-recovery/content-addressed-blob-gc-and-schema-migration-contract"
    canonical_scope_keywords:
      - "consistency-recovery"
      - "content-addressed-blob-gc-and-schema-migration-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/content-addressed-blob-gc-and-schema-migration-contract.md"
---

# 内容寻址对象存储原子写入、ForgetFence 安全两阶段 GC 与版本化 Schema 迁移契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [10-storage-consistency/content-addressed-blob-gc-and-schema-migration-contract.md](../../../10-storage-consistency/content-addressed-blob-gc-and-schema-migration-contract.md)
- Source revision: dfd86ecc78f06a57dc6f59bc09cb9b6fecc3248b

## 1. 范围与零重叠权威

本规范契约用于闭环 `Wave SR23-01`（`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`；收口 `ADR-TEC-002` 与 `SC-5D-04`），专攻 D5 内容寻址 Blob 原子写入与分片目录、ForgetFence 安全两阶段 Blob GC 以及版本化 Schema 迁移兼容性。嵌入式日志持久化与检查点委托 `SR18-04 (#3442)`，Phase-2 D1/D4 拆仓 `fencing_epoch` 委托 `SR19-05 (#3459)`，短事务意图/租约状态机委托 `SR20-05 (#3472)`。计划 Stage-2 锚点：`13-engineering-decisions/decision-register.md` 与 `10-storage-consistency/storage-physical-consistency-contract.md`。

## 2. `ContentAddressedBlobWriteAndShardContractV1` 与 `FenceSafeTwoPhaseBlobGcContractV1`

1. 分片路径为 `blobs/sha256/<digest[0:2]>/<digest[2:4]>/<digest>`（65,536 叶目录），配同挂载点 `.staging/` 与 `.quarantine/`。
2. 6 步原子写入：独占临时对象创建（仅属主权限）-> 流式 SHA-256 -> 临时对象持久化刷盘 -> 原子非覆盖发布 -> 父分片目录持久化刷盘 -> 只读不可变属性。
3. 去重写入前 MUST 核对活跃 `ForgetFence` 墓碑，命中则阻断复活并拒绝复用旧对象（`I-20`）。
4. 双车道三阶段 GC（`MARK -> QUARANTINE_AND_ANTI_RESURRECTION_REVERIFY -> SWEEP`）：`normal_orphan_lane`（带宽限期 `[TO_VALIDATE]`）与 `forget_fence_priority_lane`（绕过常规宽限期，绑定 `max_physical_reclaim_sla_seconds [TO_VALIDATE]`）。
5. `authoritative_pin_root_set` MUST 取以下集合并集：`D1_COMMITTED_REFS | D4_COMMITTED_REFS | IN_FLIGHT_PRIVATE_STAGED | IN_FLIGHT_PENDING_D1 | IN_FLIGHT_PENDING_D4 | ACTIVE_SNAPSHOT_EXPORT_PINS`。

## 3. `VersionedSchemaMigrationCompatibilityContractV1` 与显式错误码

1. `uint32` 单调版本号同步存储原生 Schema 版本头与 `aimba_schema_migrations`（含 `migration_id`、`phase ∈ {EXPAND, MIGRATE_DATA, CONTRACT}`、`checksum_sha256`、`min_compatible_app_version`）。
2. 强制 `N`/`N-1` 读写兼容与迁移前原子快照备份，严禁直接篡改底层元数据目录；Phase-2 分布式关系型后端强制非阻塞约束校验、在线并发建索引、`lock_timeout_ms [TO_VALIDATE]` 与干跑校验。
3. 显式错误码：`ERR_BLOB_WRITE_*`、`ERR_BLOB_READ_DIGEST_MISMATCH`、`ERR_BLOB_GC_EPOCH_STALE`、`ERR_BLOB_GC_ROOT_SNAPSHOT_FAILED`、`ERR_BLOB_GC_RESURRECTION_ABORT`、`ERR_BLOB_GC_PIN_VIOLATION`、`ERR_BLOB_GC_FORGET_SLA_BREACH`、`ERR_SCHEMA_MIG_VERSION_MISMATCH`、`ERR_SCHEMA_MIG_CHECKSUM_DRIFT`、`ERR_SCHEMA_MIG_DOWNGRADE_LOCKED`、`ERR_SCHEMA_MIG_PARTIAL_STATE`、`ERR_SCHEMA_MIG_LOCK_TIMEOUT`、`ERR_SCHEMA_MIG_FORBIDDEN_DESTRUCTIVE_DDL`、`ERR_SCHEMA_MIG_BACKUP_FAILED`。

## 4. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR23-01-01` | `rename` 前后断电/崩溃注入验证无半写可读对象且父目录持久化。 |
| `GATE-SR23-01-02` | `IN_FLIGHT_PENDING_D1/D4` 并发写入与 GC 同跑，`authoritative_pin_root_set` 零误删。 |
| `GATE-SR23-01-03` | `forget_fence_priority_lane` 物理回收 SLA 与防去重复活对抗测试实现 `0` `I-20` 泄漏。 |
| `GATE-SR23-01-04` | 位翻转/摘要失配读路径返回 `ERR_BLOB_READ_DIGEST_MISMATCH` 且不静默回退。 |
| `GATE-SR23-01-05` | 迁移中断/校验和漂移/降级冲突验证 Fail-Closed 与备份恢复等价性。 |
| `GATE-SR23-01-06` | `I-23`/`I-24` 双语镜像章节、字段与错误码 100% 对等。 |
