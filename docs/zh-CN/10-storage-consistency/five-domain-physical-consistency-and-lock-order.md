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
- 源版本：8faf6e4301a0478acc255e77578cdb8b97dfd1a3
- 对应英文：[Five-Domain Physical Consistency and Lock Order](../../en/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**权威与范围：** `10-storage-consistency/` 下的配套物理一致性规范，追踪 Issue #3132（关联 #1867、#3102）；对 `storage-physical-consistency-contract.md` 进行系统扩充而不改动该既有文件，并严格遵循 V3 OD-01 的 Phase 1 单文件 `brain.sqlite` 与统一 `SqliteUnitOfWork` 冻结约束。

## 1. 五大存储域与 Phase 1 / Phase 2+ 物理布局

记忆平台在五个逻辑/物理存储域上治理状态。依据 **V3 OD-01**，在 **Phase 1（Local-First）** 中，D1（主规范表）、D2（SQLite FTS5）与 D4（Event Store 表）同库部署于单一 `brain.sqlite` 文件，通过统一 `SqliteUnitOfWork` 原子提交（单一物理 WAL 文件）。将 D1 与 D4 拆分为独立数据库文件或异构引擎（如 PostgreSQL + 独立 Event Store）仅适用于 **Phase 2+** 演进阶段。无论哪个阶段，仅 D1 与 D4 具备持久预写权威；D2、D3、D5 均为衍生投影或外部引用载体，严禁覆盖规范真值或复活已遗忘状态。

| 域编号 | 存储域 | Phase 1（V3 OD-01）部署 | Phase 2+ 部署 | 持久化角色与一致性级别 |
|---|---|---|---|---|
| **D1** | 主规范存储 | `brain.sqlite`（`SqliteUnitOfWork`） | 独立主库（如 PostgreSQL） | 规范记忆、`commit_watermark`、`forget_fence_generation` 与 Outbox 权威（ACID、`WAL`、`synchronous=FULL`、`foreign_keys=ON`） |
| **D2** | 词法索引（FTS5） | 同库部署于 `brain.sqlite` | 同库或独立词法引擎 | 按 `commit_watermark` 与 `forget_fence_generation` 同步的衍生投影；可由 D1 重建 |
| **D3** | 向量分片索引 | 独立本地向量分片/索引 | 分布式向量分片 | 受 `forget_fence_generation` 门控的异步衍生投影；必须过滤/丢弃过期或已遗忘条目 |
| **D4** | Event Store | 同库部署于 `brain.sqlite`（`SqliteUnitOfWork`） | 独立 Event Store 数据库 | 源 Event 写入托管与幂等账本权威（`BEGIN IMMEDIATE`、ACID） |
| **D5** | 外部载体 / Artifact 存储 | 外部文件/备份载体 | 外部对象/备份载体 | 内容寻址不可变引用；载体存在绝不得覆盖 D1 Forget 墓碑 |

## 2. WAL、Checkpoint 与崩溃恢复边界

1. **提交持久化底线：** Phase 1 单一 `brain.sqlite` 必须启用 `journal_mode=WAL`、`synchronous=FULL` 与 `foreign_keys=ON`；Phase 2+ 分离部署下 D1 与 D4 各自独立维持该持久化底线。仅当事务提交在 WAL 帧落盘后返回 `OK` 时，写入方视为持久完成。
2. **Checkpoint 截断安全：** `PASSIVE` 或 `RESTART` WAL Checkpoint 不得截断仍被活跃读快照或在途恢复校验钉住的 WAL 帧。Checkpoint 失败或锁争用不破坏已提交数据，绝不得回滚已提交事务。
3. **D1 提交与衍生投影（D2/D3）之间的崩溃：** 若在 D1 提交 `commit_watermark = W` 后、独立 D3（或 Phase 2+ 独立 D2）投影追平前发生崩溃，启动恢复必须以 D1 为唯一权威，并按最高持久化 `forget_fence_generation` 重放/重建衍生投影至 `W`。衍生域严禁暴露高于 D1 已提交 `commit_watermark` 或低于活跃 Forget 围栏的条目。
4. **外部载体（D5）写入期间崩溃：** 在 D1/D4 提交前落盘的孤立 D5 文件属于未引用垃圾，必须对所有读路径不可见。反之，一旦 D1 写入 Forget 墓碑，即便异步物理清扫尚未完成，D5 引用也必须立即 Fail-closed 禁止读取。
5. **Restore-Fenced 启动边界：** 恢复或崩溃重启时，若任意域的持久化水位或围栏代次与 D1 或外部 Witness 高水位不一致，必须维持 `RESTORE_FENCED`（Fail-closed）直至对账完成。

## 3. 全局锁获取顺序（Phase 1 逻辑域序与 Phase 2+ 跨库锁序）

为消除多域协同操作（编译发布、Forget 传播、恢复对账）中的 AB-BA 死锁，所有多域写入者必须严格按升序获取域/表锁：

`Rank 1: D4 (Event Store) -> Rank 2: D1 (主规范存储) -> Rank 3: D2 (FTS5) -> Rank 4: D3 (向量分片) -> Rank 5: D5 (外部载体)`

1. **Phase 1 单文件纪律（V3 OD-01）：** Phase 1 下 D4、D1、D2 共享单一 `brain.sqlite` 与 `SqliteUnitOfWork`（单次 `BEGIN IMMEDIATE` 事务，不存在嵌套多 SQLite 文件锁）。该秩序约束 `SqliteUnitOfWork` 内的逻辑表写入顺序以及向独立 D3/D5 资源的交接边界。
2. **Phase 2+ 多库纪律：** 在分离多库部署中，跨存储域一致性应优先依赖事务性 Outbox 交接与单调 `commit_watermark` / `forget_fence_generation` 围栏；任何跨多库阻塞临界区必须严格遵循升序秩序，严禁逆序加锁。
3. **锁争用 Fail-Closed：** 超过有界 `busy_timeout`（基线 5 秒）必须干净中止并返回 `STORAGE_BUSY_RETRYABLE`，零部分可见写入。

## 4. 可证伪一致性与恢复验收向量

| 向量 ID | 故障 / 并发场景 | 预期结果 |
|---|---|---|
| `SC-5D-01` | `brain.sqlite` 中 D1 提交 Forget 围栏 `G+1` 后、D3 向量分片清除目标前发生崩溃 | D3 读路径通过 `forget_fence_generation >= G+1` 立即拦截目标；后台对账收敛 D3；零复活。 |
| `SC-5D-02` | 存在活跃读快照时 `brain.sqlite` WAL Checkpoint 期间断电 | WAL 恢复后 `SqliteUnitOfWork` 已提交状态完整；零撕裂页；活跃快照一致性不被破坏。 |
| `SC-5D-03` | D4 写入与 D1 Forget 传播并发执行（Phase 1 `SqliteUnitOfWork` 或 Phase 2+ 分离存储） | 双方遵循 `D4 -> D1 -> D2 -> D3 -> D5` 秩序（或 Outbox 解耦）；零 AB-BA 死锁。 |
| `SC-5D-04` | D5 外部载体写入后、D4 提交前崩溃 | 未引用 D5 文件对所有规范读不可见，且可由 GC 安全回收。 |
