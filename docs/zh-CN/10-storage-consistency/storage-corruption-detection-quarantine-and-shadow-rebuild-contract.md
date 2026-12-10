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
      last_verification_note: "Issue #3741 的 Draft/Candidate 阶段 1 中文镜像规范；Owner 验收与可执行验证仍待完成。"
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
    canonical_status: Candidate
    canonical_scope: "Normative design contract for storage engine physical corruption detection, read-only quarantine, backup-poisoning firewall, and concurrent Fence-safe shadow rebuild (Issue #3741 / Wave SR24-05)"
    canonical_scope_id: "storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild"
    canonical_scope_keywords:
      - corruption-detection
      - cksumvfs
      - read-only-quarantine
      - backup-firewall
      - fts5-shadow-rebuild
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md"
    en: "docs/en/10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md"
    zh-CN: null
---

# 存储引擎物理损坏探测、只读隔离与并发外部内容索引影子重建契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构契约；合入并通过 Owner G、D、F、I、A 验收前非最终 SSOT）
- 源规范：[规范性原文](../../../10-storage-consistency/storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md)
- 源版本：aabcf338122ad4fe56f1b7c6eb7c2242d033bfe2
- 追踪 Issue：`#3741`（`Wave SR24-05`，Owner G；会签 D / F / I / A）
- 阶段 1 零碰撞边界：仅新增本独立契约及其 EN/ZH-CN 双语镜像；阶段 2 对 `10-storage-consistency/storage-physical-consistency-contract.md` 与 `03-memory-brain/canonical-memory-store.md` 的最小交叉引用更新滞后至后续小 PR 完成。与 `SR18-04`（`#3442`）、`SR19-06`（`#3460`）、`SR21-06`（`#3519`）、`SR23-01`（`#3600`）正交无重叠。严禁修改 `crates/**`、`scripts/**`、`00-governance/**` 或 `14-ai-development/work-items/INDEX.md`。

## 1. 目标、不变量与外部权威标准

本规范通过定义以下三大机制，收口 `EVIDENCE_REQUIRED / FAIL` 与 `TO_VALIDATE` 物理损坏、备份投毒及外部内容 FTS5 重建空白：（a）`TieredPhysicalIntegrityProbeContract`（`quick_check`、`integrity_check`、`cksumvfs`、FTS5 `rank=1`）；（b）`StorageQuarantineAndBackupFirewallState`；以及（c）`ConcurrentFenceSafeShadowRebuildContract`。

- **强制执行的不变量：**
  - `I-05`：当 FTS5 跨表不变量失败时，派生外部内容索引 MUST NOT 返回陈旧、孤儿或已删除条目。
  - `I-14`：物理损坏 MUST NOT 被静默转换为空库、虚假回滚或未经核验的 `.recover` 恢复。
  - `I-16`：增量影子重建重放 MUST 沿连续 `CanonicalCommitCursor` 边界保持幂等。
  - `I-20`：影子重建与隔离清标 MUST 校验 Owner D `ForgetFence`，严禁复活已遗忘记忆。
  - `I-22`：所有未校准的探测周期、I/O 预算与切换锁预算 MUST 标注 `[TO_VALIDATE]`。
  - `I-23` / `I-24`：双语镜像与规范标识符 MUST 保持 1:1:1 同步。

- **外部权威参考：**
  - SQLite：[How To Corrupt An SQLite Database File](https://www.sqlite.org/howtocorrupt.html)、[Pragma Statements](https://www.sqlite.org/pragma.html)、[The Checksum VFS Shim (`cksumvfs`)](https://www.sqlite.org/cksumvfs.html)、[FTS5 Extension §6.7](https://sqlite.org/fts5.html)、[Result Codes](https://www.sqlite.org/rescode.html)、[Recovering Data From A Corrupt SQLite Database](https://www.sqlite.org/recovery.html)。
  - Bairavasundaram et al. (USENIX FAST '08)：[An Analysis of Data Corruption in the Storage Stack](https://www.usenix.org/conference/fast-08/analysis-data-corruption-storage-stack)。

## 2. `TieredPhysicalIntegrityProbeContract`

1. **启动探测（`STARTUP_QUICK_CHECK`）**：挂载读写服务前，存储引擎 MUST 执行 `PRAGMA quick_check(1)` 并校验 `cksumvfs` 激活态（`reserve_bytes == 8`）。任何非 `ok` 结果或未激活态 MUST fail-closed 阻断。
2. **周期深度探测（`PERIODIC_DEEP_INTEGRITY_CHECK [TO_VALIDATE]`）**：在只读快照连接上按 `[TO_VALIDATE]` I/O 与周期预算限流，引擎 MUST 执行全量 `PRAGMA integrity_check` 以捕获跨页索引/表失配。
3. **外部内容 FTS5 探测（`FTS5_VTAB_INTEGRITY_CHECK`）**：对外部内容（`content=`）FTS5 表，引擎 MUST 执行 `INSERT INTO <ft>(<ft>, rank) VALUES('integrity-check', 1)` 逐条核对规范表一致性，将 `SQLITE_CORRUPT_VTAB`（`267`）或 `SQLITE_CORRUPT_INDEX`（`779`）判定为确定性损坏。
4. **页校验和 VFS（`PAGE_CHECKSUM_VFS_PROFILE`）**：`cksumvfs` 读页返回 `SQLITE_IOERR_DATA` MUST 归类为确定性物理损坏（`ERR_STORAGE_PAGE_CHECKSUM_MISMATCH`），且 MUST NOT 通过重试掩盖。CPU、I/O 与每页 8 字节空间开销保持 `[TO_VALIDATE]`（`I-22`）。

## 3. `StorageQuarantineAndBackupFirewallState`

1. **故障域隔离**：
   - `CORRUPT_DERIVED_INDEX_QUARANTINED`：派生索引损坏（`SQLITE_CORRUPT_VTAB`）MUST 立即将受损索引摘除 Recall，同时保持健康规范主库正常运行。
   - `CORRUPT_CANONICAL_STORE_HALTED`：规范主库损坏 MUST 立即关闭所有读写连接，仅允许 `SQLITE_OPEN_READONLY` 只读取证。
2. **防备份投毒防火墙**：处于任何非 `HEALTHY` 状态时，引擎 MUST 强制 `backup_creation_allowed: false` 且 `backup_retention_eviction_frozen: true`（`ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED`），确保损坏页永不覆盖历史干净备份。
3. **持久化 sidecar 与 6 项清标证明**：隔离态 MUST 原子落盘至独立 sidecar（`quarantine_state.json`），且重启后 MUST NOT 自动清标。回正 `HEALTHY` MUST 核验全部 6 项 `clearance_gate_proof`，包括 `salvage_recover_not_used_directly: true`（`.recover` 残骸 MUST NOT 直接晋升 `HEALTHY`，以防 freelist 复活已删数据）及 Owner D `ForgetFence` 与 Owner I `PermissionEpoch` 对齐（`I-14`、`I-20`）。

## 4. `ConcurrentFenceSafeShadowRebuildContract`

1. **禁止在线就地 FTS5 重建**：在线就地 FTS5 `'rebuild'` MUST NOT 在现役服务表上执行。
2. **世代影子构建与 Fence 校验重放**：构建器 MUST 新建 `<index_id>_shadow_g<gen>`，从 `snapshot_base_cursor` 只读快照灌入基线，并沿连续 `CanonicalCommitCursor` 幂等回放增量（`I-16`）。每批次及切换前，构建器 MUST 向 Owner D 校验 `ForgetFenceCursor`（`fence_generation`、`target_set_digest`）；若 `ForgetFence` 推进，切换 MUST 中止（`ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE`）并重跑过滤（`I-05`、`I-20`）。
3. **原子切换**：切换前影子表 MUST 通过 `FTS5 integrity-check (rank=1)`。活动路由指针切换与 `IndexWatermark` 推进 MUST 在有界临界区（`cutover_lock_hold_budget_ms [TO_VALIDATE]`）内原子完成。

## 5. Fail-Closed 错误码与可证伪验收门禁

| 错误码 | 触发条件 | 强制处置 |
| --- | --- | --- |
| `ERR_STORAGE_PAGE_CHECKSUM_MISMATCH` | `cksumvfs` 读页返 `SQLITE_IOERR_DATA` | 切入 `CORRUPT_CANONICAL_STORE_HALTED`；阻断写与备份 |
| `ERR_STORAGE_CANONICAL_INTEGRITY_FAILED` | 启动或周期完整性探测返回非 `ok` | 切入 `CORRUPT_CANONICAL_STORE_HALTED`；禁直接 `.recover` |
| `ERR_STORAGE_FTS5_VTAB_CORRUPT` | 查询或 `rank=1` 校验返 `SQLITE_CORRUPT_VTAB` | 切入 `CORRUPT_DERIVED_INDEX_QUARANTINED`；摘除 Recall |
| `ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED` | 隔离态下尝试新建备份或淘汰干净旧备份 | Fail-closed 拒绝；保护历史干净基线 |
| `ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE` | 影子切换窗口内 Owner D `ForgetFence` 推进 | 中止切换；重跑 Fence 过滤后再试 |
| `ERR_STORAGE_SHADOW_REBUILD_INTEGRITY_FAILED` | 影子表 `rank=1` 失败或存在游标缺口 | 丢弃影子表；严禁推进 `IndexWatermark` |
| `ERR_STORAGE_QUARANTINE_CLEARANCE_UNVERIFIED` | 缺失 6 项 `clearance_gate_proof` 任一项或直接用 `.recover` | 拒绝回正 `HEALTHY`；触发高优审计告警 |

- `GATE-SR24-05-01`：`cksumvfs` 冷页 1-bit 翻转注入 MUST 在首次读/巡检返回 `ERR_STORAGE_PAGE_CHECKSUM_MISMATCH` 并持久化 `quarantine_state.json`。
- `GATE-SR24-05-02`：防备份投毒防火墙门禁 MUST 100% 拒绝隔离态新建备份（`ERR_STORAGE_BACKUP_BLOCKED_QUARANTINED`）并冻结干净备份淘汰。
- `GATE-SR24-05-03`：外部内容 FTS5 `rank=1` 脱节门禁 MUST 局部隔离派生索引，Recall 零幽灵命中且规范主库写不中断。
- `GATE-SR24-05-04`：并发影子重建期间注入 `ForgetOperation` MUST 触发 `ERR_STORAGE_SHADOW_REBUILD_FENCE_STALE` 且切换后已遗忘命中为 `0`。
- `GATE-SR24-05-05`：重启防自清与 `.recover` 阻断门禁 MUST 拒绝未验证恢复（`ERR_STORAGE_QUARANTINE_CLEARANCE_UNVERIFIED`）。
- `GATE-SR24-05-06`：双语 EN/ZH-CN 镜像对等与 `[TO_VALIDATE]` 预算标注一致性校验（`I-22`/`I-23`/`I-24`）。
