---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "ef022d49c310e0dbead1cf298649fe59257fdb4f29a8cdc10704a4dd734f2f7a"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-098/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-098/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-26"
      last_verification_note: "Candidate contract text only; no backend conformance, crash-recovery, power-loss, restore or production durability evidence is claimed."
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
    canonical_scope: "Storage/Consistency physical transaction, durability, visibility and recovery contract candidate"
    canonical_scope_id: "consistency-recovery/storage-physical-consistency"
    canonical_scope_keywords:
      - storage-atomicity
      - durability
      - crash-recovery
      - visibility
      - forget-fence-projection
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-physical-consistency-contract.md"
    en: "docs/en/10-storage-consistency/storage-physical-consistency-contract.md"
    zh-CN: null
---
# Storage 物理一致性合同——候选规范

- 工作项：AID-2026-098（PROVISIONAL）
- 版本：0.1.0-draft
- 日期：2026-11-26
- 状态：**Candidate / Normative; Pending Re-approval（候选 / 规范性；待重新批准）**
- 权威说明：本文仍为待重新批准的候选规范。`SQLiteDurabilityProfile-V1` 仅为 Phase 1 设计冻结；本文不宣称运行时实现符合性、崩溃/断电证据或生产级持久性。
- 归属：user-authorized operator (delegated by account owner)；代理登记，非自然人 Owner 签署
- Canonical 源文件：[10-storage-consistency/storage-physical-consistency-contract.md](../../../10-storage-consistency/storage-physical-consistency-contract.md)
- 源规范：[10-storage-consistency/storage-physical-consistency-contract.md](../../../10-storage-consistency/storage-physical-consistency-contract.md)
- 源版本：a5e1693ca9cadb5e9d6adeb5a6df693c4920bd04
- English mirror：[EN](../../en/10-storage-consistency/storage-physical-consistency-contract.md)


## 1. 目的、状态与术语

本候选规范补齐 AID-2026-095 所识别 F8 Storage Atomicity 缺口的**文档合同形状**，并不关闭 F8。其目的在于把物理事务、持久性、可见性、恢复与防回滚义务写成可证伪的检查条件。D 逻辑 Fence/Cursor 单一签发者决定记录于 §6.4；实现符合性与物理证据仍为独立事项。

术语：

- **Owner 事实**：由相应责任 Owner 签发的领域事实，例如 D CanonicalCommit/Fence、E Accepted/Compiler 状态、G ContextVersion/Applied、I 授权/Global Forget Completion。
- **Storage 事实**：关于物理事务、参与者、日志位置、持久性级别、回执、副本应用或恢复激活的物理事实。
- **GID**：协调多参与者操作的稳定全局事务标识。GID 不等于 D commit cursor、E receipt ID、F watermark、G Applied ID 或 I PermissionEpoch。
- **可见性指针（Visibility pointer）**：消费者解析已准备写入时使用的已提交物理指针/版本。它是 Storage 机制，不是领域权威。
- **Unknown**：调用方无法确定物理提交是否到达终态。Unknown 既不是提交，也不是中止。

后端配置档必须声明实际事务范围、隔离级别、日志模式、同步持久化设置、副本策略、备份模型及恢复限制。对于 **Phase 1 Local-first 单机模式**，§2.3 冻结 `SQLiteDurabilityProfile-V1`（单一 `brain.sqlite` 上的短物理事务 + 持久化 Intent/Lease 状态机，与 V3 冻结设计目标 OD-01 对齐）。通用的 Phase 2 多后端选型（如 PostgreSQL、分布式数据库、共识或 COC 拓扑）仍保持开放，不由本候选规范选定。

## 2. 权威边界与事务边界

### 2.1 单资源原子提交

对持久化在单一事务资源中的每个 Owner 逻辑操作，使该操作可见所需的全部物理记录必须一起提交或一起中止。具体写集合由 Owner 合同决定，适用时包括：

- 不可变对象/版本载荷及其 provenance/lineage 引用；
- 由 Owner 的 expected-version CAS 保护的 current-version 指针更新；
- Owner 签发的 commit sequence/cursor 引用（Storage 只持久化，不得签发）；
- 幂等键、规范化请求摘要及持久结果/回执；
- Owner 的持久 outbox/change-intent 行；
- 防止 prepared 数据提前可读所需的参与者/可见性元数据；
- 用于授权操作的当前 D Fence / I authorization 观察值，或对其权威版本进行事务性验证的引用。

不得有任何子集单独对外可见。CAS 或校验失败必须不留下部分对象、指针、幂等结果、outbox 事件或成功回执。相同幂等身份与摘要的重复请求解析为原始结果；摘要不同则冲突。

### 2.2 各 Owner 的必要写集合

- **D canonical commit：** D 拥有 canonical identity、version/lifecycle 语义、canonical commit cursor 和 canonical change identity。D 同时拥有权威 producer admission ledger 语义、admission barrier 和 canonical publication eligibility（D 最终 Fence/注册裁定与 PublicationReceipt 语义，区别于 E 的 producer 执行工作流）。D 不单方面裁决跨权威的 visibility publication gate：依据 §2.4，可见性需要 D 的 canonical publication eligibility、Owner I 的独立授权/PermissionEpoch 及 JF-10 协调者决策权威、获接受的 Coordinator 持久化终态决策，以及 Storage 经约定的物理可见性指针门控与回执回读。物理事务必须原子持久化不可变 canonical version、current pointer/CAS、D sequence/cursor 引用、D 幂等结果、D commit receipt 及 D canonical-change outbox。Storage 只提供物理原子性，不得创造或重新分配 D 标识。
- **E compiler/work lifecycle：** E 拥有 Accepted receipt、compiler state 以及 producer 执行生命周期（attempts、leases、derivations、dependency registration、compiler 内部 admitted-work 工作流、publication enforcement 与 compile-intent 语义，见 `04-memory-compiler/phase-3.6-joint-producer-publication-decision.md` §Scope）。E 不拥有 D 的权威 producer admission ledger 语义、admission barrier 或 canonical publication eligibility，也不单方面裁决跨权威的 visibility publication gate（依据 §2.4 由 D、I、Coordinator 与 Storage 分域承担）。E 的 accepted envelope/digest/receipt/state 与 E compile-intent outbox 必须在 E 选择的事务边界内原子提交。这不是 D canonical-change outbox，也不会使事件成为 canonical。除非存在明确获接受的跨 Owner 协议，E 与 D 提交属于不同 Owner 事务。
- **G context/delivery：** G 拥有 ContextVersion、delivery intent 及其 delivery-state 投影；G 根据自身合同独占 Applied 决策权。G 自身的 version/intent/ledger 记录及 G receipt 必须具有可恢复的物理边界。Storage receipt 不等于 Delivered、Accepted-by-Adapter 或 Applied。
- **I authorization：** I 拥有 authorization decision、PermissionEpoch、retention/global Forget policy 和 Global Forget Completion。Storage 持久化或验证其引用，不签发 I 决策。

### 2.3 跨资源操作与线性化

本地数据库事务只在该数据库内部具有原子性。两个独立数据库、队列、对象存储、索引或副本不得仅因使用相同请求标识就被描述为一个原子事务。

当一个逻辑操作跨越多个资源时，协议必须规定参与者身份、prepare 记录、持久化投票、唯一终态决策权威、commit/abort 恢复、参与者幂等重放及可见性门控。在所有必要参与者达到持久终态且获接受的协调协议确认提交之前，prepared 写入必须保持隐藏。

**Phase 1 单机配置档（`SQLiteDurabilityProfile-V1`）与 Phase 2 边界：** 与 V3 架构冻结设计目标 OD-01（`13-engineering-decisions/architecture-freeze-v3-contract.md`，设计阶段目标，不宣称运行时符合性）对齐，Phase 1 Local-first 运行于由单一 `SqliteUnitOfWork` 协调的单一物理 SQLite WAL 文件（`brain.sqlite`）。由于 SQLite WAL 为单物理写者模型，Phase 1 MUST 仅使用**短物理事务**（`BEGIN IMMEDIATE`，有界本地执行，物理数据库事务内严禁跨网络或协调等待），并配合**持久化 Intent/Lease 状态机**（持久化 `PREPARED_HIDDEN`/Intent 记录、单调 fencing-token 租约、后续短物理事务原子翻转可见性，以及崩溃/超时后的异步幂等对账）。Phase 1 **严禁**在等待协调器裁决或网络往返期间持有物理 SQLite 写锁，以防单写者饥饿与 WAL Checkpoint 饥饿。`system-boundaries.md` §§15.6–15.8 中的跨分区 `commit_identity` 全有/全无规范契约保持不变，而分布式协调协议（COC/GID、多分区分布式 2PC 与多副本同步共识）显式划归 **Phase 2**（其冻结阻塞项继续归属 #1211，非 Phase 1 目标）。

**Phase 1 `PREPARED_HIDDEN` Intent/Lease 有界回收（GC）与 `ForgetFence` / `UNKNOWN_RECONCILIATION` 隔离（`SQLiteDurabilityProfile-V1`，Issue #3096）：** 与统一的 `SQLiteDurabilityProfile-V1` Intent/Lease Fencing 契约（`10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`）对齐，`PREPARED_HIDDEN` 是物理非终态隐藏状态 `{PENDING, LEASED, EXPIRED}` 的可见性投影标签；租约过期 MUST 严格基于持久化单调截止时间（当前 `(boot_id, clock_epoch)` 时钟域内的 `lease_deadline_mono_ms + clock_skew_grace_ms`；跨重启时钟域不匹配时立即转入 `EXPIRED` 并推进 `storage_fencing_clock`）。物理租约回收（Lease GC）MUST 以有界短 `BEGIN IMMEDIATE` 批次执行（受有限正数 `max_gc_batch_size` 与 `max_write_txn_ms`（默认 `50 ms`）约束），且**仅在**该 Intent 已按 §2.4 获得适用权威终态授权进入终态 `ABORTED`（或不可恢复孤儿中止）并清零全部活跃 `ForgetFence` 保留义务后，方可回收私有暂存载荷字节。当 Intent 处于 `UNKNOWN` / `UNKNOWN_RECONCILIATION` 或落入活跃未对账的 `ForgetFence` 屏障窗口期间，Lease GC MUST NOT 删除、静默中止或暴露 `PREPARED_HIDDEN` Intent 记录：该行 MUST 继续隔离在隐藏存储中并保持零可见性（`v_visible_*`、索引、缓存、快照、投递），MUST NOT 持有任何打开的写锁或长读快照，MUST NOT 消耗或阻塞 `commit_watermark`，且 MUST 受显式有限隔离容量上限约束（`max_unknown_intent_rows`，配合 §3.3 的 `max_recovery_convergence_duration`）；若未对账的 `PREPARED_HIDDEN` Intent 超出配置上限，Storage MUST fail closed（`QUARANTINED` / 拒绝受影响作用域的新非恢复写入）并输出诊断，严禁静默清理未核验的 Intent。

**Phase 1 WAL Checkpoint 膨胀抑制（`SQLiteDurabilityProfile-V1`）：** 与 `10-storage-consistency/sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md`（`STR-DURABILITY-V1-001` §3）对齐，Phase 1 MUST 通过显式有限参数抑制写入突发、`UNKNOWN_RECONCILIATION` 隔离或 `ForgetFence` 阻塞期的 `.sqlite-wal` 无界膨胀：`wal_autocheckpoint = 1000`（页）、`wal_soft_limit_mb = 64`、`wal_hard_limit_mb = 256` 以及 `max_read_snapshot_age_ms = 30_000`（30s 批处理/非交互读快照驱逐上限）。Storage MUST 明确区分非破坏性 SQLite WAL Checkpoint（`PRAGMA wal_checkpoint(TRUNCATE)`，将已提交页刷回 `brain.sqlite` 并保留未决对账与屏障证据）与破坏性 WAL 删除或重置（`rm`/`unlink` 或强制丢弃未 Checkpoint 的 WAL 帧）；后者在任何条件下均严格禁止，Storage MUST NOT 执行。在正常运行时（无活跃 `UNKNOWN_RECONCILIATION` 或 `ForgetFence` 等待），Checkpoint MUST 沿四级阶梯升级：达到 `wal_autocheckpoint` 执行 `PASSIVE` -> 达到 `wal_soft_limit_mb`（64 MiB）升级 `FULL` -> 驱逐超过 `max_read_snapshot_age_ms` 的批处理读快照并执行 `RESTART` -> 达到 `wal_hard_limit_mb`（256 MiB）执行 `PRAGMA wal_checkpoint(TRUNCATE)`。**`UNKNOWN_RECONCILIATION` 或 `ForgetFence` 等待期间的确定性优先级：** 当在未决 `UNKNOWN_RECONCILIATION` 或 `ForgetFence` 等待活跃期间触及 `wal_hard_limit_mb`（256 MiB）时，安全性与证据保留优先于自动截断——Storage MUST NOT 在该等待活跃期间执行自动 WAL 截断或丢弃，MUST NOT 在等待期间持续持有长读快照，且 MUST fail closed 返回 `ERR_WAL_BOUND_EXCEEDED` 以拒绝新的普通写入（背压 / 准入拒绝），同时保留只读取证诊断并仅放行对账、屏障完成及经授权的清理推进，直至该等待解除，解除后 MUST 执行 `PRAGMA wal_checkpoint(TRUNCATE)` 回收 WAL 空间。若等待解除后（或正常运行时）WAL 体积仍无法回收到 `wal_hard_limit_mb` 以下，Storage MUST 维持 fail-closed 并返回 `ERR_WAL_BOUND_EXCEEDED`，拒绝正常写入并保留只读取证诊断。

**Phase 1 `BEGIN IMMEDIATE` 写锁竞争与有限重试/退避上限（`SQLiteDurabilityProfile-V1`）：** 每个 Phase 1 写事务 MUST 以 `BEGIN IMMEDIATE` 开启，强制配置有限正数 `PRAGMA busy_timeout`（`busy_timeout_ms`，基线 `5000 ms`；缺失、为零、为负或无界值均属非法并 fail closed），并遵守 `max_write_txn_ms`（默认 `50 ms`）。应用层面对 `SQLITE_BUSY` / 写锁冲突的重试 MUST 受显式有限配置严格约束：`max_retries`（有限整数 `>= 0`；**严禁**无界重试循环）、有界指数退避加抖动（`retry_base_backoff_ms`、`retry_max_backoff_ms`）以及有限总重试截止时长（`max_retry_duration_ms`）。一旦 `busy_timeout` 与 `max_retries`（或 `max_retry_duration_ms`）耗尽，Storage MUST 立即 fail closed 返回 `STORAGE_BUSY_RETRYABLE`，保证零部分写入、零可见性泄漏与零持久性降级（MUST NOT 降低 `synchronous=FULL` 或绕过 `BEGIN IMMEDIATE`）。任何试图在已开启的 `BEGIN IMMEDIATE` 事务内执行网络 I/O 或外部协调器等待的行为 MUST 立即快速失败返回 `ERR_LOCK_HOLD_VIOLATION`。

单资源操作的物理线性化点是该后端配置档认可的持久数据库 commit record/终态提交。协调操作的线性化点是获接受协调器的持久终态 commit decision，且必须满足参与者持久性谓词。Prepare、enqueue、本地写入、发送 ACK 或构造响应均不是线性化点。


### 2.4 Prepare-Hidden 跨权威可见性契约（架构目标）

`Prepare-Hidden` 表示所有必要参与者可以持久化预备其工作，但相关字节与 Visibility Pointer 对普通 Reader 仍不可用。它是**跨权威架构目标**，不表示已部署或已验证具备该能力。Phase 1 限定单一 I Policy Domain；跨多个 I Policy Domain 的原子性属于 Phase 2 候选，不是 Phase 1 要求。本范围不覆盖已接受的单一 I Policy Domain JF-10 边界；多 I Policy Domain 原子性仍须等待获接受的全局协议，因此保持阻塞。

编译域唯一规范生命周期与状态转换定义于 `04-memory-compiler/compiler-state-and-producer-admission.md` §2。Storage 只能实现明确分配给它的物理参与者与可见性谓词，并且仅限于已明确同意由其承担的工作。在 OPEN-STORAGE-01 的 Phase 1 提议权威边界下（由 Issue #3118 追踪；配套 `SQLiteDurabilityProfile-V1` Intent/Lease Fencing 草案待与上文 §2.3 的 Phase 1 配置档基线一并获批准并提升为规范文档），Owner D 保留 `CanonicalCommitCursor` 与 `ForgetFence` 的唯一逻辑权威，`10-storage-consistency` 在 `SQLiteDurabilityProfile-V1` 下仅作为物理持久性与原子性适配契约；OPEN-STORAGE-01 的正式规范性关闭仍待该配套草案获批准并提升为规范文档后生效，本声明不分配任何尚未接受的实现义务，也不创建独立存储权威。Owner D 保留逻辑 Fence/Producer Barrier 与 Cursor 权威，Owner E 保留 Compiler/Work State 权威，Owner I 按 JF-10 保留独立 Policy Domain 授权与协调器决议权威；物理存储执行角色仅提供已约定的物理执行与证据。任何参与者的单独回执都不能提升其他 Owner 的语义状态。

**Phase 1 `SqliteUnitOfWork` 与 Phase 2 多协调器 `COMMIT_WON` 协议边界分离（Issue #3096）：** 在 **Phase 1（`SQLiteDurabilityProfile-V1`）**中，单节点持久化在单一物理 `brain.sqlite` 文件内通过单一 `SqliteUnitOfWork` 以两段短 `BEGIN IMMEDIATE` 事务完成（Txn 1：持久化隐藏 Intent `PENDING`/`LEASED`；无锁 Rank 0 的 D/I 权威校验；Txn 2：原子 CAS(`lease_epoch`) 翻转可见性为 `COMMITTED` 并落盘本地回执）。Phase 1 **不运行**分布式多资源 2PC/COC 协调器协议，MUST NOT 假设跨资源协调器 `COMMIT_WON` 语义或跨文件原子提交。下文发布门禁中提及的**多协调器 / 跨资源 `COMMIT_WON` 协议仅适用于 Phase 2**（归属 #1211 延后的多资源 / 分布式 COC/GID 拓扑）。

**统一发布门禁（适用于下列全部四类故障）：** 在 **Phase 1（`SqliteUnitOfWork`）**中，发布要求 Txn 2 跨越 `SQLiteDurabilityProfile-V1` 持久性屏障，并具备已验证的 D Fence/Cursor 与 I `PermissionEpoch` 观察值以及匹配的 Storage Visibility Pointer 与 `PublicationReceipt` 回读。在 **Phase 2（多协调器 / 跨资源协议）**中，协调器的 `COMMIT_WON` 决议不等于发布：只有全部必要参与者的提交均已持久化，且匹配的 Storage Visibility Pointer 与 `PublicationReceipt` 已重新读取后，才允许向普通 Reader、Index、Cache、Snapshot 或 Delivery 暴露任何参与者字节或可见性指针。在两个阶段中，对某操作的私有、未绑定产物执行回滚/清理，仅在以下任一对应权威终态成立时获得授权：(a) Owner D 持久化的权威未准入证明；(b) Owner I 权威拒绝、撤销或权威确认不存在，并留下持久化 Owner I 终态决策记录；或 (c) 在 Phase 2 中为 Coordinator 的持久化 `ABORT` 决议（在 Phase 1 中为由 (a) 或 (b) 或不可恢复孤儿中止背书的显式本地 `ABORTED` 终态决议）。上述条件是各自权威边界内的替代清理授权，不代表领域裁决可以互相替代：MUST NOT 以 Owner D 的 Registration 证明替代 Owner I 的授权决议，MUST NOT 以 Owner I 的授权结论替代 Owner D 的 Registration 决议。若不存在适用的持久化权威终态，操作 MUST 保持 `UNKNOWN`、隔离、隐藏并 fail closed。MUST NOT 仅凭超时、进程退出、缺失 ACK、本地行缺失、租约过期或部分成功推断 `ABORT` 或授权清理。对账 MUST 复用原 GID/Operation ID/Digest，MUST NOT 使用隐式回退或替代事务身份。

#### 2.4.1 运行期四类故障确定性裁决表

**与 Compiler §2 四个必需场景的映射及裁决优先级：** 以下映射将运行期故障处理对应到 `04-memory-compiler/compiler-state-and-producer-admission.md` §2 的规范场景，不新增状态或状态转换。

| Compiler §2 必需场景 | 对应运行期故障类别 | Storage 侧职责 |
|---|---|---|
| 1. 已存在 Prepare，但尚无 commit decision | 准入/决议仍未解决时的 Producer 崩溃或租约过期；尚无持久终态决议时的 Storage 预提交崩溃 | 保持 prepared 数据隐藏；查询原操作所属权威。仅按统一发布门禁执行清理。 |
| 2. Hidden prepared data 尚未发布 | Storage 预提交崩溃；Index 滞后属于额外的下游可见性投影问题，不替代发布决议 | 保持未发布字节隐藏。Index 滞后时，拒绝受影响的新鲜度敏感查询，并依据权威已提交状态和当前 Fence 对物理索引进行追平或重建。 |
| 3. 一个参与者报告成功，另一个尚未确认 | Storage 预提交崩溃，或参与者 ACK 丢失/含糊时的 Producer 崩溃；也可能同时发生租约过期 | 按原操作的持久决议处理全部原参与者；部分成功绝不授权可见性或清理。 |
| 4. 双方或所属权威的结果均未知 | D、I 或 Coordinator 查询不可用或结果含糊时的 Producer 崩溃或租约过期；任何运行期故障均可能暴露此情况 | 在操作所属权威返回持久化结果之前，保留 `UNKNOWN` 并维持私有隔离。 |

**权威与优先级：** Compiler §2 是跨权威终态以及编译/发布状态机转换的唯一裁决依据。本 §2.4.1 和 §2.4.2 仅裁决物理可见性谓词与物理恢复执行。运行期故障表规定 Storage 如何针对 Compiler §2 的规范场景维持可见性约束并执行恢复；MUST NOT 独立创建、推断或替代编译域或跨权威终态。若物理恢复解释与 Compiler §2 规定的终态或转换冲突，以 Compiler §2 为准。适用的所属权威结果不可用时，Storage MUST 保持隐藏、隔离并 fail closed。

| 运行期故障类别 | 可见性不变量 | 确定性恢复与对账动作 | Fail-closed / 禁止规则 |
|---|---|---|---|
| 1. Producer 崩溃（含 P2-01：E 持有 `ACCEPTED` 回执而 Owner D 确认无 Registration 记录） | 已 Prepare 或已暂存字节 MUST 对普通读取、索引、缓存、快照与投递保持隐藏。 | 使用原 Operation ID/Digest 与稳定幂等键向对应权威查询；针对 P2-01，先获取 Owner D 持久化的“从未准入”证明再回滚清理未绑定暂存产物，并记录规范终态证据。 | 恢复流程 MUST NOT 仅凭进程死亡、超时或缺失 ACK 推断中止，且 MUST NOT 以协调器决议替代 Owner D 的 Registration 权威；若无法证明未准入，必须保留 UNKNOWN、隔离操作、阻断全部可见性/发布路径并 fail closed。 |
| 2. Storage 预提交崩溃（已写入预备字节/Intent 行但持久提交尚未跨越持久性屏障前崩溃） | 不完整、撕裂或未跨屏障的 `PREPARED_HIDDEN` 写入在重启与重放后 MUST 保持不可见。 | 校验 WAL/检查点完整性，按原 GID/Operation ID/Digest 解析唯一持久终态决议；持久 COMMIT 时幂等前滚全部原参与者，持久 ABORT 时全部回滚。 | Storage MUST NOT 将未跨屏障字节作为已提交对外暴露；含糊崩溃切面 MUST 保持 UNKNOWN、隔离并 fail closed，绝不可静默转为提交或假定中止。 |
| 3. Index 滞后（Owner F 派生索引落后于规范 CommitCursor 或 ForgetFence） | 缺失、滞后或落后于 Fence 的派生索引在新鲜度敏感及权威查询下 MUST fail closed，且 `Prepare-Hidden` 数据 MUST 保持不可见。 | Owner F 单向消费不可变单调推进的 `IndexWatermark` 事件，并严格在当前 Fence 过滤之后执行追平或重建。 | 派生索引 MUST NOT 暴露 Fence 之前或 `Prepare-Hidden` 数据；缺失/陈旧水位或当前 Fence 证明时 MUST 拒绝相关查询并 fail closed，Owner F MUST NOT 回调或门控上游 D/E 发布。 |
| 4. 租约过期（工作节点 `LeaseId` 或 fencing-token 租约触发 `LEASE_EXPIRED`） | 租约过期的工作在获授权继任者对原操作身份完成对账前 MUST 保持隐藏。 | 隔离旧租约持有者，保留原 `WorkItemId`/Operation ID/Digest，分配新的 `AttemptId`/`LeaseId`，并在重试或对账前重新校验当前 D Fence 与 I `PermissionEpoch`。 | 租约过期 MUST NOT 被视为工作终态或中止证明；未决结果 MUST 保持 UNKNOWN，旧持有者 MUST 隔离，所有受影响可见性/发布路径 MUST 阻断并 fail closed，且恢复流程 MUST NOT 签发替代 Operation ID/Digest。 |

#### 2.4.2 五方权威边界、DM-14 归档覆盖优先级与唯一状态机指针

在 Phase 1 单一 I Policy Domain 范围内，`Prepare-Hidden` 可见性与恢复的五方边界划分如下：

- **Owner D：** MUST 保留唯一逻辑 ForgetFence、Producer Barrier、Registration 账本与规范 CommitCursor 权威；D Fence/Registration/Cursor 证明缺失、陈旧或不可验证时，受影响操作 MUST 隐藏并 fail closed，不得由其他权威替代。
- **Owner E：** MUST 保留编译域/工作状态、`ACCEPTED` 回执与 compile-intent 权威；编译状态、回执或 intent 缺失/不可验证时，准入与发布 MUST 阻断并 fail closed。
- **Owner F：** MUST 保持只读下游检索/索引消费者角色，在持久发布完成前对 `Prepare-Hidden` 字节零可见；水位或当前 Fence 证明缺失/陈旧时，相关新鲜度敏感及权威查询 MUST 拒绝并 fail closed。
- **Owner I：** MUST 保留独立 Policy Domain 授权、`PermissionEpoch`、防回滚 Witness 治理与 JF-10 协调器决议权威；授权、epoch、Witness 或决议缺失/不可验证时，受影响读写、发布与恢复 MUST 阻断并 fail closed。
- **Storage（物理存储执行角色；不构成 Owner A–I 之外的第十个 Owner）：** 仅提供已约定的物理原子持久化、可见性指针门控、持久回执与恢复证据，不具备领域裁决权威；参与者持久性、Visibility Pointer 或 PublicationReceipt 读回缺失/含糊时，操作 MUST 保持 UNKNOWN、隐藏并 fail closed。

**DM-14 归档覆盖优先级与唯一状态机指针：** 指定 `04-memory-compiler/compiler-state-and-producer-admission.md` §2 为唯一权威编译与发布状态机指针，并指定本 §2.4 为权威的物理 `Prepare-Hidden` 可见性与崩溃恢复裁决契约。二者共同覆盖 DM-14 冻结历史归档（`04-memory-compiler/phase-*.md`）中任何历史或分歧的状态/可见性表述；上述冻结归档仅作为只读兼容性参考保留，MUST NOT 定义独立状态转换系统或覆盖本现行契约。

**边界适用范围与相邻 Owner 闭环：** 上述五方边界（`Owner D / E / F / I / Storage`）仅界定存储物理一致性及 `Prepare-Hidden` 核心路径的职责，MUST NOT 被解释为覆盖全部上游与下游 Owner 的完整职责矩阵。Owner G 仍按 §2.2 独立拥有 `ContextVersion`、`Delivery intent`、`Delivery-state projection` 与 `Applied decision`；G 的 delivery-state 或 Applied 决议缺失/含糊时，G 控制的投递 MUST 保持隐藏并 fail closed。Owner F 仅负责只读下游索引与检索投影，F MUST NOT 替代、吞并或裁决 Owner G 在 delivery 侧的隐藏与可见性决定。Owner C 对 visibility/recovery 裁决表的参与，依据 Issue #2914 仍为 pending / unclaimed；任何必须由 C 裁决的路径在该 Issue 明确作出裁决前 MUST 保持阻断并 fail closed，MUST NOT 默认视为已 accepted，也不得被静默排除。

## 3. WAL、检查点与崩溃恢复

### 3.1 先日志后数据

若后端使用 WAL 或等效 redo log：

1. 每条事务记录必须包含事务身份、有序日志位置、记录类型/长度及完整性校验。
2. 所有已提交变更所需的 redo 信息必须先到达配置要求的持久日志，才可确认 commit record。
3. commit record 及所需日志前缀必须越过后端声明的持久化屏障（例如 fsync 或等效机制），之后才能返回持久成功回执。
4. 只有在恢复可从保留日志重建已提交状态时，数据页才可延后刷盘。
5. 日志截断/回收不得越过恢复、副本、备份或未决参与者所需的最早检查点。

仅有 WAL 标签或同步标志配置，不能证明存储设备、文件系统、虚拟化卷或云服务商兑现了刷盘承诺。

### 3.2 检查点与重放顺序

检查点必须标识其代表的精确持久日志位置，并且必须具备崩溃原子性或可恢复暂存机制。后端必须：

1. 验证数据库身份、格式/版本及检查点完整性；
2. 定位最后一个有效检查点及其后的连续有效日志前缀；
3. 验证日志帧、校验和、事务边界及 commit marker；
4. 按日志顺序 redo 完整且已提交的事务；
5. 丢弃/undo 不完整或未提交的事务；
6. 在暴露恢复状态前持久化恢复结果和 recovery high-water mark；
7. 保留/重放副本、备份或未决参与者仍需的日志尾部。

检查点不构成跳过缺失日志段的许可。日志缺口、序列不一致、校验和无效或事务结果未知，都必须停止相关可见性，并要求从权威源修复/重建。

### 3.3 部分写入与崩溃切点

只有完整 commit record 及其所需前置日志记录满足后端持久化顺序规则时，事务才算提交。部分记录、撕裂页、截断日志尾或缺失 commit marker 均不构成成功提交。若完整性检查无法区分已提交与未提交状态，则结果为 Unknown，相关记录必须保持隐藏并等待对账。损坏 MUST NOT 被转换成空数据库、虚假的成功回滚声明或推定提交。跨权威 Prepare-Hidden 参与者的故障裁决与发布仅由 §2.4.1 规定。

恢复必须先暂存备份、验证 schema 和完整性、应用所有强制权威投影与恢复记录，再原子激活暂存镜像。激活前失败必须保留原 live 镜像；激活期间失败或结果不确定时，必须停止服务，直到确定性恢复路径建立唯一有效镜像。

**有界恢复就绪（issue #2914 验收项 A9-4）：** `max_recovery_convergence_duration` 必须显式配置为有限、正数且可解析的毫秒时长，并从节点恢复流程启动时刻开始计时。配置缺失、为零、为负数、非有限、无法解析或无界均属非法：节点必须保持未就绪并 Fail-closed，不得替换为无限等待或跳过校验。在截止时间前，只有所有适用恢复证据完整率达到 100% 才可就绪；证据包括分区游标协调（其自身契约权威）、防回滚追平证明（Forget 契约权威），以及每个受影响操作的待决提交三态证据（`COMMITTED` / `ABORTED` / `UNKNOWN`）。仅仅记录三态证据（包括 `UNKNOWN`）绝不构成恢复收敛完成，也不足以满足 `READY`；`UNKNOWN` 是未完成证据，而不是已解决结果。只要任何受影响操作仍存在尚未对账的 `UNKNOWN` / `UNKNOWN_RECONCILIATION` 记录，该受影响作用域的恢复就绪门禁就必须保持非 `READY`（Fail-closed）。只有在隔离/阻断持久有效，且所有读取、写入、索引、缓存、快照、投递及其他可见性路径均持续阻断时，才可将明确隔离的作用域排除在准入范围之外；这不代表 UNKNOWN 记录已解决，也不使该受影响作用域变为 `READY`。否则，受影响作用域必须保持非 `READY`，直至每个受影响操作收敛为确定终态且其他必需证据完整。若预算到期时完整率仍不足 100%，节点必须保持未就绪、拒绝正常读写流量，并发出指出不完整证据类别的超时诊断。只有配置合法且所有必需证据完整后，才允许正常读写流量。本条仅规定就绪门禁，不重新定义游标顺序、Forget 权威或协调器决议语义。


## 4. 持久回执

### 4.1 含义

**Storage Durable Commit Receipt（Storage 持久提交回执）**仅证明指定物理参与者达到其后端配置档声明的终态持久性。它不证明语义有效性、授权、canonical commit、compiler acceptance、索引覆盖、交付、应用、Forget 完成或物理擦除。

结果词汇：

- `COMMITTED`：已证明终态提交及声明的持久化屏障；
- `ABORTED`：已证明终态中止，且事务中的任何写入均不可见；
- `UNKNOWN`：尚不能证明终态。它是查询/对账结果，不是持久终态回执。

### 4.2 最小字段

终态回执至少必须包含：

| 字段 | 含义 |
|---|---|
| `receipt_id` | 稳定物理回执标识 |
| `gid` | 全局事务标识，或明确的单资源事务标识 |
| `participant_id` | 稳定参与者/资源标识 |
| `owner_operation_ref` | 发起 Owner 操作的不透明引用；Storage 不重新签发 |
| `request_digest` | 不可变参与者请求/写集合摘要 |
| `terminal_state` | COMMITTED 或 ABORTED |
| `storage_commit_ref` | 后端提交标识 |
| `durable_log_position` | WAL LSN 或后端等效持久位置 |
| `durability_profile` | 实际使用的、具名且带版本的刷盘/复制保证 |
| `visibility_pointer` | 操作发布数据时的已提交物理版本/指针 |
| `authority_observations` | 适用时所检查的精确 D Fence cursor/generation 与 I PermissionEpoch 引用 |
| `backend_epoch` | 足以检测过期回执的后端实例/term/配置引用 |
| `integrity_digest` | 绑定回执字段的完整性摘要 |
| `committed_at` | 用于审计的后端时间戳；不是排序权威 |

回执不得伪造 D commit cursor、D ForgetFence generation、E AcceptedReceipt ID、F IndexWatermark、G ContextVersion/Applied ID、H ACK 或 I PermissionEpoch。某操作要求的字段缺失时，该回执对该操作不可用。

相同 GID + participant + request digest 必须返回相同终态回执。相同 GID/participant 但摘要不同必须冲突。Unknown 后重试必须查询/对账同一 GID，不得创建新 GID 来绕过未决结果。

## 5. 可见性、隔离与读己之写

1. 未提交和 PreparedHidden 数据不得对普通读取、索引、缓存、Context 快照或交付可见。
2. 写入只有在物理线性化点、持久回执及全部必要 Owner 谓词成立后，才具备可见资格。
3. 后端配置档必须声明隔离级别。对同一 canonical pointer、GID participant 或 Fence projection 的冲突写入必须串行化或产生确定性冲突。若 Snapshot Isolation 仍允许违反声明不变量的 write skew 或谓词竞态，则不足以满足要求；配置档必须增加显式锁或 serializable 验证。
4. 返回 COMMITTED 后，提交会话必须满足 read-your-writes。任何被路由到其他连接、副本或缓存的读取，必须至少观察到回执的 commit position；否则必须明确标记 stale/unknown，并排除在权威决策之外。
5. 副本只有在 applied position 达到所需 commit position 且 D Fence/I epoch 观察值为最新时，才可提供权威读取。滞后、位置缺失或重放不确定时，对受影响数据 fail closed。
6. 提交前开始的读取可按声明的 snapshot 返回先前提交版本。权威路径上成功提交后才开始的读取，不得返回旧版本却声称具备 current/linearizable 可见性。

Prepare-Hidden 的统一发布门禁与故障恢复仅由 §2.4.1 规定；本节不构成第二套发布规则。

## 6. Forget Fence 投影与防回滚

### 6.1 单一权威

AID-2026-089 / 已合并 PR #1232 是本边界的治理方向依据：

- D 是 ForgetOperation identity/state、typed canonical targets 与 transitive lineage coverage、Scope coverage、单调 ForgetFence generation/cursor、canonical suppression 和 D-domain proof 的唯一逻辑签发者。
- Storage 本地 Fence 行是派生、可重建的投影。不得分配独立 sequence/generation/cursor，不得定义 target/lineage coverage，不得授权读取/发布，也不得声明 Forget 完成。
- I 独占 authorization、global policy 和 Global Forget Completion。物理擦除与逻辑抑制仍是不同事实。

本候选规范不创建第二个 Fence 权威。Storage 投影存储 D 签发的精确 generation/cursor 及执行所需的 typed target/Scope/lineage 数据；不得自行推进逻辑 generation。单一签发者问题现为 `DECIDED`，见 §6.4 条目 1；实现符合性与迁移仍为独立事项。

逻辑 fail-closed 契约要求：当 D 提供的 Fence 序列缺失时，必须拒绝该操作，不得通过合成或替换 Storage 本地 Fence 值继续执行。调用方提供的权威注入契约要求 d_fence_generation、d_commit_cursor 和 i_permission_epoch 均由调用方提供，不得由 Storage 独立生成或授权。AuthoritativeCanonicalFence 仅是观测到的实现类型名称，不构成规范权威，也不是规范必须采用的契约类型。Schema 正值 CHECK 约束提供附加保障，但不能替代调用方提供值的权威契约。历史符号 FenceAuthorityRequired 不属于当前逻辑契约，不得将其作为规范性的实现门禁类型。

`check_fence_issuer.py` 按设计属于 advisory：它执行符号/allowlist 静态扫描，不构成运行时符合性证明，因此不是 required status check。Fence 拓扑或签发路径发生变更时，由 Owner D 复核；Owner D 保留逻辑 Fence/Cursor 签发专属权威，物理存储执行角色仅提供执行证据；扫描报错必须处理后才能接受变更。

### 6.2 投影新鲜度与服务门控

在服务或发布受影响数据前，Storage 必须证明其投影覆盖该 target 及 source lineage 适用的最新 D Fence snapshot/cursor。缺失、过期、损坏、回滚、不完整或 Scope 不足的投影必须 fail closed。投影可以从 D 权威源重建，但不得从本地行顺序或 namespace 猜测重建。

Namespace 是 partition/scope 属性，不能替代 typed target identity、source identity、ScopeRefs 或 transitive lineage。namespace 级记录不能悄然充当 D target/lineage Fence。

### 6.3 恢复与防回滚顺序

恢复或故障切换不得仅因本地数据库备份内部一致，就暴露 Fence 之前的镜像。在任何受影响读取、索引切换、Context 物化、队列重放、交付或发布之前：

1. 恢复物理数据库并验证 checkpoint/log 链；
2. 获取并验证最新 D-authoritative Fence snapshot/cursor 及 I-authoritative PermissionEpoch/policy state；
3. 将投影覆盖范围与这些权威状态比较，并重建或隔离过期投影；
4. 按 `09-security-governance/forget-anti-rollback-recovery-addendum.md` 校验备份保留目录证据与防复活边界：`max_backup_retention_ttl` 由 Owner I 权威保留策略定义并由可验证备份目录证据背书，为所有受治理备份/快照/归档/法定保留类别的有限正数最大保留上限——凡保留上限未知、无上界、非正数或缺少目录证据的类别，以及对应非可重建 Tombstone 已被清理的备份，MUST 立即 fail closed（`QUARANTINED`）；所提议的严格不等式 `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` 且 `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`（SSOT-6 四变量不等式，见 `01-system-architecture/system-boundaries.md` §14.1，Owner G `FGT_FAM_09` + Owner I 治理） 依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 仍处于**待 Owner D 与 Owner I 联合批准（Pending Joint D/I Ratification）**状态（仅在双方显式联合批准后作为规范性拒绝门控生效）；同时校验当前生效部署配置档对应的 Owner I 治理防回滚 Witness（Phase 1 Local-first 离线模式为 `LocalHardwareWitness`，在线/多设备模式为 `CloudExternalWitness`）；
5. 仅在所有必要门控均为最新时开放可见性；否则对受影响数据保持不可用。

**Phase 1 双防回滚 Witness Profile（由 Owner I 治理）：**
- **`LocalHardwareWitness`（Phase 1 Local-first 离线配置档）：** 将单调高水位锚定于设备本地硬件信任根（TPM 2.0 NV 单调计数器、Secure Enclave 或具备硬件级防回滚保护的 OS Keychain），严格独立于 `brain.sqlite` 及数据库备份/快照/恢复域之外。支持断网时本地 Forget 代次推进与本地恢复校验，消除离线死锁。**失败/退化边界与离线同步租约契约：** 启用跨设备云同步时，Owner I MUST 签发显式有限正整数配置 `max_offline_witness_sync_lease_ms`（`> 0`；缺失、零、负数、非有限或无界值 MUST 在进入云同步离线模式前 fail closed）。租约计时自最近一次经认证的 `CloudExternalWitness` 同步检查点起算，并 MUST 依据绑定于硬件信任根的不可回滚单调时钟或硬件 tick 计数器度量（墙上时钟回拨 MUST NOT 延长租约；重启/断电导致单调时间不可验证时立即视为租约失效）。租约签发、续期与吊销仅能通过 Owner I 治理的认证 `CloudExternalWitness` 对账完成。若 OS Keychain 不具备单调防回滚保证、硬件信任根被重置/不可用，或离线同步租约过期/不可验证且未完成云端对账，则恢复激活、受影响/受保护读取、写入、发布、索引重建与投递 MUST 全部 fail closed（保持 `QUARANTINED`）。
- **`CloudExternalWitness`（在线/多设备配置档）：** 由 Owner I 治理、独立于本地主机及备份/恢复域的外部独立 Witness 服务，用于跨设备防回滚校验与全局 Forget 完成确认。硬件 Witness 与云端 Witness 互相独立，MUST NOT 互相冒充；离线本地 Forget 必须记录待同步对账义务，重连后向 `CloudExternalWitness` 对账。 在跨设备云同步场景下，只要仍有受治理设备持有尚未过期且未对账的离线同步租约（`max_offline_witness_sync_lease_ms`），Owner I MUST NOT 宣告全局 Forget 完成（Global Forget Completion）：全局完成 MUST 等待全部活跃租约持有方完成 Forget Fence 对账确认，或等待其有界租约过期/被吊销（租约到期后本地受影响路径自动 fail closed）。

备份自身单调计数器、同盘数据库行或从同一回滚域恢复的 Witness 副本，均 MUST NEVER 替代上述任一 Witness Profile。多节点 quorum 密钥生命周期划归 Phase 2。

### 6.4 决策登记——Owner 裁决 2026-12-01

以下条目是 Owner 裁决授予的决策级状态，不改变本文档 frontmatter 状态（`Draft` / `Unverified`），也不改变任何检查点的证据裁定。

**条目 1——逻辑 Fence / Cursor 单一签发者**

| **字段** | **值** |
|---|---|
| 决定 | D 是唯一逻辑 Fence/Cursor 签发者。Storage 持久化并执行 D 签发的 Fence/Cursor 值；绝不签发、递增、重建、替代或重新编号。任何本地 SQLite `AUTOINCREMENT` 序列、隐式 `rowid` 或其他存储侧单调计数器，都不得作为对外可见 Fence 或 Cursor 的来源。这类本地值只能作为不透明、非权威的物理记账（行标识、页/记录寻址）存在；不得出现在 wire/幂等/回执契约中，也不得被任何消费方、副本、重建或恢复路径解释为逻辑权威。 |
| 状态 | `DECIDED` |
| 来源 | Source: Owner Ruling 2026-12-01 §4 |
| 决定范围 | 确立 §2.1、§2.2（D canonical commit）、§6.1、SC-11、SC-14 以及补充条款中的 D/I 权威验证与 Storage 原子协调协议所适用的逻辑 Fence/Cursor 单一签发者权威。只有 D 可以签发逻辑 Fence/Cursor 值；Storage 只能持久化并执行所提供的权威值。 |
| 仍然开放的事项 | 现有 Storage 本地 `canonical_forget_fences` 表与 event-store `forget_fence` / `next_seq` 路径的物理迁移属于实现事项，本裁决不予决定。裁决决定权威，不决定迁移机制。 |

**条目 2——FTS5 词法索引准入**

| **字段** | **值** |
|---|---|
| 决定 | 允许 FTS5 以外部内容索引形式（SQLite FTS5 `content=` 表，指向 canonical storage，而非第二事实源）随并发测一并合入。它始终是派生、可重建的；不得成为事实源，不得提供 Fence/Cursor/F watermark 值；索引陈旧或落后于 Fence 时必须 fail closed。 |
| 状态 | `TO_VALIDATE` |
| 来源 | Source: Owner Ruling 2026-12-01 §4 |
| 决定范围 | 仅允许外部内容 FTS5 集成及并发测试。升格条件：只有以下三个条件组全部通过后，FTS5 才自动升格为 `DECIDED`：(1) `SC-04..SC-18`；(2) `TAB-G1..G5`；(3) Forget 擦除一致性。这是三个相互独立且都必须通过的条件组。`TAB-G1..G5` 是裁决规定的 Gate 集合，本文不定义也不重新解释它。本决定不使任何检查点通过，也不构成任何证据结论。 |
| 仍然开放的事项 | 检索/索引的其他所有议题均不在本文范围内，包括超出受限本地词法通道的引擎选择、排序、Tantivy 和 PostgreSQL FTS。 |

## 7. Owner 边界与跨域关联

| 域 | 拥有 | Storage 可以做 | Storage 不得做 |
|---|---|---|---|
| D — canonical commit 与 Forget | Canonical identity/version/lifecycle、D commit cursor/outbox identity、ForgetOperation/Fence generation 和 D-domain proof、权威 producer admission ledger/barrier 语义，以及 canonical publication eligibility（D 最终 Fence/注册裁定与 PublicationReceipt 语义；跨权威 visibility publication gate 依据 §2.4 仍由 D、I、Coordinator 与 Storage 分域承担） | 原子持久化 D 提供的值；执行经验证的 D Fence 投影；返回物理回执 | Storage MUST NOT 签发 canonical identity/cursor/Fence generation；Owner D MUST 作为这些值的唯一签发者。Storage MUST NOT 重定义 lineage 或签发 canonical 或 Forget proof |
| E — compiler | Accepted receipt、compiler state、producer 执行生命周期（attempts、leases、derivations、dependency registration、compiler 内部 admitted-work 工作流、publication enforcement）和 compile intent | 在 E 事务中原子持久化 E 提供的状态/回执/outbox | 把 E acceptance 当作 D canonical commit；签发 E receipt 语义；代表 E 发布 |
| F — retrieval/index | Index generation、scan watermark、coverage 和 retrieval result | 持久化索引/检查点数据并执行可见性门控 | 推进 F watermark，或从 Storage commit receipt 推断扫描覆盖 |
| G — context/delivery | ContextVersion、delivery intent/projection 和 Applied decision | 持久化 G 记录/回执；隐藏 prepared 或过期版本；提供可恢复读取 | 签发 Delivered、Accepted-by-Adapter 或 Applied；从 Storage durability 推断 Applied |
| H — protocol | Wire/transport/ACK evidence | 持久化提供的证据引用 | 签发 H ACK 或协议状态 |
| I — security/governance | Authorization、PermissionEpoch、retention/global Forget policy 和 Global Forget Completion | 持久化/验证提供的决策及 epoch 引用 | 授权、豁免策略或签发全局完成 |
| 物理存储执行角色 | Physical transaction、durability、log/recovery、replica/backup/restore 和 physical visibility | 在 Owner D 的逻辑 Fence/Cursor 权威及 Owner I 的独立授权权威下提供物理事实与执行机制 | 成为竞争性的领域权威 |

跨域回执 MUST 通过稳定引用和摘要关联，不得复用同一个命名空间表达不同事实。物理 COMMITTED 回执只证明物理参与者；崩溃后相关 Owner 必须独立解析自身语义状态。Prepare-Hidden 的 UNKNOWN 对账与发布仅由 §2.4.1 规定。

## 8. 审查检查点与证据分类

**解释：** `DOCUMENTED_ONLY` 行的 PASS 仅表示候选规范写出了可证伪条款，不代表 Owner 接受或 Gate A 符合性。`EVIDENCE_REQUIRED` 行的 FAIL 表示当前仓库缺少所需物理证明；未来 PASS 必须提供可复现、精确版本的证据及受影响 Owner 接受。

| ID | PASS / FAIL 检查点 | 分类 | 候选结果 |
|---|---|---|---|
| SC-01 | PASS：单资源写集合在一个事务内包含不可变载荷/版本、CAS 指针、Owner cursor 引用、幂等结果、Owner outbox 和回执；若任一必要项可独立提交则 FAIL。 | DOCUMENTED_ONLY | PASS — 已写入条款；后端尚未证明 |
| SC-02 | PASS：冲突/校验/中止不会留下部分可见写入或成功回执；若有任何子集泄漏则 FAIL。 | DOCUMENTED_ONLY | PASS — 已写入条款；后端尚未证明 |
| SC-03 | PASS：物理线性化点是持久提交（或获接受协调器的终态决策）；若把 prepare、enqueue 或响应构造当作提交则 FAIL。 | DOCUMENTED_ONLY | PASS — 已写入条款；后端尚未证明 |
| SC-04 | PASS：在声明后端配置档下证明 WAL/log framing、先日志后数据、commit marker 和持久刷盘；若回执早于必要持久化屏障则 FAIL。 | EVIDENCE_REQUIRED | FAIL — 缺少故障注入/设备刷盘证明 |
| SC-05 | PASS：证明 checkpoint position、检查点原子性及连续有效已提交日志前缀的重放；若截断会丢失恢复所需数据或跳过缺口则 FAIL。 | EVIDENCE_REQUIRED | FAIL — 缺少 checkpoint/replay 证明 |
| SC-06 | PASS：撕裂/部分记录及未完成事务被丢弃或隔离，损坏时 fail closed，恢复激活具备崩溃安全性；若暴露不确定状态则 FAIL。 | EVIDENCE_REQUIRED | FAIL — 缺少 crash-cut/torn-write/restore 证明 |
| SC-07 | PASS：回执包含所有适用最小字段，并区分 COMMITTED、ABORTED、UNKNOWN；若回执越权声明 Owner 事实或缺少必要绑定则 FAIL。 | EVIDENCE_CLOSED | PASS — CLOSED — TAB-001; TEC-006; SC-07 |
| SC-08 | PASS：相同 GID/participant/digest 重放返回相同回执，摘要变化时冲突；若重试产生重复或冲突终态则 FAIL。 | EVIDENCE_CLOSED | PASS — CLOSED — TAB-001; TEC-006; SC-08 |
| SC-09 | PASS：后端隔离配置明确，冲突操作串行化或确定性冲突；若声明不变量仍允许 write skew/竞态则 FAIL。 | EVIDENCE_CLOSED | PASS — CLOSED — TAB-001; TEC-006; SC-09 |
| SC-10 | PASS：读己之写及提交后权威路径可见性成立，副本在服务前证明 applied position/Fence 最新；若旧数据被报告为当前则 FAIL。 | EVIDENCE_REQUIRED | FAIL — 缺少副本/可见性证明 |
| SC-11 | PASS：D 始终是唯一逻辑 Fence 签发者，Storage 投影保存 D 的精确 cursor/generation 且无本地序列；若 Storage 分配或推进 Fence 权威则 FAIL。 | EVIDENCE_PARTIAL | PARTIAL — `python -X utf8 scripts/ci/check_fence_issuer.py`（exit 0）。仍缺运行时符合性测试结果与 Owner 验收。TAB-001 和 TEC-006 是历史引用，不构成当前实现符合性的证明。 |
| SC-12 | PASS：缺失/过期/损坏/Scope 不足的投影阻断相关读取/发布，重建使用 D 权威；若本地 namespace/sequence 被视为充分则 FAIL。 | EVIDENCE_REQUIRED | FAIL — 缺少端到端 fail-closed 证明 |
| SC-13 | PASS：恢复在暴露前验证最新 D Fence、I PermissionEpoch 及必要独立防回滚锚点；若 Fence 前备份可导致数据复活则 FAIL。 | EVIDENCE_REQUIRED | FAIL — 缺少防回滚/恢复证明 |
| SC-14 | PASS：D 拥有 canonical identity/cursor/outbox 语义，Storage 只持久化 D 提供的精确值；若 Storage 独立创建、替换或推进 canonical identity/cursor 权威则 FAIL。 | DOCUMENTED_ONLY | PASS — 仅表示权威边界已定义且可证伪，不代表 Owner 接受、实现符合性或证据闭合。Owner D 精确版本接受状态与物理存储一致性证据仍未验证。TAB-001 和 TEC-006 是历史引用，不构成当前符合性的证明。 |
| SC-15 | PASS：E Accepted state、compiler state 和 compile intent 由 E 拥有，且物理原子性仅在 E 声明的边界内得到保证；若 Storage 独立声明或推进 E 拥有的接受状态或编译状态则 FAIL。 | DOCUMENTED_ONLY | PASS — 仅表示所有权与原子性边界已定义且可证伪，不代表 Owner 接受、实现符合性或证据闭合。E 接受状态仍未验证。历史引用不构成当前符合性的证明。 |
| SC-16 | PASS：G 拥有 ContextVersion、delivery 和 Applied 语义；若没有 G 的权威决定，任何 Storage receipt 均不得被解释为 Delivered、Accepted 或 Applied。 | DOCUMENTED_ONLY | PASS — 仅表示所有权边界已定义且可证伪，不代表 Owner 接受、实现符合性或证据闭合。G 接受状态仍未验证。历史引用不构成当前符合性的证明。 |
| SC-17 | PASS：跨资源 GID participant 具备稳定身份、持久 prepare/terminal 记录、确定性重放及唯一获接受终态决策权威；若假定独立存储天然原子则 FAIL。 | EVIDENCE_REQUIRED | FAIL — COC/GID 协议尚未冻结或证明 |
| SC-18 | PASS：备份、副本回滚、故障切换与恢复满足声明的 RPO/RTO 配置档并有可重复证据；若从单元测试或 WAL 配置推断生产持久性则 FAIL。 | EVIDENCE_REQUIRED | FAIL — 缺少工作负载/生产恢复证据 |

**数量：**18 个检查点；6 个 `DOCUMENTED_ONLY`；3 个 `EVIDENCE_CLOSED`；1 个 `EVIDENCE_PARTIAL`；8 个 `EVIDENCE_REQUIRED`。`DOCUMENTED_ONLY` 仅表示已记录可证伪条款，不代表 Owner 接受、实现符合性、证据闭合或 Gate A 符合性。`EVIDENCE_PARTIAL` 不等于运行时实现符合性或证据闭合。8 个 `EVIDENCE_REQUIRED` 项在当前候选基线中仍明确为 FAIL。没有任何一项构成 Gate A PASS。

**证据归属澄清——SC-11/14/15/16**

SC-11 的 `EVIDENCE_PARTIAL` 状态仅表示已有静态扫描证据，不代表运行时实现符合性、Owner 验收或证据闭合。SC-14、SC-15 和 SC-16 的 `DOCUMENTED_ONLY` 状态，仅表示各自的权威及所有权条款已经记录且可证伪。TAB-001 与 TEC-006 均为历史引用，不构成 SC-14、SC-15 或 SC-16 当前实现符合性的证明，也不等同于 Owner 接受。

在相应实现证据被独立归因到适用检查点并完成验证之前，对应的 TAB-001 证据块仍保持 `EVIDENCE_REQUIRED`。文件映射、历史证据引用、实现方声明或 Owner 权威裁决，均不能单独闭合检查点。

任何仍处于归因审查中的证据块，不得仅因其存在于 manifest 中而被视为已闭合。

对于 FTS5 升格，`SC-04..SC-18` 中的每个检查点、所有要求的 `TAB-G1..G5` 条件，以及 Forget-erasure consistency，均必须独立满足其适用的证据与接受标准。`DOCUMENTED_ONLY` 不得替代证据闭合，也不得被视为通过条件。

## 9. 明确不主张的事项与关闭证据

本文不主张：已选定 Phase 2/服务端后端；`SQLiteDurabilityProfile-V1` 已具备运行时符合性；COC 或 JF-10 已冻结；签发者/签名/密钥生命周期已定；共识成员或 quorum 已定；跨数据库原子性已实现；断电持久性已证明；多进程线性化已证明；生产备份/恢复已证明；RPO/RTO 已承诺；或 Owner 已接受。

要把证据必需项改为 PASS，证据包必须固定精确代码/配置/后端和测试环境；提供 prepare、commit、flush、checkpoint、副本应用和恢复激活前/中/后的可复现崩溃切点；包含重复/并发请求及摘要不匹配；验证读取路径和副本滞后；恢复 Fence 前备份并证明不复活；保留原始日志/结果；并记录适用 Owner（D/E/F/G/I）的接受与各受影响边界的物理存储一致性证据（Owner A–I 之外无第十 Owner）。

### 当前源代码差异，必须显式处置

逻辑一致性风险在于，Storage 本地 canonical_forget_fences 及本地生成的序列值不得成为独立的逻辑 Fence 权威来源。同样，事件存储本地的 forget_fence 投影或 next_seq 机制不得独立建立 canonical Fence 权威。这些问题受逻辑权威与物理持久化分离原则约束：D 始终是唯一逻辑 Fence/Cursor 签发者，Storage 与事件存储仅承担各自的持久化和投影契约责任。物理投影的存在或行为本身不能证明其符合逻辑权威契约。

### 现存架构冲突与迁移治理

以下架构冲突仍未解决，MUST NOT 通过本文档将其表述为已关闭：

| 冲突 | 架构层面的差异 | 当前治理状态 |
|---|---|---|
| CF-007 | D 的逻辑原子性与权威要求和 Storage 物理实现之间的差异，包括事务原子性及崩溃、故障切换和恢复证据 | OPEN — 精确责任边界、物理引擎/配置及符合性证据仍未解决 |
| CF-008 | 本地 Forget 抑制与全局 Forget 完成之间的差异，包括清单、屏障、证据关联及恢复证明 | P0 OPEN — D/I/Storage 协作及封闭世界完成证据仍未解决 |
| CF-014 | SQLite 本地存储与 PostgreSQL 服务端存储配置及部署拓扑之间的差异 | OPEN — 代表性工作负载、原子性、高可用性、备份/恢复及运维比较仍未解决 |

现存 Storage 本地 Fence 投影及事件存储本地序列生成的迁移仍属于实现事项，迁移机制尚未决定。权威裁决确定逻辑 Fence/Cursor 的签发责任方，但不代表物理迁移已经完成，也不构成迁移执行授权。物理迁移、引擎/配置选择和整改 MUST 保留各自的冲突与验收门禁，并须另行获得明确授权。迁移 MUST 保留历史权威来源证据；无法验证的记录 MUST NOT 被静默提升为权威记录。本文档不关闭 CF-007、CF-008 或 CF-014 中的任何一项。

### 审查处置

- 候选源文档完整性：提交审查。
- Owner D 逻辑权威接受：D 逻辑 Fence/Cursor 单一签发者决定已按 §6.4 条目 1 记为 DECIDED；其余 D 所有的 canonical commit、准入及发布契约接受仍为 PENDING。
- Storage 物理执行符合性及 Owner A 证据包协调/验收治理：PENDING。
- Owner I 独立授权接受及 D/I 治理下的物理存储符合性证据：PENDING。
- E / G 消费方接受：其事务和可见性边界受影响时 PENDING。
- CF-007：OPEN；CF-008：P0 OPEN；CF-014：OPEN。
- 物理迁移与整改：NOT COMPLETED；需要另行授权。
- Normative approval：NOT CLAIMED。
- Runtime/validator 变更：NONE。
- 本文不授权合并、Issue 关闭、实现或生产启用。


## 原子生产者准入、Fence 与发布补充条款——候选契约（2026-11-30）

**状态：候选补充条款——D 签发者子集已按 §6.4 条目 1 记为 DECIDED；其余接受仍待定。**

本补充条款不覆盖或修改文档 frontmatter 中的状态（`Draft/Unverified`）。本条款定义所要求的一致性契约，不代表实现已经验证。D 签发者子集现为 `DECIDED`；其余补充条款契约、Owner E/I 接受（附物理存储一致性证据）、整改与证据仍为候选。

### 核心原子性与权威验证指针

核心原子性、权威验证、线性化与可见性要求统一定义于 §§2.1–2.4.2。本补充条款不建立并行事务或发布状态机；以下内容仅记录实现偏差、迁移/整改、证据映射及接受状态。

### D/I 权威验证与 Storage 原子协调协议

D/I 签发与验证边界以 §§2.2、2.4.2 及 §6.4 条目 1 为准：D 独占 Fence/Cursor 签发权，I 独立签发 PermissionEpoch，Storage 仅持久化并执行所提供的权威值，不签发二者。本节不覆盖或改变 §2.4.1 的统一发布门禁；协议接受与实现证据仍须独立验证。

### 已知实现偏差整改计划

以下实现偏差必须在实现验收前完成整改：

**1. Storage 本地 canonical Fence 投影与序列生成**

- 移除任何独立建立或推进规范逻辑 Fence 权威的行为。
- 将 Storage 路径调整为验证并原子持久化由 D 签发的 Fence 值。
- 对冲突、陈旧或非权威输入直接拒绝，不得静默修复。
- 保留事务级串行化与回滚保证。
- 增加迁移和恢复测试，证明现有记录不会被重新解释为新签发的权威记录。

**2. 事件存储本地 Fence 投影与序列生成**

- 移除 `forget_fence` 和 `next_seq` 中本地生成逻辑序列权威的行为。
- 仅从 D 获取 Fence/Cursor 值。
- 在发布前独立验证由 I 签发的 PermissionEpoch。
- 将输入的权威值与关联记录原子持久化。
- 为现有本地生成的序列值定义明确迁移方案；不得静默将其提升为 D 签发的权威值。
- 验证崩溃恢复、并发准入、回滚和陈旧权威拒绝。

迁移必须保留历史证据，识别无法确定权威来源的记录，并防止未经验证的记录被静默接受为权威记录。

### SC-04/05/06/10/12/13/17/18 证据闭环映射

以下八项检查全部保持 `EVIDENCE_REQUIRED`，在对应证据包完成持久化并可供独立审查之前，必须继续返回 `FAIL`。

| 检查项 | 必需的证据闭环 |
|---|---|
| SC-04 | 准入和发布期间崩溃；原子回滚证据 |
| SC-05 | 持久化刷盘与重启恢复证据 |
| SC-06 | 并发 Fence 验证与发布线性化证据 |
| SC-10 | 多副本顺序与收敛证据 |
| SC-12 | 陈旧 Fence 和 PermissionEpoch 拒绝证据 |
| SC-13 | 快照恢复与权威来源保留证据 |
| SC-17 | 崩溃及恢复场景下的回滚和重放抵抗证据 |
| SC-18 | 多副本及备份恢复场景下的反回退与防回滚证据 |

每个证据包必须包含测试流程、环境及版本标识、可复现的执行结果、相关日志或持久化快照、失败场景结果，以及可供审查者验证的工件引用。

仅有单元测试通过、源码检查、模拟结果或实现方声明，不足以关闭上述检查项。

**验收边界：** 本补充条款仅在 Owner D、E、I 对其**剩余范围**明确接受（并附 D/I 治理下的物理存储一致性证据；Owner A–I 之外无第十 Owner）后成为规范性契约。D 签发者子集已按 §6.4 条目 1 记为 `DECIDED`；其余接受、实现声明、整改与八项证据门禁保持既有候选与验证状态。

## 10. Owner 裁决引用——逻辑 Fence/Cursor 权威与 FTS5 准入（2026-12-01）

逻辑 Fence/Cursor 签发权威与 FTS5 准入的唯一权威决策记录维护于 §6.4：

- 逻辑 Fence/Cursor 单一签发者：§6.4 Entry 1。
- FTS5 external-content index 准入及升格条件：§6.4 Entry 2。

本节仅作为导航指针，不构成独立裁决，不改变任何 checkpoint 的证据裁定，也不授权超出 §6.4 决策记录的实现声明。

任何实现、迁移、证据闭合或升格声明，仍必须独立满足相应 checkpoint 和证据要求。

## 实现映射

该映射标识已验证的存储、权威性、提交和准入入口，不对未经验证的后端一致性作出确认。

| 规范关注点 | 契约承载面 | 权威边界 | 符合性状态 |
|---|---|---|---|
| 物理提交与持久化回执 | Storage 物理提交、请求及回执契约 | Owner D 逻辑 Fence/Cursor 权威及 Owner I 独立授权约束下的 Storage 物理执行职责；Owner A 协调一个精确版本的证据包及验收治理 | 契约已定义；实现符合性需要独立验证 |
| SQLite 权威 canonical Fence 投影 | 权威 canonical Fence 注入与持久化契约 | D 提供调用方权威值；Storage 不得独立签发逻辑 Fence | 契约已定义；实现符合性需要独立验证 |
| 事件存储 Fence 与恢复投影 | 事件存储 Fence 投影与恢复门禁契约 | 投影与恢复职责必须保留 D 签发的逻辑权威 | 契约已定义；实现符合性需要独立验证 |
| Forget Fence 持久化 | Forget Fence 持久化与读取契约 | 持久化必须保留逻辑权威方提供的权威 Fence | 契约已定义；实现符合性需要独立验证 |
| Canonical commit 身份 | Canonical commit 身份与引用契约 | Owner D 负责 canonical identity、version/lifecycle、commit cursor 和 canonical-change identity；Owner B 仅负责 ActorRef/ScopeRef 稳定类型及域引用语义 | 契约已定义；实现符合性需要独立验证 |
| Producer admission 与发布门禁 | Producer admission、最终发布门禁与 canonical commit 签发契约 | Owner D 负责 producer admission ledger、admission barrier 与 canonical publication eligibility（D 最终 Fence/注册裁定与 PublicationReceipt 语义）；Owner E 负责 Accepted receipt、compiler state、compiler 内部 admitted-work lifecycle 和 compile intent；Owner I 负责独立策略域授权、PermissionEpoch 与 JF-10 协调者决策权威；Coordinator 提交持久化终态决策，Storage 依据 §2.4 提供经约定的物理可见性指针门控与持久化回执 | 契约已定义；实现符合性需要独立验证 |
| Memory 发布与幂等性 | 版本准备、发布与幂等性解析契约 | Owner A–I 责任模型内的发布与幂等性职责 | 契约已定义；实现符合性需要独立验证 |

## 偏差

D 是逻辑 Fence/Cursor 的唯一签发者（DECIDED）。FTS5 状态为 TO_VALIDATE，而非 DECIDED。

| 规格陈述 | 治理状态（权威决策 / 实现观察） | 偏差类别（NONE / PARTIAL / DIVERGENT） | 依据 |
|---|---|---|---|
| D 是逻辑 Fence/Cursor 的唯一签发者；Storage 仅投影 D 签发的权威状态 | DECIDED 目标（非实现现状声明）：D 仍是逻辑 Fence/Cursor 的唯一签发者；Storage MUST 仅持久化/投影 D 签发的权威状态，并受 I 的独立授权约束。缺失或过期的权威状态 MUST fail closed。物理迁移/整改：NOT COMPLETED；实现符合性：TO_VALIDATE；需要另行授权。 | NONE | Owner Ruling 2026-12-01；权威 canonical Fence 注入与持久化契约；D 始终是唯一逻辑 Fence/Cursor 权威来源。 |
| 物理提交与回执必须具备原子持久化能力 | 实现观察：Storage 提供提交与回执抽象；后端持久化能力尚未得到验证 | PARTIAL | 物理提交、提交请求与持久化回执契约；Storage 持久化职责。 |
| Forget Fence 投影必须防止回滚和未授权可见性 | 实现观察：Event Store 提供投影、命名空间 Fence 检查及恢复门控 | PARTIAL | 事件存储 Fence 投影、命名空间隔离与恢复门禁契约；保留 D 签发的逻辑权威。 |
| FTS5 搜索后端在全部检查点闭环前保持 TO_VALIDATE | 实现观察：TO_VALIDATE；尚无 SC-04..SC-18、TAB-G1..G5 或 Forget 擦除一致性的符合性证据 | PARTIAL | NOT VERIFIED |
| Canonical Commit 与准入机制参与发布控制 | 实现观察：已提供 Canonical Commit 验证与发布门控 | PARTIAL | Canonical commit 身份契约；Producer admission 与最终发布门禁契约；D 签发的逻辑权威保持唯一。 |

## 未实现项

FTS5 在所有指定检查点及 Forget 擦除一致性条件完成验证之前，均不得视为已验收。

| 项 | 未实现原因 | 缺口 Owner | 阻塞里程碑 |
|---|---|---|---|
| SC-04..SC-18 范围内的 FTS5 符合性验证 | 尚无经过验证的测试或验收证据 | Architecture Owner | MO-4 |
| TAB-G1..G5 范围内的 FTS5 符合性验证 | 尚无经过验证的测试或验收证据 | Architecture Owner | MO-4 |
| FTS5 Forget 擦除一致性验证 | 尚无证据证明索引及持久化表示中的数据均已完整擦除 | D | MO-4 |
| 后端崩溃恢复、断电、恢复与生产耐久性验收 | 本文档明确保持 Candidate 状态；尚未确立后端符合性 | Storage 物理执行职责；Owner A 协调精确版本的证据包及验收治理 | MO-4 |

## 责任 Owner

责任归属遵循 Owner Ruling 2026-12-01；实现证据用于标识已验证入口，不代表权威签发职责发生转移。

| 领域 | 责任 Owner | 归属证据 |
|---|---|---|
| 逻辑 Fence 和 Cursor 签发 | D | Owner Ruling 2026-12-01；§6.4 条目 1 |
| Storage 物理事务与 SQLite 投影 | Storage 物理执行职责；Owner A 协调精确版本证据包及验收治理 | Storage 物理执行职责受 Owner D 逻辑 Fence/Cursor 权威及 Owner I 独立授权约束；Owner A 根据 Storage 验收治理记录协调一个精确版本的证据包 |
| Canonical Commit 身份与生命周期 | D | D 负责 canonical identity、version/lifecycle、commit cursor 和 canonical-change identity；责任矩阵将 canonical commit/lifecycle 归属 D |
| Producer admission 与发布门禁 | D / I / E（依据 §2.4 分域；Storage 仅提供物理可见性指针门控） | D 负责 producer admission ledger、admission barrier 与 canonical publication eligibility（D 最终 Fence/注册裁定与 PublicationReceipt 语义）；I 负责独立策略域授权、PermissionEpoch 与 JF-10 协调者决策权威（依据 §2.4 配合 Coordinator 持久化终态决策）；E 负责 Accepted receipt、compiler state、compiler 内部 admitted-work lifecycle 和 compile intent；Storage 提供经约定的物理可见性指针门控与持久化回执，不具备任何领域裁决权威 |
| FTS5 验证与验收 | Architecture Owner | Owner Ruling 2026-12-01 |
| 契约文本与 Candidate 状态 | ARCH_DOC | Owner Ruling 2026-12-01 |

## 架构收敛补充条款——Single-UoW 与 SC-13 Restore Forget Authority Alignment（2026-12-05）

**状态：** 本文提出规范性要求；Owner D、Owner I 及物理存储执行角色的接受与实现证据仍为 OPEN。本文继续保持 Candidate，不声称后端、崩溃/断电、Restore 或生产耐久性符合性。不晋升任何实现或默认值。

### Single-UoW 物理边界

Single-UoW 的规范写集合与权威边界由 §§2.1–2.3 规定。本补充条款仅保留下述操作级读—检—写顺序与验收判据；不另建 Prepare-Hidden 状态机，相关可见性和故障裁决以 §2.4.1 为唯一依据。

强制读—检—写顺序：(1) 绑定 Actor、操作、Digest 和 Scope；(2) 在任何对应 Compile-Outbox 可见前持久化注册 ProducerWork 并递增屏障；(3) 独立读取 D、I 权威 Anchor；(4) 进入串行化边界，在该线性化点重新验证两个权威以及 Scope、目标集、Digest、预期 Head 和领域不变量；(5) 原子提交 Canonical 写入、Head 变更、必要 Lifecycle 记录、Producer/屏障计数、Commit Receipt 和 Outbox Intent；(6) 仅在持久化提交后暴露 Canonical 状态和 Outbox Intent。任何并发 D/I 变更必须先于该写入完成串行化，否则拒绝操作。无法证明时必须 fail closed。

跨资源 Prepared 操作的可见性与崩溃结果统一遵循 §2.4.1：持久化提交决议前不得暴露部分 Canonical Version、Commit Cursor、已接受 Event 或 Outbox Item；未经证明的独立写入不构成 Single-UoW。

提交前任何失败 MUST 回滚 Canonical 写入、Head 移动、Cursor 分配、Event 接受和 Outbox 可见性。ProducerWork/屏障计数必须随 UoW 回滚，或被持久化地终结为 rejected/aborted；回滚操作不消耗 CanonicalCommitCursor。提交后的幂等重试遵循 §2.1；Event 仅在不可变 Payload 身份/Digest 与已提交操作及持久化 Outbox Intent 绑定后才可被 Canonical 接受。Delivery/ACK 不等于 Canonical 接受，也不证明下游已应用或 Forget 已完成。

### D/I 准入与可见性判据

| 要求 | PASS 判据 | FAIL 判据 | 必须后果 |
|---|---|---|---|
| #1130 ProducerWork 准入 | 每个可见 Compile-Outbox Event 都在同一 UoW 中先行建立持久化 ProducerWork 注册及匹配屏障计数 | Event 在注册/计数缺失时可见，或 Producer 未计入时屏障已通过 | 拒绝发布；不得 Canonical 可见 |
| #1132 publish_prepared | 每次成功发布都绑定当前 D/I 证明、准确操作 Digest 和 Single-UoW Commit Receipt | 直接/替代调用绕过 Commit Gate 暴露 Prepared Content | 拒绝发布；Prepared 状态不产生授权 |
| #1133 write_revision | 每个 Canonical Revision 仅在获授权 Single-UoW 内写入，并与当前 D/I 证明、Head 转换和 Receipt 原子关联 | Revision 通过缺少 Commit Authorization 的路径持久化或可见 | 视为 Non-Canonical；不得作为已提交 MemoryVersion 暴露 |
| #1139 Canonical Identity 与 Scope 过滤 | 仅在授权时以 Canonical Identity 返回完整不可变版本；过滤输出具有不同 Non-Canonical View Identity | Scope 过滤、脱敏或部分内容以 Canonical MemoryVersion Identity/Digest 返回 | 拒绝响应；不得作为 Canonical 内容缓存/索引/发布 |

先前证明、Prepared 状态、本地序列、成功的传输 Delivery 或 Storage 本地 Fence Row，均不能替代提交时 D/I 重新验证。证明必须绑定准确操作、Payload Digest、Actor、Scope 和目标集。Storage 串行化点必须阻止陈旧证明与权威更新发生竞态。

### SC-13 — Restore Forget Authority Alignment

**权威分工。** Restore MUST 保留备份之外已经形成的权威顺序。D 是逻辑 ForgetOperation 身份/状态以及 ForgetFence Generation/Cursor 的唯一签发者。I 独立签发授权/撤销策略及 PermissionEpoch。Storage 本地 Fence 表、Restore Manifest 和 Backup Metadata 均为只读 Projection/证据；任何一方都不能签发、推进或证明 D 或 I 权威。本地 Fence 库内部自洽不足以证明新鲜度。

**独立单调 Anchor。** Restore 激活前，必须分别从 D 和 I 获取可独立验证的当前单调 Anchor，且各自绑定相关 Brain/Tenant/Namespace 及权威 Lineage。D 覆盖权威 ForgetFence Generation/Target-Set Lineage；I 覆盖 PermissionEpoch/Revocation Lineage。二者 MUST 保持独立，不得从对方、Storage 序列或待恢复 Backup 推导。Backup 携带最后已知 D/I Anchor 引用及其 Projection 身份/Digest，仅作为比较证据。

**拒绝陈旧或冲突 Backup。** 激活前分别将 Backup 的 D、I 引用与当前权威 Anchor 比较。任一引用落后、缺失、无法验证、属于不同 Lineage/Namespace，或与 Backup Projection 不一致，都必须拒绝激活。若 Backup 声称的 Anchor 超前于或与当前权威冲突，也必须拒绝并要求权威协调；更大的数字不是证明。任一权威不可用或无法证明单调性/Lineage 时，保持非激活并 fail closed。陈旧本地 Projection MUST NOT 通过信任自身最大序列或仅重放自身记录来修复。

**Projection、激活与路径完整性。** 激活前，Storage MUST 验证 Backup Identity、Manifest、Content Digest、D/I Anchor 引用、Fence Projection、Tenant/Namespace、Schema/Format Generation、Restore Target 和解析后的 Storage Path 均指向同一份准确 Artifact 及 Generation。任何不匹配、替换、路径解析歧义或 Metadata/Content 不一致都必须拒绝激活。激活是一个受 Gate 控制的状态转换：经过验证的 Artifact 与 Path Metadata 必须同时生效，或者都不生效。Path/Metadata 更新不能使未经验证的 Backup 激活；Activation Record 不能指向与已校验 Digest/Anchor 不同的 Artifact。

**激活前后抑制 Gate。** 激活前，Restore Target 不可用于 Canonical Read 或 Publication。激活后，在恢复的本地 Fence Projection 尚未针对两个当前 Anchor 完成协调，并证明其覆盖 D ForgetFence Lineage 和 I PermissionEpoch/Revocation Lineage 各自权威 High-Water Mark 之前，该 Projection 仍不具权威性。此 Gate 满足前，所有受影响操作 MUST 持续被围栏：首次 Read、Retrieval/Search 结果暴露、Compile/Publication、Index/Projection 物化，以及 Context Assembly/Delivery。已激活但尚未协调的 Target 上同样禁止任何 Canonical Mutation：Revision 写入、Aggregate Head 变更、Lifecycle 迁移、删除、ProducerWork/Outbox 发射与管理性写入；只有为建立双权威覆盖所必需的隔离 Recovery 与 Reconciliation 操作可以作用于该 Target。该限制在激活后立即生效，且**早于任何人工重新投影、重建、缓存预热或操作员触发的协调**。后续人工 Projection 不能追溯性地使此前暴露变安全。

**确定性结果。** SC-13 PASS 必须同时满足：获取两个独立当前 Anchor；Lineage/Namespace 匹配；Backup 引用不陈旧且无冲突；Artifact/Path/Metadata 身份一致；激活与已验证 Path Metadata 原子绑定；双权威 Projection 覆盖得到证明前持续阻断暴露。SC-13 FAIL 包括 Anchor 缺失/不可验证、引用陈旧或冲突、仅依赖本地自检、Artifact/Path 不匹配、部分激活，或双权威对齐前发生暴露。FAIL 意味着拒绝/隔离 Restore、保持 Read/Publication 禁用，并要求 Owner D、Owner I 权威协调（分别保留 Owner D 的逻辑 Fence/Cursor 权威与 Owner I 的独立授权权威）及物理存储执行角色恢复证据。禁止回退到本地生成序列。

**接受与证据仍为 OPEN。**
- **Owner D：** 确认 D Anchor 身份、Scope/Lineage 语义、ForgetFence High-Water 证明及协调判据。
- **Owner I：** 确认独立 PermissionEpoch/Revocation Anchor、Scope/Lineage 语义及协调判据。
- **物理存储执行角色：** 以可复现证据证明原子激活/Path Metadata 绑定、陈旧/冲突拒绝、崩溃/断电恢复、Backup/Restore 行为及 fail-closed Gate。
- **Architecture Governance：** 解决跨 Owner 冲突、记录接受并授权状态晋升。所有必要 Owner 接受且证据经独立审查前，SC-13 保持 OPEN，不授权生产耐久性或 Restore 安全声明。

## Bug-07 闭环——独立控制面、锁与追平证明

D 单独签发/推进单调 ForgetFence。Owner I 治理并审计独立防回滚控制面（按 §6.3 在 Phase 1 Local-first 离线模式采用 `LocalHardwareWitness`，在线/多设备模式采用 `CloudExternalWitness`），该控制面在受保护数据库及 Backup/Restore 集合之外锚定每条生效 D Fence。I MUST NOT 签发、推进或修复 D Fence。每个 I Anchor 绑定经认证的 D 签发者/Lineage、租户、分区、精确目标范围、目标集摘要、D Fence 引用、Profile 身份、完整性及审计时间，并独立于待恢复数据库中的任何序列。

Forget 推进、Restore，以及可能暴露同一目标的重建/写入，都按 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 串行化。租约绑定持有者、范围与到期时间；每次受保护提交/暴露都校验租约有效。到期/崩溃不得解除拒绝屏障。接管者隔离陈旧持有者，重新读取 D、I Anchor，协调在途工作并验证投影覆盖后，才可释放资源。

Restore/崩溃恢复后，Storage MUST 应用截至已验证 D 高水位的每条生效 D Forget 指令，独立比较 I Anchor，协调恢复的 Fence 与已登记派生/副本视图，并在服务前生成追平证明。证明绑定制品/Restore 身份、租户/分区/范围摘要、D 高水位、I Anchor/高水位、已应用操作区间、目标/投影覆盖摘要、零未解决目标、验证者及时间。针对其他制品、范围或目标集摘要的证明无效。

当当前生效的 Owner I Witness Profile（离线 `LocalHardwareWitness` 或在线/多设备 `CloudExternalWitness`）不可用、损坏、回滚、不完整或不可验证，或任一受治理备份类别缺少有限正数且有目录证据背书的保留上限（或在经 Owner D 与 Owner I 显式联合批准后违反**待联合批准**候选不等式 `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` 且 `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`（SSOT-6 四变量不等式，见 `01-system-architecture/system-boundaries.md` §14.1，Owner G `FGT_FAM_09` + Owner I 治理））时，Storage MUST 拒绝 Restore 激活，并对受影响读取、写入、发布、索引重建及交付 fail closed。Backup 本地计数器、本地 Fence 行、缓存及人工覆盖均不可替代。FTS5 与所有索引均为可丢弃的单向投影，仅可在当前 Fence 过滤后重建。物理擦除仍是独立介质级结果，不得从抑制、索引清理或追平推断。

## Bug-02 Local-first 一致性预算叠加约束（架构级）

本节记录系统级预算契约。本文件仍是物理存储候选契约，不宣称后端实现符合性，也不改变权威层级。系统级规范门槛见 `01-system-architecture/system-boundaries.md` §16。

| 预算 | 物理存储关注点 | 唯一最终裁决 Owner | 必需证据/门控 |
|---|---|---|---|
| B1 规范写入持久性 | 规范写入的持久提交与回执 | Owner D | 100% 持久化确认；未确认写入为零；回执缺失/不完整时拒绝成功 |
| B2 跨分区快照 | 所有参与分区的物理可用性及切面证据 | Owner D | 按 §§15.6–15.8 满足完整参与方集合及共同切面证明；`max_snapshot_assembly_wait` 配置和计时语义完全遵循 §15.7 |
| B3 派生索引追平 | 相对规范进度的物理/索引投影滞后 | Owner F | 显式有限正数 `max_watermark_lag`；超限不得作为新鲜/规范数据提供 |
| B4 Forget 防回滚 | Fence 投影、恢复顺序及抑制可见性 | Owner I | 零暴露；I 控制面可达且校验通过；D/I 权威分工与规范 ForgetFence 权威遵循上文 Bug-07 闭环条款 |
| B5 离线/重启恢复 | 重放/恢复后的证据与就绪状态 | Owner A（仅就绪协调） | 证据完整率达到 100%，包括全部参与分区游标、Forget 追平证明及待决提交三态证据，并在显式有限正数 `max_recovery_convergence_duration` 毫秒内完成 |

### Fail-closed 检查表（FC-01–FC-07）

- **FC-01：** 规范写入没有完整持久回执 => 拒绝；不得确认成功。
- **FC-02：** `max_snapshot_assembly_wait` 配置不满足 system-boundaries §15.7 的规范校验要求 => 在快照组装开始前拒绝。
- **FC-03：** 参与分区/游标缺失、共同切面证明缺失，或未能在 §15.7 预算内完成组装 => 拒绝；不得返回部分视图。
- **FC-04：** `max_watermark_lag` 缺失/非法/非有限/非正数/无界，或实测水位差超限 => 标记滞后并拒绝新鲜度敏感使用。
- **FC-05：** I 控制面失败、不完整或不可验证，或暴露大于零 => 拒绝受影响读取、发布和恢复；遵循 Bug-07 闭环条款。
- **FC-06：** 恢复时限无效/无界或恢复证据低于 100% => 保持未就绪。证据集合必须包含全部参与分区游标、Forget 追平证明和待决提交三态证据。
- **FC-07：** 恢复超过截止时间 => 保持未就绪并拒绝依赖就绪态的操作。

### 权威分配与依赖方向

Owner A–I 之外不存在 Storage/Consistency Owner。物理存储执行方依据适用领域契约提供物理事实、持久回执、重放/恢复证据及抑制证据；不得定义领域事实或签发竞争性的规范 Fence/Cursor。Forget 权威分工、独立 I 防回滚控制面及 D 签发 Fence 的追平证明，均由上文 Bug-07 闭环条款规定，本叠加约束不重新定义这些事项。

Owner F 仅只读消费不可变 IndexWatermark 推进事件。上游发布者（Owner D 负责规范提交进度，Owner E 负责已接收事件/派生生产进度）单向发布不可变、单调推进事件。生产者不得读取 F 的内部水位状态，F 不得回调或门控上游发布。

Bug-02 仅定义架构级预算与权责。Bug-04 负责具体游标协议；Bug-07 负责具体遗忘控制面；Bug-08 负责具体跨权威事务与崩溃恢复。本责任划分不修改 Bug-08 自身契约，也不授权修改 §15.8 所列 Prepare-Hidden/Bug-08 非目标；Prepare-Hidden 的现行权威规则仅见 §2.4.1–§2.4.2。本节不规定实现算法、Schema、后端参数或代码。
