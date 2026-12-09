---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3225"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "SQLite Schema 显式版本演进与防自愈 Fail-Closed 迁移契约中文镜像（#3225）。"
    usage_status: Active
    modification_status: Pending-Reapproval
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
    source: "10-storage-consistency/sqlite-schema-versioning-and-fail-closed-migration-contract.md"
    en: "docs/en/10-storage-consistency/sqlite-schema-versioning-and-fail-closed-migration-contract.md"
    zh-CN: null
---
# SQLite Schema 显式版本演进与防自愈 Fail-Closed 迁移契约

- 源规范：[规范性原文](../../../10-storage-consistency/sqlite-schema-versioning-and-fail-closed-migration-contract.md)
- 源版本：3a9961d22e4aa38464f07deb0c429aa88c7dac54
- 英文镜像：[SQLite Schema Versioning and Fail-Closed Migration Contract](../../en/10-storage-consistency/sqlite-schema-versioning-and-fail-closed-migration-contract.md)

**权威与范围：** 本纯架构规范性契约位于 `10-storage-consistency/`，关闭 Issue #3225（替代已关闭旧单 #3133），严格锚定基线 `origin/release/2026-12-09`（`9d81638ecac5920e8da727368d603fe0273b8f14`）。与 A1（#3220）密码学签名边界保持正交：Schema Manifest SHA-256 指纹仅校验结构完整性，MUST NEVER 替代密码学签名。Rust 实现归属外部仓（`rust-impl-out-of-scope`）。

## 1. 规范 Schema Manifest、指纹与九逻辑入口物理映射矩阵

1. **规范化 JSON Schema 清单与 SHA-256 指纹：** 针对每个 SQLite 数据库文件（要求 SQLite 运行时版本 `>= 3.35.0`），Schema 清单查询 `sqlite_schema`（`sqlite_master`）中 `type IN ('table','index','trigger','view')`、`sql IS NOT NULL` 且 `substr(name, 1, 7) <> 'sqlite_'` 的显式结构对象（排除内部表与自动索引），将 `sql` 中未加引号的连续 ASCII 空白归一化为单个空格并去除首尾空白（保留引号内标识符与字面量），结合按 `(cid, name)` 排序的 `PRAGMA table_xinfo(tbl)` 列元数据，按 `(type, name)` 字典序排列后序列化为 RFC 8785（JCS）键排序规范化 JSON，并计算 64 位小写十六进制 SHA-256 摘要（`sha256_canonical_sqlite_master`）。各 `user_version` 冻结固定规范化 DDL 形态；结构指纹仅用于校验结构完整性，绝不可替代 A1 密码学签名。
2. **`restore_anchor_binding` 唯一物理归属：** 由 `init_restore_anchor_schema`（`crates/memory-storage-sqlite/src/restore_gate.rs:343-356, 499, 741`）初始化的 `restore_anchor_binding` 唯一物理归属于主存储库 `MemoryStorage`（`brain.sqlite`），非独立第 10 物理库（恢复 Staging 副本仅临时存在；`lib.rs:2186` 的 `rollback_probe` 仅属单测夹具）。
3. **九逻辑入口 × Phase 1 `brain.sqlite` 布局矩阵（`target_version = 1`）：** 锚定 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` 与 V3 OD-01，Phase 1 将逻辑入口 #1–#8 合库至 `brain.sqlite`，#9 独立部署于 `vector_shard.sqlite`：

| # | 逻辑 SQLite 入口与基线锚点（`9d81638ec`） | 必需表清单 | Phase 1 物理文件 | Schema Manifest ID | `PRAGMA user_version` |
|---|---|---|---|---|---|
| 1 | `SqliteMemoryStorage`（`memory-storage-sqlite/src/lib.rs:87`, `restore_gate.rs:343-356`） | `memories`, `versions`, `version_content_trust`, `publication_preparations`, `idempotency`, `commit_log`, `canonical_forget_fences`, `canonical_authority_watermarks`, `canonical_commit_authority`, `authoritative_canonical_fences`, `fts5_documents`, `memories_fts`, `fts5_index_watermarks`, `fts5_partition_authority`, `forget_cleanup_tasks`, `memory_transport_identities`, `memory_authorization_epochs`, `memory_authorization_grants`, `memory_forget_nonces`, `restore_anchor_binding` | `brain.sqlite`（D1+D2+D4） | `manifest.brain.v1` | 共享 `user_version = 1` |
| 2 | `SqliteEventStore`（`memory-event-store-sqlite/src/lib.rs:211`） | `accepted_events`, `event_payloads`, `compile_outbox` | `brain.sqlite`（D4；Phase 2+ `events.sqlite`） | `manifest.brain.v1`（或 `manifest.event_store.v1`） | 共享 `1`（独立 `1`） |
| 3 | `AuthoritativeForgetFence`（`memory-event-store-sqlite/src/authoritative_fence.rs:105, 157`） | `authoritative_forget_projections`, `authoritative_target_fences` | `brain.sqlite`（D4；独立 `authoritative_fence.sqlite`） | `manifest.brain.v1`（或 `manifest.authoritative_fence.v1`） | 共享 `1`（独立 `1`） |
| 4 | `SqliteAdmissionLedger`（`memory-event-store-sqlite/src/admission_ledger.rs:51`, `admission_schema.rs:27-91`） | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations` | `brain.sqlite`（D4；独立 `admission_ledger.sqlite`） | `manifest.brain.v1`（或 `manifest.admission_ledger.v1`） | 共享 `1`（独立 `1`） |
| 5 | `ForgetFence`（`memory-event-store-sqlite/src/forget_fence.rs:120`） | `forget_fence`, `fence_meta` | `brain.sqlite`（D4；独立 `forget_fence.sqlite`） | `manifest.brain.v1`（或 `manifest.forget_fence.v1`） | 共享 `1`（独立 `1`） |
| 6 | `SqliteConflictStore`（`memory-storage-sqlite/src/conflict_store.rs:72`） | `conflict_sets`, `typed_supersedes` | `brain.sqlite`（D1；独立 `conflict_store.sqlite`） | `manifest.brain.v1`（或 `manifest.conflict_store.v1`） | 共享 `1`（独立 `1`） |
| 7 | `SqliteContextVersionStore`（`memory-storage-sqlite/src/context_version_store.rs:199`） | `context_versions`, `context_forget_fences` | `brain.sqlite`（D1；独立 `context_version_store.sqlite`） | `manifest.brain.v1`（或 `manifest.context_version_store.v1`） | 共享 `1`（独立 `1`） |
| 8 | `CasRecoveryCoordinator`（`memory-storage-sqlite/src/recovery_cas.rs:307-318, 322, 356, 485-494`） | `cas_operation_ledger` | `brain.sqlite`（Phase 1 MUST NOT 拆分；经 `record_sc_operation_in_tx` 共享 `SqliteUnitOfWork`） | `manifest.brain.v1` | 共享 `user_version = 1` |
| 9 | `SqliteVectorIndex`（`memory-storage-sqlite/src/vector_index.rs:200`） | `vector_documents`, `vector_watermarks` | 独立 `vector_shard.sqlite`（D3） | `manifest.vector_index.v1` | 独立 `user_version = 1` |

## 2. 确定性启动门控、先门控后 DDL 与 V0 静态白名单

**`RestoreFenced` 准入状态：** `RestoreFenced` 是数据库或迁移范围在其 Schema、V0 白名单、完整性或恢复结果缺失、无效或未经验证时采用的 Fail-Closed 准入状态。该状态生效期间，受影响范围 MUST NOT 提供受保护的读写、发布数据或激活 Restore。它属于准入/围栏状态，不是 `PRAGMA user_version` 值，也不是 `.migration_state.json` 阶段。MUST NOT 通过自动 Schema 修复清除此状态；解除围栏必须经过单独授权的恢复决策，并成功验证适用的 Schema Manifest 与数据库完整性。本契约不将解除围栏的权限转移给 Storage 执行方。 `RestoreFenced` 也必须在离线防回滚/持久性契约进入 `QUARANTINE_FAIL_STOP` 时同时断言；只有依该契约经 Owner D / Owner I 权威指导恢复并清除该终态后，方可解除此准入围栏。

**SQLite 外键强制执行与校验（强制）：** 每个 SQLite 连接（包括迁移连接与运行时连接）在打开后、执行任何事务或语句前 MUST 执行并验证 `PRAGMA foreign_keys = ON`；连接池对每个新建/复用连接均 MUST 强制执行。每个 Schema 迁移步骤在提交该步骤前 MUST 运行 `PRAGMA foreign_key_check` 并要求返回零条违规；迁移后验证阶段、`MigrationCommitted` 或激活前 MUST 再次执行该检查。若表重建需要延迟约束检查，延迟检查不得豁免此要求：COMMIT 前 `PRAGMA foreign_key_check` MUST 返回零条违规，且 `PRAGMA foreign_keys = ON` 必须持续生效。任何外键违规或无法确认外键强制执行，均 MUST Fail-Closed 中止并回滚迁移，保持 `RestoreFenced` / 未激活状态，禁止受保护读写及恢复激活；不得自动修复或解除围栏。

1. **启动门控优先级（`target_version = 1`）：**
   - **优先级 1（未来版本拒绝）：** `user_version > target_version` -> MUST 立即 Fail-Closed 拒绝打开。
   - **优先级 2（全新空库初始化）：** `user_version == 0` 且 `sqlite_master` 业务表数量 `== 0` -> 先通过空库门控，再执行初始化 DDL 并写入 `PRAGMA user_version = 1`。
   - **优先级 3（V0 存量库受控准入）：** `user_version == 0` 且业务表数量 `> 0` -> MUST NOT 盲目执行 `CREATE TABLE IF NOT EXISTS`。仅当全库 `sqlite_master` Canonical JSON SHA-256 精确命中静态 V0 白名单条目时方可进入受控 V0->V1 迁移；任何部分迁移残留、未知表/列/索引或结构损坏 MUST Fail-Closed。
2. **九逻辑入口“先门控后 DDL”强顺序：** 全部 9 个逻辑入口在执行任何 `CREATE`/`DROP`/`ALTER` DDL 前 MUST 先通过 `PRAGMA user_version` 与 Canonical Manifest SHA-256 校验；显式禁止 `crates/memory-event-store-sqlite/src/authoritative_fence.rs:105-150` 与 `crates/memory-event-store-sqlite/src/forget_fence.rs:66-79` 打开即自动执行 DDL 的绕过路径。
3. **防自愈 Fail-Closed 规则：** 已初始化库（`user_version == target_version`）若缺失必需表、Canonical Manifest SHA-256 失配或结构损坏，MUST 立即 Fail-Closed 报错；严禁静默自愈重建（MUST NOT）。
4. **V0 静态白名单治理与 7 类条目矩阵：** 唯一仓内 JSON 目标交付路径冻结为 `10-storage-consistency/sqlite-v0-v1-schema-fingerprint-whitelist.json`（独立 `.json` 文件落盘受独立治理 PR 的 `scripts/ci/check_repository_hygiene.py` 白名单准入约束；运行期动态放行、环境变量覆盖或手工注入均 MUST NOT）。所有条目均由锁定基线 `9d81638ecac5920e8da727368d603fe0273b8f14` DDL 确定性生成且登记后不可篡改：

| # | `source_db_id` | `user_version` | 基线 DDL 锚点（`9d81638ec`） | 精确表集合 | 指纹字段 |
|---|---|---|---|---|---|
| 1 | `legacy.event_store.v0` | `0` | `SqliteEventStore`（`memory-event-store-sqlite/src/lib.rs:258-303`） | `accepted_events`, `event_payloads`, `compile_outbox`（3） | `sha256_canonical_sqlite_master` |
| 2 | `legacy.admission_ledger.v0` | `0` | `SqliteAdmissionLedger`（`memory-event-store-sqlite/src/admission_schema.rs:27-91`） | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations`（8） | `sha256_canonical_sqlite_master` |
| 3 | `legacy.authoritative_forget_fence.v0` | `0` | `AuthoritativeForgetFence`（`memory-event-store-sqlite/src/authoritative_fence.rs:100-134`） | `authoritative_forget_projections`, `authoritative_target_fences`（2） | `sha256_canonical_sqlite_master` |
| 4 | `legacy.forget_fence.v0` | `0` | `ForgetFence`（`memory-event-store-sqlite/src/forget_fence.rs:50-116`） | `forget_fence`, `fence_meta`（2） | `sha256_canonical_sqlite_master` |
| 5 | `legacy.conflict_store.v0` | `0` | `SqliteConflictStore`（`memory-storage-sqlite/src/conflict_store.rs:98-128`） | `conflict_sets`, `typed_supersedes`（2） | `sha256_canonical_sqlite_master` |
| 6 | `legacy.context_version_store.v0` | `0` | `SqliteContextVersionStore`（`memory-storage-sqlite/src/context_version_store.rs:224-246`） | `context_versions`, `context_forget_fences`（2） | `sha256_canonical_sqlite_master` |
| 7 | `legacy.brain_colocated.v0` | `0` | 已共置历史 `brain.sqlite`（全库合并 `sqlite_master`） | 主存储 + 已共置历史表集 | `sha256_canonical_sqlite_master` |

5. **不可替代与两阶段校验：** `legacy.brain_colocated.v0` 与 6 类单源库 ID（`#1`–`#6`）MUST NEVER 互相替代。搬迁任一历史独立库前，各源库 MUST 逐一通过 V0 静态白名单验真与 `PRAGMA integrity_check`（失配立即 Fail-Closed 并保持 `RestoreFenced`）；全部 19 表合库完成后，目标 `brain.sqlite` MUST 通过组合 `manifest.brain.v1` 校验方可提交 `MigrationCommitted`。

## 3. 跨文件迁移协同日志、WAL 快照一致性与 6 类 19 表合库

1. **WAL 快照一致性（禁止裸拷贝 sidecar）：** 预迁移快照 MUST 在独占写静默下通过 `wal_checkpoint(TRUNCATE)`（校验 `busy == 0` 且剩余 WAL 帧归零）或 SQLite Online Backup API（`sqlite3_backup`）生成自包含单文件。裸拷贝 `-wal`/`-shm` sidecar 均 MUST NOT。SHA-256 摘要仅对静默单文件/在线备份产物计算；回滚后 MUST 复验 `PRAGMA integrity_check` 与 SHA-256。
2. **原子协同日志（`<db_dir>/.migration_state.json`）：** 经跨平台持久化原子重命名契约（`write-temp` -> 文件刷盘 `fsync`/`F_FULLFSYNC`/`FlushFileBuffers` -> 原子 `rename`/`MoveFileExW(WRITE_THROUGH)` -> 父目录项同步 `fsync(dir_fd)`/`F_FULLFSYNC`；无法保证持久性时 Fail-Closed 中止）持久化状态机 `MigrationPrepared -> MigrationSnapshotsVerified -> MigrationCommitted / MigrationRolledBack`，记录各库快照路径、快照 SHA-256、目标 `user_version` 与提交状态。重启若检测到未终结 `.migration_state.json`，MUST 逐库核对 `PRAGMA user_version` 与 SHA-256；`MigrationCommitted` 达成前的任何半程崩溃 MUST 基于已校验快照原子回滚至 `MigrationRolledBack`，MUST NOT 静默覆盖已提交库或忽略失配。
3. **同物理文件免重复搬迁判定：** 跨文件搬迁前先比对源库与 `brain.sqlite` 的规范化绝对路径及底层 `inode`；指向同一物理文件时跳过搬迁，仅执行原地 `V0 -> V1` 门控与升级。
4. **锁序与外键拓扑序（`D4 -> D1 -> D2 -> D3 -> D5`）及 19 表映射：** 先 `D4` 后 `D1`，严格遵循外键顺序（`accepted_events` 先于 `event_payloads` 与 `compile_outbox`），完整保留主键、外键、`UNIQUE` 约束及 `sqlite_sequence` `AUTOINCREMENT` 高水位：

| 源库类别 | 存储域 | 迁入表清单（共 19 表） | 关键约束与特殊不变量 |
|---|---|---|---|
| `SqliteEventStore` | `D4` | `accepted_events`, `event_payloads`, `compile_outbox`（3） | PK `event_row`/`outbox_row` `AUTOINCREMENT` + `sqlite_sequence`；`UNIQUE(producer_actor_ref, idempotency_key)`；FK `event_row -> accepted_events(event_row) ON DELETE RESTRICT`。 |
| `SqliteAdmissionLedger` | `D4` | `admission_meta`, `producer_registry`, `producer_work`, `dependency_edges`, `publication_receipts`, `canonical_commits`, `authorization_decisions`, `i_attestations`（8） | `admission_meta` `CHECK(singleton=1)`；`producer_work`/`dependency_edges` `AUTOINCREMENT` + `sqlite_sequence`；完整保留 `UNIQUE` 与签名列。 |
| `AuthoritativeForgetFence` | `D4` | `authoritative_forget_projections`, `authoritative_target_fences`（2） | PK `namespace_key` 与 `(target_kind, target_id)`；保持单调 `d_fence_generation`、`d_commit_cursor`、`i_permission_epoch`。 |
| `ForgetFence`（历史） | `D4` | `forget_fence`, `fence_meta`（2） | `UNIQUE(fence_seq)`、`CHECK(singleton=1)`。本地 `fence_seq`/`next_seq` MUST NEVER 提权或伪装为 D 签发 `d_fence_generation`。 |
| `SqliteConflictStore` | `D1` | `conflict_sets`, `typed_supersedes`（2） | PK `conflict_set_id`、`supersedes_id`；`UNIQUE(predecessor_id, successor_id)`。 |
| `SqliteContextVersionStore` | `D1` | `context_versions`, `context_forget_fences`（2） | `UNIQUE(context_id, sequence)`；PK `(ref_kind, ref_id)`。 |

5. **幂等性、冲突 Fail-Closed 与前后摘要证明：** 任一主键/唯一约束内容冲突、外键断裂、代际/水位/序号倒退、矛盾 Fence 记录或缺失列均 MUST 中止迁移并保持 `RestoreFenced`。推进 `MigrationCommitted` 前，全部 19 表 MUST 通过 100% 迁移前后行数核对、按主键字典序规范化行 SHA-256 比对及 `sqlite_sequence` 高水位一致性校验。

## 4. 可机检负向迁移验证矩阵

| 向量 ID | 输入前提与违规条件 | 预期 Fail-Closed 结果与状态 | 状态 |
|---|---|---|---|
| `MIG-NEG-01` | `user_version == 0` 非空库但结构未命中白名单或含部分迁移残留 | 拒绝打开（`SchemaVersionMismatch` / `WhitelistMiss`）；零 DDL 执行；保持 `RestoreFenced`。 | `NOT RUN` |
| `MIG-NEG-02` | `user_version > 1`（未来 Schema 版本） | 优先级 1 立即 Fail-Closed；零 DDL 或降级。 | `NOT RUN` |
| `MIG-NEG-03` | `user_version == 1` 已初始化库缺失必需表或发生索引漂移 | 防自愈 Fail-Closed（`SchemaIntegrityViolation`）；严禁 `CREATE TABLE IF NOT EXISTS` 自愈。 | `NOT RUN` |
| `MIG-NEG-04` | 6 类独立源库（`legacy.event_store.v0` .. `legacy.context_version_store.v0`）任一 V0 SHA-256 白名单失配 | 迁移前拒绝源库；保持 `RestoreFenced`。 | `NOT RUN` |
| `MIG-NEG-05` | 跨库指纹冒充（以 `legacy.brain_colocated.v0` 替代单源库或反向冒充） | 违反不可替代规则；Fail-Closed；保持 `RestoreFenced`。 | `NOT RUN` |
| `MIG-NEG-06` | `MigrationSnapshotsVerified` 后、`MigrationCommitted` 前崩溃中断 | 重启读取 `.migration_state.json`，基于已校验自包含快照回滚至 `MigrationRolledBack` 并复验 SHA-256 + `integrity_check`。 | `NOT RUN` |
| `MIG-NEG-07` | 合库缺行、按主键排序行摘要失配或 `d_fence_generation`/`sqlite_sequence` 倒退 | 在 `MigrationCommitted` 前中止；保持 `RestoreFenced`；禁止流量激活。 | `NOT RUN` |
| `MIG-NEG-08` | 试图将历史 `ForgetFence.fence_seq`/`next_seq` 提权为 `AuthoritativeForgetFence.d_fence_generation` | 权威越权 Fail-Closed；保持 `RestoreFenced`；禁止激活。 | `NOT RUN` |
