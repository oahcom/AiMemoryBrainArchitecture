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
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3132"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "五域物理一致性与跨库全局锁序规范中文镜像（#3132）。"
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
    source: "10-storage-consistency/five-domain-physical-consistency-and-lock-order.md"
    en: "docs/en/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md"
    zh-CN: null
---
# 五域物理一致性、崩溃恢复边界与跨库全局锁序规范

- 源规范：[规范性原文](../../../10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)
- 源版本：27aa2ab53e611a070de71f1f2cd60f688c1d3102
- 对应英文：[Five-Domain Physical Consistency and Lock Order](../../en/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**权威与范围：** `10-storage-consistency/` 下的配套物理一致性规范，追踪 Issue #3132（关联 #1867、#3102）；对 `storage-physical-consistency-contract.md` 进行系统扩充而不改动该既有文件，并严格遵循 V3 OD-01 的 Phase 1 单文件 `brain.sqlite` 与统一 `SqliteUnitOfWork` 冻结约束。

## 1. 五大存储域与 Phase 1 / Phase 2+ 物理布局

记忆平台在五个逻辑/物理存储域上治理状态。依据 **V3 OD-01**，在 **Phase 1（Local-First）** 中，D1（主规范表）、D2（SQLite FTS5）与 D4（Event Store 表）同库部署于单一 `brain.sqlite` 文件，通过统一 `SqliteUnitOfWork` 原子提交（单一物理 WAL 文件）。将 D1 与 D4 拆分为独立数据库文件或异构引擎（如 PostgreSQL + 独立 Event Store）仅适用于 **Phase 2+** 演进阶段。无论哪个阶段，仅 D1 与 D4 具备持久预写权威；D2、D3、D5 均为衍生投影或外部引用载体，严禁覆盖规范真值或复活已遗忘状态。

| 域编号 | 存储域 | Phase 1（V3 OD-01）部署 | Phase 2+ 部署 | 持久化角色与一致性级别 |
|---|---|---|---|---|
| **D1** | 主规范存储 | `brain.sqlite`（`SqliteUnitOfWork`） | 独立主库（如 PostgreSQL） | 规范记忆、`commit_watermark`、由 D 签发并由 D1 持久化/执行的 ForgetFence 值（D1 不得自行签发或推进）与 Outbox 状态（Phase 1 SQLite：ACID、`WAL`、`synchronous=FULL`、`foreign_keys=ON`；Phase 2+：后端等价的 ACID、持久提交与引用完整性） |
| **D2** | 词法索引（FTS5） | 同库部署于 `brain.sqlite` | 同库或独立词法引擎 | 按 `commit_watermark` 与针对 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 最新适用的 D 签发 ForgetFence 同步的衍生投影；可由 D1 重建 |
| **D3** | 向量分片索引 | 独立本地向量分片/索引 | 分布式向量分片 | 受针对 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 最新适用的 D 签发 ForgetFence 门控的异步衍生投影；必须过滤/丢弃过期或已遗忘条目 |
| **D4** | Event Store | 同库部署于 `brain.sqlite`（`SqliteUnitOfWork`） | 独立 Event Store 数据库 | 源 Event 写入托管与幂等账本权威（Phase 1 SQLite：`BEGIN IMMEDIATE` 与 ACID；Phase 2+：后端等价的 ACID、持久提交与强制幂等约束） |
| **D5** | 外部载体 / Artifact 存储 | 外部文件/备份载体 | 外部对象/备份载体 | 内容寻址不可变引用；载体存在绝不得覆盖 D1 Forget 墓碑 |

## 2. WAL、Checkpoint 与崩溃恢复边界

1. **提交持久化底线：** Phase 1 必须使用统一的 `brain.sqlite`，并启用 `journal_mode=WAL`、`synchronous=FULL` 与 `foreign_keys=ON`；仅当 SQLite WAL 提交帧完成 fsync 且提交返回 `OK` 后，写入才视为持久完成。Phase 2+ 分离部署时，D1 与 D4 必须各自在其后端提供后端无关的等价保证：ACID 事务、提交结果持久落盘（WAL/fsync 或等价持久化语义），以及受强制执行的外键/引用完整性。这些 Phase 2+ 要求属于语义保证，不得解释为要求非 SQLite 后端启用 SQLite 专属 PRAGMA。
2. **Checkpoint 截断安全：** `PASSIVE` 或 `RESTART` WAL Checkpoint 不得截断仍被活跃读快照或在途恢复校验钉住的 WAL 帧。Checkpoint 失败或锁争用不破坏已提交数据，绝不得回滚已提交事务。
3. **D1 提交与衍生投影（D2/D3）之间的崩溃：** 若 D1 提交 `commit_watermark = W` 后、D3（或 Phase 2+ 独立 D2）投影追平前发生崩溃，启动恢复必须以 D1 为权威并将投影重放/重建至 `W`。依据 Fence/Cursor 单一签发权威契约，逻辑 ForgetFence 代次仅由 Owner D 签发和推进；D1 仅持久化并执行 D 签发的原值，严禁自行签发、递增、重建、替代或重新编号。对象侧 `object_generation` 由 Owner D 从用于围栏比较的同一 D 定义序列签发，并由每个含对象的 D1 记录及 D2/D3/D5 投影/引用携带；D1 仅持久化并执行该值。对每个目标对象，消费者必须依据精确的 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 绑定解析最新适用的 D 签发围栏；digest 标识适用于该对象或其受治理 Lineage 的规范目标作用域/目标集。只能将 `object_generation` 与同一 D 定义 namespace 中该适用围栏代次比较。分区级 generation high-water 仅用于 namespace 来源/边界校验，不得替代目标对象适用围栏的解析。其他对象的围栏或不适用的目标作用域不得拒绝当前对象。不得将独立对象局部 revision 与 ForgetFence 代次比较。对象在 Forget 后重建时，新的 D 签发 `object_generation` 必须严格大于适用围栏。围栏或代次数据缺失、格式错误、不可验证或作用域/namespace 有歧义时必须 Fail-closed；不得以分片本地计数器、存储本地序列、`commit_watermark`、时间戳或到达顺序替代。衍生域不得暴露高于 D1 已提交 `commit_watermark` 的条目，也不得暴露被适用 D 签发围栏拒绝的条目。
4. **外部载体（D5）写入期间崩溃：** 在 D1/D4 提交前落盘的孤立 D5 文件属于未引用垃圾，必须对所有读路径不可见。反之，一旦 D1 写入 Forget 墓碑，即便异步物理清扫尚未完成，D5 引用也必须立即 Fail-closed 禁止读取。
5. **Restore-Fenced 启动边界：** 恢复或崩溃重启时，若任意域的持久化水位或围栏代次与 D1 或外部 Witness 高水位不一致，必须维持 `RESTORE_FENCED`（Fail-closed）直至对账完成。

## 3. 全局锁获取顺序（Phase 1 逻辑域序与 Phase 2+ 跨库锁序）

为消除多域协同操作（编译发布、Forget 传播、恢复对账）中的 AB-BA 死锁，所有多域写入者必须严格按升序获取域/表锁：

`Rank 1: D4 (Event Store) -> Rank 2: D1 (主规范存储) -> Rank 3: D2 (FTS5) -> Rank 4: D3 (向量分片) -> Rank 5: D5 (外部载体)`

1. **Phase 1 单文件纪律（V3 OD-01）：** Phase 1 下 D4、D1、D2 共享单一 `brain.sqlite` 与 `SqliteUnitOfWork`（单次 `BEGIN IMMEDIATE` 事务，不存在嵌套多 SQLite 文件锁）。该秩序约束 `SqliteUnitOfWork` 内的逻辑表写入顺序以及向独立 D3/D5 资源的交接边界。
2. **Phase 2+ 多库纪律：** 在分离多库部署中，跨存储域一致性必须依赖事务性 Outbox 交接与单调 `commit_watermark` / `forget_fence_generation` 围栏；任何跨多库阻塞临界区必须严格遵循升序秩序，严禁逆序加锁。
3. **锁争用 Fail-Closed：** 超过有界 `busy_timeout`（基线 5 秒）必须干净中止并返回 `STORAGE_BUSY_RETRYABLE`，零部分可见写入。

## 4. 可证伪一致性与恢复验收向量

| 向量 ID | 故障 / 并发场景 | 预期结果 |
|---|---|---|
| `SC-5D-01` | Owner D 针对目标作用域签发 Forget 围栏 `G+1` 且 D1 持久化后、D3 清除目标前发生崩溃 | D3 必须依据精确的 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 绑定解析目标对象最新适用的围栏，并且仅将目标 `object_generation` 与同一 namespace 中该 D 签发的围栏代次比较；当 `object_generation < G+1` 时拒绝。D1 仅负责持久化/执行，不得签发或推进代次。其他对象的围栏或不具备目标作用域适用性的分区全局 high-water 不得拒绝该目标。D3 high-water 仅证明传播完成，不得替代逐对象适用围栏比较。重建对象必须具有严格更大的 D 签发 `object_generation`；作用域或代次数据缺失/有歧义时必须保持不可读。后台对账必须收敛 D3；零复活。 |
| `SC-5D-02` | 存在活跃读快照时 `brain.sqlite` WAL Checkpoint 期间断电 | WAL 恢复后 `SqliteUnitOfWork` 已提交状态完整；零撕裂页；活跃快照一致性不被破坏。 |
| `SC-5D-03` | D4 写入与 D1 Forget 传播并发执行（Phase 1 `SqliteUnitOfWork` 或 Phase 2+ 分离存储） | 双方遵循 `D4 -> D1 -> D2 -> D3 -> D5` 秩序（或 Outbox 解耦）；零 AB-BA 死锁。 |
| `SC-5D-04` | Phase 2+ 中 D1 与 D4 独立提交，且恰有一侧成功 | 单一所有权恢复协调者仅可在不可重试的永久错误或显式重试配额耗尽后声明最终失败。其租约必须携带针对该恢复操作严格单调递增且持久化的 `fencing_epoch`，并由持久化、线性化的租约权威分配，而不得由协调者进程自行生成；每次新协调者任期都必须推进 epoch，严禁复用或回退。后继协调者执行恢复变更前，D1 与 D4 必须分别持久化并推进当前接受的 epoch。租约权威在两个存储均确认接受该 epoch 前不得激活后继任期；任一存储无法接受或无法验证当前租约时，恢复变更必须 Fail-closed。D1 与 D4 的每一次 `commit`、`compensation` 和 `abort` 事务都必须在同一事务中与状态变更原子地校验所提交 epoch 是否等于该存储当前接受的 epoch。过期/缺失 epoch、epoch 权威不可用或无法原子校验时必须 Fail-closed 拒绝。操作幂等键必须绑定租约与 epoch；后继协调者取得更高 epoch 后，过期协调者和迟到重试不得再提交。(a) **D1 成功 / D4 失败：** D1 保留不可读的 `PENDING_D4`；使用相同幂等键和当前 epoch 对 D4 重试。只有两个存储均有匹配持久结果且各自可见性转换原子受 epoch 围栏保护后才可见。重试耗尽不代表 D4 未提交。写入 D1 补偿/墓碑前，必须核验 D4 结果或在 D4 建立持久终止围栏/中止记录，并原子校验当前 epoch。若 D4 已提交，双方通过幂等补偿/中止收敛并阻止陈旧提交。最终放弃时，D1 必须在原子校验 epoch 后写入幂等补偿/墓碑，再将未引用 D5 标记为可回收。(b) **D4 成功 / D1 失败：** D4 保留源 Event/幂等记录为 `PENDING_D1`，不得发布 D1 引用或暴露 D5。使用相同幂等键和当前 epoch 从 D4 持久记录重试 D1。重试耗尽不代表 D1 未提交。写入 D4 补偿/中止前，必须核验 D1 结果或在 D1 建立持久终止围栏/中止记录，并原子校验当前 epoch。若 D1 已提交，双方幂等收敛并阻止陈旧提交。最终失败时，D4 必须追加保留原始 Event 的幂等补偿/中止结果，并原子校验 epoch，再将未引用 D5 标记为可回收。不得回滚/丢弃成功存储的一侧；匹配持久结果形成前 D5 必须不可见；补偿必须幂等、受 epoch 围栏保护并持续可重试直至持久收敛。 |
