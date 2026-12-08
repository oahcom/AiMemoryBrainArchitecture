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
- 源版本：362ed637cfd6bb6048632f0e3502133d904f2bdb
- 对应英文：[Five-Domain Physical Consistency and Lock Order](../../en/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**权威与范围：** `10-storage-consistency/` 下的配套物理一致性规范，追踪 Issue #3132（关联 #1867、#3102）；对 `storage-physical-consistency-contract.md` 进行系统扩充而不改动该既有文件。

## 1. 五大存储域与物理权威边界

记忆平台在五个独立物理存储域上持久化状态。仅域 1（主库 SQLite）与域 4（Event Store SQLite）具备持久预写权威；域 2、域 3、域 5 均为衍生索引或外部引用载体，严禁覆盖规范真值或复活已被遗忘的状态。

| 域编号 | 物理存储域 | 持久化角色 | 真值归属 / 一致性级别 |
|---|---|---|---|
| **D1** | 主库 SQLite 规范存储 | 规范记忆、`commit_watermark`、`forget_fence_generation` 与 Outbox 状态权威 | 单事务强 ACID（`WAL`、`synchronous=FULL`、`foreign_keys=ON`） |
| **D2** | SQLite FTS5 词法索引 | 衍生词法索引（同库或可重建独立投影） | 按 `commit_watermark` 与 `forget_fence_generation` 同步；可由 D1 全量重建 |
| **D3** | 向量分片索引（Vector Shard） | 衍生 ANN/向量嵌入与元数据投影 | 受 `forget_fence_generation` 门控的异步投影；必须过滤/丢弃过期或已遗忘条目 |
| **D4** | Event Store SQLite | 源 Event 写入托管与幂等账本权威 | 单事务强 ACID（`BEGIN IMMEDIATE`、`WAL`、`synchronous=FULL`、`foreign_keys=ON`） |
| **D5** | 外部载体 / Artifact 存储 | 按摘要与溯源元数据引用的外部 Blob/文件/备份载体 | 内容寻址不可变引用；载体存在绝不得覆盖 D1 Forget 墓碑 |

## 2. WAL、Checkpoint 与崩溃恢复边界

1. **提交持久化底线：** D1 与 D4 均必须启用 `journal_mode=WAL`、`synchronous=FULL` 与 `foreign_keys=ON`。仅当 SQLite 事务提交在 WAL 帧落盘后返回 `OK` 时，写入方视为持久完成。
2. **Checkpoint 截断安全：** `PASSIVE` 或 `RESTART` WAL Checkpoint 不得截断仍被活跃读快照或在途恢复校验钉住的 WAL 帧。Checkpoint 失败或锁争用不破坏已提交数据，绝不得回滚已提交事务。
3. **D1 提交与衍生投影（D2/D3）之间的崩溃：** 若在 D1 提交 `commit_watermark = W` 后、D2（FTS5）或 D3（向量分片）追平前发生崩溃，启动恢复必须以 D1 为唯一权威，并按最高持久化 `forget_fence_generation` 重放/重建 D2/D3 至 `W`。衍生域严禁暴露高于 D1 已提交 `commit_watermark` 或低于活跃 Forget 围栏的条目。
4. **外部载体（D5）写入期间崩溃：** 在 D1/D4 提交前落盘的孤立 D5 文件属于未引用垃圾，必须对所有读路径不可见。反之，一旦 D1 写入 Forget 墓碑，即便异步物理清扫尚未完成，D5 引用也必须立即 Fail-closed 禁止读取。
5. **Restore-Fenced 启动边界：** 恢复或崩溃重启时，若任意域的持久化水位或围栏代次与 D1 或外部 Witness 高水位不一致，必须维持 `RESTORE_FENCED`（Fail-closed）直至对账完成。

## 3. 跨库全局锁获取顺序

为消除多域协同操作（编译发布、Forget 传播、恢复对账）中的 AB-BA 死锁，所有多域写入者必须严格按升序获取锁：

`Rank 1: D4 (Event Store) -> Rank 2: D1 (主库 SQLite) -> Rank 3: D2 (FTS5) -> Rank 4: D3 (向量分片) -> Rank 5: D5 (外部载体)`

1. **禁止逆序加锁：** 持有高 Rank 锁（如 D1 或 D3）的执行路径严禁在同一阻塞临界区内获取低 Rank 锁（如 D4 或 D1）。
2. **优先单库事务解耦：** 跨存储域一致性应优先依赖事务性 Outbox 交接与单调 `commit_watermark` / `forget_fence_generation` 围栏，避免跨两个 SQLite 文件长期持有嵌套物理锁。
3. **锁争用 Fail-Closed：** 超过有界 `busy_timeout`（基线 5 秒）必须干净中止并返回 `STORAGE_BUSY_RETRYABLE`，零部分可见写入。

## 4. 可证伪一致性与恢复验收向量

| 向量 ID | 故障 / 并发场景 | 预期结果 |
|---|---|---|
| `SC-5D-01` | D1 提交 Forget 围栏 `G+1` 后、D3 向量分片清除目标前发生崩溃 | D3 读路径通过 `forget_fence_generation >= G+1` 立即拦截目标；后台对账收敛 D3；零复活。 |
| `SC-5D-02` | 存在活跃读快照时 WAL Checkpoint 期间断电 | WAL 恢复后 D1/D4 已提交状态完整；零撕裂页；活跃快照一致性不被破坏。 |
| `SC-5D-03` | D4 写入与 D1 Forget 传播并发执行 | 双方遵循 `D4 -> D1 -> D2 -> D3 -> D5` 锁序（或 Outbox 解耦）；零 AB-BA 死锁。 |
| `SC-5D-04` | D5 外部载体写入后、D4 提交前崩溃 | 未引用 D5 文件对所有规范读不可见，且可由 GC 安全回收。 |
