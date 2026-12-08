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
- 源版本：d391cad8a7f434286ffa5ce200f4236475f1f363
- 对应英文：[Five-Domain Physical Consistency and Lock Order](../../en/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**权威与范围：** `10-storage-consistency/` 下的配套物理一致性规范，追踪 Issue #3132（关联 #1867、#3102）；对 `storage-physical-consistency-contract.md` 进行系统扩充而不改动该既有文件，并严格遵循 V3 OD-01 的 Phase 1 单文件 `brain.sqlite` 与统一 `SqliteUnitOfWork` 冻结约束。

## 1. 五大存储域与 Phase 1 / Phase 2+ 物理布局

记忆平台在五个逻辑/物理存储域上治理状态。依据 **V3 OD-01**，在 **Phase 1（Local-First）** 中，D1（主规范表）、D2（SQLite FTS5）与 D4（Event Store 表）同库部署于单一 `brain.sqlite` 文件，通过统一 `SqliteUnitOfWork` 原子提交（单一物理 WAL 文件）。将 D1 与 D4 拆分为独立数据库文件或异构引擎（如 PostgreSQL + 独立 Event Store）仅适用于 **Phase 2+** 演进阶段。无论哪个阶段，仅 D1 与 D4 具备持久预写权威；D2、D3、D5 均为衍生投影或外部引用载体，严禁覆盖规范真值或复活已遗忘状态。

| 域编号 | 存储域 | Phase 1（V3 OD-01）部署 | Phase 2+ 部署 | 持久化角色与一致性级别 |
|---|---|---|---|---|
| **D1** | 主规范存储 | `brain.sqlite`（`SqliteUnitOfWork`） | 独立主库（如 PostgreSQL） | 规范记忆、`commit_watermark`、`forget_fence_generation` 与 Outbox 权威（Phase 1 SQLite：ACID、`WAL`、`synchronous=FULL`、`foreign_keys=ON`；Phase 2+：后端等价的 ACID、持久提交与引用完整性） |
| **D2** | 词法索引（FTS5） | 同库部署于 `brain.sqlite` | 同库或独立词法引擎 | 按 `commit_watermark` 与 `forget_fence_generation` 同步的衍生投影；可由 D1 重建 |
| **D3** | 向量分片索引 | 独立本地向量分片/索引 | 分布式向量分片 | 受 `forget_fence_generation` 门控的异步衍生投影；必须过滤/丢弃过期或已遗忘条目 |
| **D4** | Event Store | 同库部署于 `brain.sqlite`（`SqliteUnitOfWork`） | 独立 Event Store 数据库 | 源 Event 写入托管与幂等账本权威（Phase 1 SQLite：`BEGIN IMMEDIATE` 与 ACID；Phase 2+：后端等价的 ACID、持久提交与强制幂等约束） |
| **D5** | 外部载体 / Artifact 存储 | 外部文件/备份载体 | 外部对象/备份载体 | 内容寻址不可变引用；载体存在绝不得覆盖 D1 Forget 墓碑 |

## 2. WAL、Checkpoint 与崩溃恢复边界

1. **提交持久化底线：** Phase 1 必须使用统一的 `brain.sqlite`，并启用 `journal_mode=WAL`、`synchronous=FULL` 与 `foreign_keys=ON`；仅当 SQLite WAL 提交帧完成 fsync 且提交返回 `OK` 后，写入才视为持久完成。Phase 2+ 分离部署时，D1 与 D4 必须各自在其后端提供后端无关的等价保证：ACID 事务、提交结果持久落盘（WAL/fsync 或等价持久化语义），以及受强制执行的外键/引用完整性。这些 Phase 2+ 要求属于语义保证，不得解释为要求非 SQLite 后端启用 SQLite 专属 PRAGMA。
2. **Checkpoint 截断安全：** `PASSIVE` 或 `RESTART` WAL Checkpoint 不得截断仍被活跃读快照或在途恢复校验钉住的 WAL 帧。Checkpoint 失败或锁争用不破坏已提交数据，绝不得回滚已提交事务。
3. **D1 提交与衍生投影（D2/D3）之间的崩溃：** 若在 D1 提交 `commit_watermark = W` 后、独立 D3（或 Phase 2+ 独立 D2）投影追平前发生崩溃，启动恢复必须以 D1 为唯一权威，并按最高持久化 `forget_fence_generation` 重放/重建衍生投影至 `W`。衍生域严禁暴露高于 D1 已提交 `commit_watermark` 的条目。对象侧代次字段为 `object_generation`，每个含对象的 D1 记录及其 D2/D3/D5 投影或引用均必须携带该字段；`object_generation` 与 `D1.forget_fence_generation` 必须由 D1 在同一 tenant/partition namespace 内，从同一个单调递增的 ForgetFence 代次序列签发。实现不得将独立的对象局部 revision 计数器与 `D1.forget_fence_generation` 直接比较；若对象另有局部 revision，仍必须保留由同一 D1 ForgetFence 序列签发的 `object_generation`，专用于围栏比较。对于活跃围栏，消费者必须在 `object_generation < D1.forget_fence_generation` 时拒绝该对象；相等不属于“低于”围栏。ForgetFence 可见性比较必须限定在目标对象适用的 ForgetFence 作用域内；消费者不得因其他无关对象的 Forget 操作或分区全局高水位而错误拒绝该对象。同一对象若在 Forget 后重建，其新的 `object_generation` 必须严格大于适用的 ForgetFence 代次。若 `object_generation` 或围栏值缺失、格式错误或 namespace 存在歧义，必须 Fail-closed；实现不得以分片本地代次、`commit_watermark`、时间戳或到达顺序替代该比较。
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
| `SC-5D-01` | `brain.sqlite` 中 D1 提交 Forget 围栏 `G+1` 后、D3 向量分片清除目标前发生崩溃 | D3 必须在同一 tenant/partition namespace 且来自 D1 同一个单调递增 ForgetFence 代次序列时（不得将独立的对象局部 revision 与 D1 围栏直接比较），当目标 `object_generation < D1.forget_fence_generation`（此处为 `< G+1`）时立即 Fail-closed 拦截。可见性比较必须限定在目标对象适用的 ForgetFence 作用域内；其他无关对象的 Forget 操作或分区全局高水位不得导致错误拒绝该目标。同一对象若在 Forget 后重建，其新的 `object_generation` 必须严格大于适用的 ForgetFence 代次。D3 已持久化的 `forget_fence_generation >= G+1` 仅证明围栏已传播，不得替代逐对象比较。后台对账必须收敛 D3；代次或围栏数据缺失/有歧义时必须保持不可读；零复活。 |
| `SC-5D-02` | 存在活跃读快照时 `brain.sqlite` WAL Checkpoint 期间断电 | WAL 恢复后 `SqliteUnitOfWork` 已提交状态完整；零撕裂页；活跃快照一致性不被破坏。 |
| `SC-5D-03` | D4 写入与 D1 Forget 传播并发执行（Phase 1 `SqliteUnitOfWork` 或 Phase 2+ 分离存储） | 双方遵循 `D4 -> D1 -> D2 -> D3 -> D5` 秩序（或 Outbox 解耦）；零 AB-BA 死锁。 |
| `SC-5D-04` | Phase 2+ 中 D1 与 D4 独立提交，且恰有一侧成功 | 单一所有权恢复协调者仅可在遇到不可重试的永久错误或显式重试配额耗尽后，才能将任一路径声明为最终放弃/失败；其所有权必须受操作幂等键与租约围栏约束，以防与重试并发竞争。(a) **D1 成功 / D4 失败：** D1 必须将已持久化结果保留为不可读的 `PENDING_D4`；任何 D1 规范读或 D5 引用均不得暴露该 Artifact。必须使用相同 operation/idempotency key 对 D4 幂等重试。若重试成功，则仅当恢复流程确认两个存储均存在匹配的持久化结果后，操作才可以变为可见；每个存储内部的本地可见性转换必须在该存储自身事务中原子完成；重试配额耗尽不得直接等同于 D4 确定未提交（例如提交确认丢失）。写入 D1 终止补偿/墓碑前，单一恢复协调者必须先使用相同幂等键核验 D4 的持久化结果，或在 D4 落盘持久终止围栏/中止记录。若 D4 已提交，双方必须通过幂等补偿/中止记录收敛，并阻止过期协调者或迟到重试重新提交。若最终放弃，则必须写入幂等 D1 补偿/墓碑以移除待处理规范可见性，再将所有未引用 D5 Artifact 标记为可由 GC 回收。(b) **D4 成功 / D1 失败：** D4 必须将其已持久化源 Event/幂等记录保留为 `PENDING_D1`；不得发布 D1 规范引用，也不得使 D5 可读。恢复流程必须依据 D4 持久记录幂等重试 D1；成功后对账至已提交可见状态。重试配额耗尽不得直接等同于 D1 确定未提交（例如提交确认丢失）。写入 D4 终止补偿/中止记录前，单一恢复协调者必须先使用相同幂等键核验 D1 的持久化结果，或在 D1 落盘持久终止围栏/中止记录。若 D1 已提交，双方必须通过幂等补偿/中止记录收敛，且终止围栏必须阻止过期协调者及迟到重试重新提交。若最终失败，协调者必须追加幂等 D4 补偿/中止结果，同时保留原始 Event 供审计，并将未引用 D5 Artifact 标记为可由 GC 回收。两个方向均不得回滚或静默丢弃已成功存储的一侧；在 D1 与 D4 均具有匹配的持久化结果之前，D5 Artifact 必须保持未引用且不可见，清理必须幂等。任何补偿操作本身也必须幂等，并且在其持久化效果得到确认、恢复状态持久收敛之前，必须始终允许重试。 |
