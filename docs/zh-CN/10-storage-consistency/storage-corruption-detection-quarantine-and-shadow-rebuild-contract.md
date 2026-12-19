---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md 的中文双语镜像（Issue #3741 / SR24-05）。"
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md"
    en: "docs/en/10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md"
    zh-CN: null
---
# 存储引擎物理损坏探测、只读隔离与并发外部内容索引影子重建契约（SR24-05）

- 源规范：[`10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md`](../../../10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md)
- 源版本: 77263a7f405a674378c8310654df52e368f2d970

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3741`（`SR24-05`，Owner G 主责；Owner D/F/I/A 会签）。
- **Stage 1 范围**：定义分级物理损坏探测（`quick_check`/`integrity_check`/页级校验和/外部词法索引跨表校验）、双态隔离与防备份投毒防火墙、以及绑定 `CanonicalCommitCursor` + `ForgetFence` 的外部内容索引并发影子重建与原子切换独立规范契约。
- **显式非重叠边界**：嵌入式存储刷盘 EIO 与日志 6 点掉电恢复归口 `SR18-04 (#3442)`，词法索引物理擦除与 CJK 分词归口 `SR19-06 (#3460)`，DF-05 验收映射归口 `SR21-06 (#3519)`，CAS Blob 原子写归口 `SR23-01 (#3600)`。Stage 2 回链更新 `storage-physical-consistency-contract.md` 与 `canonical-memory-store.md`。
- **约束不变量**：`I-05`、`I-14`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准周期检查频率、I/O 限流、`cksumvfs` 开销与切换临界区预算均标注 `[TO_VALIDATE]`。

## 2. `TieredPhysicalIntegrityProbeContract`
1. **启动与周期探测**：`STARTUP_QUICK_CHECK` 挂载前执行结构快速校验并核验页级校验和（`reserve_bytes == 8`）；`PERIODIC_DEEP_INTEGRITY_CHECK [TO_VALIDATE]` 在限流只读快照连接上执行全量深度完整性校验。
2. **外部内容词法索引跨表校验**：`LEXICAL_INDEX_INTEGRITY_CHECK` MUST 对外部规范主表执行倒排索引跨表完整性校验以捕获索引损坏。
3. **页校验 VFS 配置**：`PAGE_CHECKSUM_VFS_PROFILE` 将 `SQLITE_IOERR_DATA` 视为确定性物理损坏，严禁重试掩盖；CPU/IO/空间开销标 `[TO_VALIDATE]`（`I-22`）。

## 3. `StorageQuarantineAndBackupFirewallState`
1. **派生隔离 vs 规范熔断**：严格区分 `CORRUPT_DERIVED_INDEX_QUARANTINED`（规范库继续读写，受损索引摘除 Recall）与 `CORRUPT_CANONICAL_STORE_HALTED`（关闭写连接，仅 `SQLITE_OPEN_READONLY` 只读取证）。
2. **防备份投毒防火墙**：任一非 `HEALTHY` 态强制 `backup_creation_allowed: false` 且 `backup_retention_eviction_frozen: true`，保护历史干净备份不被覆盖。
3. **持久化 Sidecar 与 6 项清标证明**：隔离态原子落盘至 `quarantine_state.json`，重启不自动清标；退出必须备齐 6 项 `clearance_gate_proof`（含 `salvage_recover_not_used_directly: true` 禁止 `.recover` 残骸直上，并对齐 D `ForgetFence` 与 I `PermissionEpoch`，`I-14`、`I-20`）。

## 4. `ConcurrentFenceSafeShadowRebuildContract`
1. **世代影子表**：禁止在线就地词法索引 `'rebuild'`；新建 `<index_id>_shadow_g<gen>` 从只读快照 `snapshot_base_cursor` 灌入全量基线。
2. **连续回放与围栏复核**：按连续 `CanonicalCommitCursor` 幂等回放增量（`I-16`），批次及切换前向 D 复核 `ForgetFenceCursor`（`fence_generation` + `target_set_digest`），严禁复活已遗忘记忆（`I-05`、`I-20`）。
3. **验证后原子切换**：通过 `LEXICAL_INDEX_INTEGRITY_CHECK` 后，在 `cutover_lock_hold_budget_ms [TO_VALIDATE]` 临界区内原子切换活动路由指针并推进 `IndexWatermark`。

## 5. Fail-Closed 规范错误码
- `ERR_STORAGE_PAGE_CHECKSUM_MISMATCH`：`cksumvfs` 返 `SQLITE_IOERR_DATA` -> `CORRUPT_CANONICAL_STORE_HALTED`，阻断写与新备份。
- `ERR_STORAGE_CANONICAL_INTEGRITY_FAILED`：启动或周期完整性探测非 `ok` -> `CORRUPT_CANONICAL_STORE_HALTED`，禁 `.recover` 直上。
- `ERR_STORAGE_FTS5_VTAB_CORRUPT`：查询或 `rank=1` 返 `SQLITE_CORRUPT_VTAB` -> `CORRUPT_DERIVED_INDEX_QUARANTINED`。
- `ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED`：隔离态尝试新建备份或淘汰旧干净备份 -> fail-closed 拒绝。
- `ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE`：切换临界区检测到 D `ForgetFence` 推进 -> 中止切换，重跑围栏过滤。
- `ERR_STORAGE_SHADOW_REBUILD_INTEGRITY_FAILED`：影子表 `rank=1` 失败或存在游标缺口 -> 丢弃影子表，禁推水位。
- `ERR_STORAGE_QUARANTINE_CLEARANCE_UNVERIFIED`：缺失 6 项 `clearance_gate_proof` 或使用 `.recover` 残骸 -> 拒绝回正 `HEALTHY`。

## 6. 验证门禁
- `GATE-SR24-05-01`：`cksumvfs` 冷页 1-bit 翻转 -> 必返 `ERR_STORAGE_PAGE_CHECKSUM_MISMATCH` 并持久化 sidecar 隔离。
- `GATE-SR24-05-02`：防备份投毒门禁（100% 新备份返 `ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED`，历史干净备份零覆盖）。
- `GATE-SR24-05-03`：外部内容词法索引跨表脱节局部隔离（Recall 零幽灵命中，规范主库不中断）。
- `GATE-SR24-05-04`：并发影子重建期间插入 `ForgetOperation`（已遗忘命中为 `0`，触发 `ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE` 自动重过滤）。
- `GATE-SR24-05-05`：重启防自动清标与 `.recover` 阻断（必返 `ERR_STORAGE_QUARANTINE_CLEARANCE_UNVERIFIED`）。
- `GATE-SR24-05-06`：双语镜像一致与 `[TO_VALIDATE]` 预算标注核验（守 `I-22`/`I-23`/`I-24`）。
