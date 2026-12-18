---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-001：主事务数据库与事务模型

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`、`#3373`、`#3340`；登记表 §6
- **双语对应文档**：[ADR-TEC-001.en.md](./ADR-TEC-001.en.md)（Shape-3 同目录 1:1 双语配对；`document_metadata.bilingual_counterpart` 遵循 GOV-DOC-002 DM-12 保持 `null` 直至设立 `docs/{en,zh-CN}/` 镜像）

## Context

Phase 1 要求零外部运维的本地 ACID 事务；Phase 2 多写者云端部署要求成熟 MVCC 与高可用生态。仅给出“Phase 1 拟用 SQLite、Phase 2+ 候选 PostgreSQL”的高层选型不足以约束跨后端语义等价性：若缺乏统一的事务上下文契约、明确的 `SERIALIZABLE` 冲突重试边界、零丢失在线迁移/回滚门禁以及 SQLite 生产事故硬防线，跨阶段演进与生产运行将面临静默降级、锁升级死锁、WAL 膨胀失控或磁盘耗尽启动死循环风险。

## Decision

Phase 1 本地单节点原型/设计基线拟采用 Storage 候选契约 §2.3 的 `SQLiteDurabilityProfile-V1`（单一 `brain.sqlite` 上的 SQLite WAL、短物理事务及持久化 Intent/Lease 状态机），遵循蓝图与登记表 §6 保持 `CANDIDATE / TO_VALIDATE` 资格，待 Owner 独立评审与原型验证后再行冻结；Phase 2 多后端演进选型（例如 PostgreSQL）同样保持 `CANDIDATE` 开放状态，尚未选定。Turso/libSQL 不作为核心依赖。

在此候选基线之上，本 ADR 提出跨后端统一事务模型、五阶段零丢失在线迁移门禁与四大 SQLite 生产事故硬防线供 Owner 评审冻结。

### 1. 跨后端统一 `TxContext` 契约

所有经由存储端口发起的持久化读写必须携带强类型 `TxContext`（由应用层 Unit of Work 创建并传递，见 `ADR-TEC-009`）：

| 字段 | 类型 / 枚举 | 语义约束 |
| --- | --- | --- |
| `isolation_class` | `SERIALIZABLE_RW \| SNAPSHOT_RO \| SNAPSHOT_RO_DEFERRABLE` | 写事务必须声明 `SERIALIZABLE_RW`；只读事务按一致性需求声明 `SNAPSHOT_RO` 或长报表/导出场景使用的 `SNAPSHOT_RO_DEFERRABLE` |
| `fence_epoch` | `u64`（严格单调递增） | 写入提交前必须在同一物理事务内校验存储侧持久化的当前代际围栏；凡携带过期 `fence_epoch` 的写请求必须原子拒绝，防止双写脑裂 |
| `idempotency_key` | 非空不透明令牌（写事务必填） | 绑定业务写意图，保证在 `40001`/`40P01` 或 `SQLITE_BUSY_SNAPSHOT(517)` 触发有界重试时不会产生重复副作用 |
| `tx_deadline_ms` | `u64`（单调递减剩余预算） | 事务物理执行与重试总耗时不得超过该预算；预算耗尽必须立即中止并回滚，严禁向下游重置或延长超时 |

### 2. 跨后端等价事务语义

| 维度 | SQLite（Phase 1 `CANDIDATE`） | PostgreSQL（Phase 2 `CANDIDATE`） |
| --- | --- | --- |
| 引擎与持久化基线 | 要求 SQLite `>= 3.51.3`（规避 `3.7.0–3.51.2` WAL-reset 缺陷）；强制 `PRAGMA journal_mode = WAL` 与 `PRAGMA synchronous = FULL`；仅限本地块存储，严禁在 NFS/SMB 或共享文件系统挂载 WAL | 托管或高可用 PostgreSQL 实例，`synchronous_commit = on`（或更严格级别） |
| 写事务开启与隔离 | 所有 `SERIALIZABLE_RW` 事务必须显式使用 `BEGIN IMMEDIATE` 获取预留写锁，禁止 `DEFERRED` 隐式读升写；物理事务内严禁等待网络/协调器往返 | 强制 `ISOLATION LEVEL SERIALIZABLE`（SSI）；`SNAPSHOT_RO_DEFERRABLE` 映射为 `READ ONLY DEFERRABLE` |
| 冲突检测与有界重试 | `PRAGMA busy_timeout = 5000`；捕获 `SQLITE_BUSY_SNAPSHOT(517)` 时严禁原地等待或继续写，必须完整 `ROLLBACK` 并携带同一 `idempotency_key` 从 `BEGIN IMMEDIATE` 有界重试 | 捕获 `SQLSTATE 40001`（`serialization_failure`）或 `SQLSTATE 40P01`（`deadlock_detected`）时，必须在 `tx_deadline_ms` 预算内执行完整回滚与带抖动指数退避的有界幂等重试 |
| 单调提交游标 | 在写事务内由权威元数据表单调递增分配逻辑提交游标 | 由逻辑事务序列（权威提交表/单调分配器）维护提交游标，严禁依赖数据库 `SEQUENCE` 的无间隙假设（禁止 gapless `SEQUENCE` 假设） |

### 3. 五阶段零丢失在线迁移与可逆回滚门禁（`G0..G4`）

若 Owner 批准从 Phase 1（SQLite）演进至 Phase 2（如 PostgreSQL），在线迁移必须依次通过以下 5 道可证伪门禁，确保 `RPO = 0`、`RTO <= 30s` 且具备代际围栏保护的可逆回滚路径：

1. **`G0` Preflight（前置核验）**：验证源库 SQLite `>= 3.51.3`、目标库 `SERIALIZABLE` 能力、Schema 版本兼容性、单调提交游标连续性及双端校验和（checksum）工具就绪；任一项未通过即阻断。
2. **`G1` Backfill（一致快照回填）**：在固定快照水位上分批回填历史权威记录与事件信封，逐批核对行数与内容摘要哈希，断言源端与目标端 100% 一致。
3. **`G2` Catch-up & Shadow Read（增量追平与影子读）**：启动增量变更流追平并开启只读影子流量比对；要求复制延迟 `lag <= 1s` 连续稳定 `24h` 且影子读零语义差异，方可进入切流审批。
4. **`G3` Fenced Cutover（围栏切流）**：短暂排空旧主写者，将权威围栏单调推进至 `fence_epoch = E + 1` 并写入目标库；校验旧主携带 `<= E` 的写请求 100% 被拒；切流窗口硬目标为 `RTO <= 30s`、`RPO = 0`。
5. **`G4` 72h Soak & Reverse Sync（72 小时观察与反向同步）**：切流后保持至少 `72h` 稳定观察期，并维持目标库到原库的反向增量同步；若窗口内触发回滚，必须将围栏单调推进至 `fence_epoch = E + 2` 后切回原库（禁止复用旧代际）；满 `72h` 且零 P0/P1 数据一致性异常后方可关闭反向同步。

### 4. 四大 SQLite 生产事故硬防线（与 `I-14`、`I-16`、`I-17`、`I-20` 对齐）

本节确立全仓唯一的 SQLite 生产 WAL 体积、读快照 TTL 与锁处理阈值锚点（供存储与编译/运行态规范统一遵守）：

1. **WAL 膨胀防线**：
   - 默认配置 `PRAGMA wal_autocheckpoint = 1000`（约 `4 MiB`）、`PRAGMA journal_size_limit = 67108864`（`64 MiB`），并对所有只读事务强制实施 `max_read_snapshot_ttl = 30s`（超时主动中止读快照，防止长读事务钉死检查点）。
   - 当 `wal_bytes >= 64 MiB` 时触发软告警与主动检查点（`PASSIVE` / 受控 `RESTART`）。
   - 当 `wal_bytes >= 256 MiB` 时触发硬熔断，拒绝新的常规非安全写，仅放行遗忘/清理与安全审计写直至 WAL 回落至软阈值以下。
2. **锁冲突防线（`SQLITE_BUSY` vs `SQLITE_BUSY_SNAPSHOT(517)`）**：
   - 统一设置 `PRAGMA busy_timeout = 5000`（`5000 ms`）处理瞬态锁竞争。
   - 一旦捕获 `SQLITE_BUSY_SNAPSHOT`（扩展错误码 `517`），因为快照在 `busy_timeout` 等待期间不可原地升级，严禁继续写入或仅重试单条语句，必须执行完整 `ROLLBACK` 后从 `BEGIN IMMEDIATE` 重新开启整个事务。
3. **复制 RPO 与脑裂防线**：
   - 若 Phase 1 启用异步 WAL 复制候选方案（例如 `ADR-TEC-002` 所述的 Litestream `CANDIDATE` 方案），必须显式声明非零 RPO 目标（常规 `<= 10s` / 降级 `<= 60s`）并强制单写者 `writer_lease_epoch` 租约围栏，严禁双主同时写入同一 WAL。
4. **磁盘耗尽防线（`SQLITE_FULL`）**：
   - 当数据卷可用空间 `< 10%` 或任意操作捕获 `SQLITE_FULL` 时，节点必须立即切入 `READ_ONLY_DEGRADED` 状态：拒绝常规写入，仅放行本地清理、遗忘元数据回收与只读诊断，避免进程在磁盘满时反复崩溃形成启动死循环。与 `ADR-TEC-009` `AuditAndErasureLedger` 契约对齐：物理主数据卷耗尽时，安全审计与遗忘证明写入必须路由至独立预留安全分区或独立持久化审计通道（不与主库竞争磁盘配额）；若连独立审计通道亦不可写，则系统必须 **fail-closed** 阻断全部写操作与敏感操作，严禁静默丢弃安全审计事件。

## Considered Options

- **否决**：libSQL（独立 SQLite 分支）与 Turso Database（独立 Rust 重写引擎，仍处于 pre-1.0；其各项功能具有实验性，尚未达到 1.0 GA），不作为核心依赖；此外，Turso Database 的成熟度与稳定性风险，以及收购后的路线与治理不确定性，均不符合本 ADR 的核心依赖要求；嵌入式 KV 仅存储（缺乏关系约束与事务 Outbox 原子性）。
- **否决**：依赖数据库 `SEQUENCE` 提供无间隙递增游标（PostgreSQL `SEQUENCE` 在回滚或崩溃恢复时会产生空洞，破坏提交游标连续性假设）。
- **否决**：SQLite 写事务使用 `BEGIN DEFERRED` 隐式锁升级（高并发下极易触发 `SQLITE_BUSY_SNAPSHOT(517)` 死锁循环）。

## Consequences

Phase 1 严禁在 SQLite 写事务内等待网络/协调器往返，统一通过持久化 Intent/Lease 状态机解耦；保持存储端口抽象，以便 Owner 若批准 PostgreSQL 候选时可经 `G0..G4` 平滑迁移。生产运行必须持续监控 `wal_bytes`、读快照时长、`517` 回滚率、可用磁盘空间与 `fence_epoch` 拒绝计数。

## Assumptions & Verification Gates

- 单机并发写吞吐受限于 SQLite 单写者模型（Phase 1 可接受）；若 Owner 后续选定 PostgreSQL，迁移不得改写上层领域契约。
- **可证伪验收门禁**：
  - `G-VAL-02`：SQLite `>= 3.51.3`、`BEGIN IMMEDIATE`、`synchronous=FULL` 与 PostgreSQL `40001`/`40P01` 有界重试规则完整生效，零无间隙 `SEQUENCE` 假设。
  - `G-VAL-03`：五阶段迁移门禁（`G0..G4`）演练满足 `RPO = 0`、`RTO <= 30s` 与 `fence_epoch = E + 1`（及回滚 `E + 2`）防脑裂判据。
  - `Gate-SR15-06-C`：混沌注入钉死读事务（WAL `>= 64/256 MiB`）、并发升级触发 `517`、旧 `writer_lease_epoch` 脑裂写与小分区填满触发 `SQLITE_FULL`，四类场景 100% 触发预期熔断/回滚/`READ_ONLY_DEGRADED` 且重启后零损坏。
