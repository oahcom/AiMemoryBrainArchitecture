---
document_metadata:
  steward: "Owner G (Storage / Context) / Owner D (Memory Brain) / Owner A (Architecture Governance)"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md 的中文镜像（对应 Issue #3442 / SR18-04）。"
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Storage consistency: SQLiteDurabilityProfile-V1, fsync EIO zero-retry quarantine, WAL bound, and 6-point power-loss recovery contract"
    canonical_scope_id: "storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract"
    canonical_scope_keywords:
      - sqlite-durability-profile-v1
      - fsync-eio-quarantine
      - wal-checkpoint-bound
      - power-loss-fault-injection
      - f8-physical-consistency
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md"
    en: "docs/en/10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md"
    zh-CN: null
---
# SQLiteDurabilityProfile-V1、fsync EIO 零重试隔离、WAL 有界与 6 点断电恢复契约（F8 闭环）
- 文档 ID：STR-DURABILITY-V1-001
- 源规范：[规范性原文](../../../10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md)
- 源版本： 87979ccc17ac501cac266c6277030e0996707394
- 对应英文：[SQLiteDurabilityProfile-V1, fsync EIO Zero-Retry Quarantine, WAL Bound, and 6-Point Power-Loss Recovery Contract (F8 Closure)](../../en/10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md)
- 关联 Issue：`#3442`（`SR18-04`；与 `#3373` 及 `#3375` 严格正交）
- 验证基线提交：`origin/release/2026-12-10`（`f57ed70c859b0d061adc09b797e630a065c19847`）
- 关联不变量：`I-01`、`I-20`、`I-22`（`hardware_barrier_attestation_ref`）、`I-23`/`I-24`（维持 24 条不变量上限，严禁新增顶层不变量）。
## 1. 冻结配置 `SQLiteDurabilityProfile-V1`
| 层级 / 平台 | 强制配置与屏障 | 规范目标 |
|---|---|---|
| SQLite 核心 PRAGMA（启动时 MUST 强制生效） | `journal_mode = WAL`、`synchronous = FULL` | 确保提交帧在返回 ACK 前物理落盘。 |
| macOS / Darwin | `fullfsync = ON`、`checkpoint_fullfsync = ON`（`F_FULLFSYNC`） | 防止易失磁盘写缓存掉电丢失。 |
| POSIX（Linux / BSD） | 文件新建或原子重命名后强制父目录 `fsync()` | 确保断电后目录项持久可见。 |
| Windows | `FlushFileBuffers` 屏障路径 | 强制提交与检查点刷盘至物理介质。 |
| 硬件屏障证明（`I-22`） | 每部署档案必填 `hardware_barrier_attestation_ref` | 将运行时配置绑定至经核验的硬件写屏障能力。 |
## 2. `fsync` `EIO` 零重试隔离协议（`QUARANTINED_FSYNC_EIO`）
1. **立即隔离**：任一 `fsync`、`fdatasync`、`F_FULLFSYNC` 或 `FlushFileBuffers` 返回 `EIO`（或等价 `SQLITE_IOERR_FSYNC`）时，MUST 立即转入 `QUARANTINED_FSYNC_EIO` 并执行 `HALT_AND_QUARANTINE`。
2. **双零红线**：MUST 执行**零 `fsync()` 重试**（避免 Linux 清脏页缓存导致虚假成功），且 MUST NOT **自动截断或删除 WAL 文件**。
3. **恢复边界**：仅允许经离线取证恢复或从经校验的干净快照完整重建后解除隔离。
## 3. WAL Checkpoint 有界升级阶梯与 `SR18-01` 分层对齐
- 硬参数：`wal_autocheckpoint = 1000`（页）、`wal_soft_limit_mb = 64`、`wal_hard_limit_mb = 256`、非交互式/批量读快照硬驱逐上限 `max_read_snapshot_age_ms = 30_000`（与 `SR18-01` 交互式读快照上限 `max_read_snapshot_ms <= 2 * B_read_p99` 分层生效、零冲突）。
- 升级阶梯：`PASSIVE` -> 触及 `64 MiB` 升至 `FULL` -> 驱逐超龄批量读快照并执行 `RESTART` -> 触及 `256 MiB` 执行 `TRUNCATE` -> 仍无法回收时 MUST Fail-Closed 返回 `ERR_WAL_BOUND_EXCEEDED`，拒绝普通新写入并保留只读取证诊断。
## 4. 6 点断电故障注入矩阵（`FI-01..FI-06`）
| 切点 ID | 断电注入点 | 重启恢复必达不变量 |
|---|---|---|
| `FI-01` | WAL 帧写入中途 | `PRAGMA integrity_check == ok`；未提交事务干净回滚。 |
| `FI-02` | WAL commit 帧写入后、WAL `fsync` 完成前 | `PRAGMA integrity_check == ok`；零静默损坏。 |
| `FI-03` | WAL `fsync` 完成后、返回调用方 ACK 前 | `PRAGMA integrity_check == ok`；已提交事务（含 `I-20` Forget）持久保留。 |
| `FI-04` | Checkpoint 回写主库页中途 | `PRAGMA integrity_check == ok`；可恢复 WAL 重放且无撕裂页。 |
| `FI-05` | Checkpoint 完成回写、主库 `fsync` 完成前 | `PRAGMA integrity_check == ok`；主库落盘前 WAL 维持权威。 |
| `FI-06` | WAL 截断/重置与新提交交错点（含已确认 Forget） | `PRAGMA integrity_check == ok`；零损坏且已 ACK 的 `I-20` Forget 回滚率为 `0%`。 |
## 5. 可证伪验收门禁（`GATE-SR-DUR-01..06`）
- `GATE-SR-DUR-01`：启动自检缺失任一 `SQLiteDurabilityProfile-V1` PRAGMA、OS 屏障或 `hardware_barrier_attestation_ref` 时拒绝启动。
- `GATE-SR-DUR-02`：注入 `fsync` `EIO` 后 `100%` 进入 `QUARANTINED_FSYNC_EIO`、重试次数 `0`、WAL 零截断。
- `GATE-SR-DUR-03`：长批量读快照在 `30_000 ms` 触发驱逐，WAL 峰值严格 `<= 256 MiB` 或稳定返回 `ERR_WAL_BOUND_EXCEEDED`。
- `GATE-SR-DUR-04`：`FI-01..FI-06` 模拟通过率 `100%`，零数据库损坏。
- `GATE-SR-DUR-05`：`FI-01..FI-06` 叠加 `I-20` Forget 矩阵，已 ACK Forget 恢复回滚率为 `0%`。
- `GATE-SR-DUR-06`：EN/ZH 镜像条款与门禁 ID `100%` 对齐（`I-23`/`I-24`）。
## 6. 一手参考依据
- SQLite（`pragma.html`、`atomiccommit.html`、`wal.html`、`sqlite3_wal_checkpoint_v2`、`howtocorrupt.html`、`rescode.html`）；Pillai et al.（USENIX OSDI '14）；Rebello et al.（USENIX ATC '20）；PostgreSQL Wiki（*Fsync Errors*）；Microsoft Docs（`FlushFileBuffers`）。
