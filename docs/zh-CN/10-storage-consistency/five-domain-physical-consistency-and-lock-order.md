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
- 源版本：0e87f715324fc228916af78e643bc314bb9fa842
- 英文镜像：[Five-Domain Physical Consistency, Crash-Recovery Boundaries, and Global Lock Order](../../en/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**权威与范围：** 本规范位于 `10-storage-consistency/`，追踪 Issue #3132（关联 #1867、#3102）。作为 `storage-physical-consistency-contract.md` 的配套规范（不修改前者），严格遵守 V3 OD-01 Phase 1 单文件 `brain.sqlite` 与统一 `SqliteUnitOfWork` 冻结基线。

## 1. 五存储域与 Phase 1 / Phase 2+ 物理布局

依据 **V3 OD-01**，**Phase 1（Local-First）** 将 D1、D2 与 D4 共置单一 `brain.sqlite` 文件并通过统一 `SqliteUnitOfWork` 原子提交（单 WAL）。D1 与 D4 跨库物理拆分仅适用于 **Phase 2+**。所有阶段仅 D1 与 D4 拥有持久化写前权威；D2、D3、D5 均为派生或外部载体，MUST NEVER 覆盖规范真相或复活已遗忘状态。

| 域 ID | 存储域 | Phase 1（V3 OD-01） | Phase 2+ | 持久性与一致性角色 |
|---|---|---|---|---|
| **D1** | 主规范库 | `brain.sqlite`（`SqliteUnitOfWork`） | 独立主数据库 | 权威规范记忆、`commit_watermark`、D 签发 ForgetFence 持久化/执行（禁止签发或推进）与 outbox 状态（Phase 1：ACID、`WAL`、`synchronous=FULL`、`foreign_keys=ON`；Phase 2+：后端等价 ACID、持久提交与引用完整性） |
| **D2** | 词法索引（FTS5） | 共置 `brain.sqlite` | 共置或独立词法引擎 | 受 `commit_watermark` 与适用 D 签发 ForgetFence 门控的派生词法投影；可由 D1 重建 |
| **D3** | 向量分片索引 | 独立本地向量分片 | 分布式向量分片 | 受适用 D 签发 ForgetFence 门控的异步派生投影；MUST 过滤/丢弃陈旧或已遗忘条目 |
| **D4** | 事件存储 | 共置 `brain.sqlite`（`SqliteUnitOfWork`） | 独立事件存储库 | 权威源事件入口托管与幂等台账（Phase 1：`BEGIN IMMEDIATE` + ACID；Phase 2+：后端等价 ACID、持久提交与强制幂等约束） |
| **D5** | 外部产物/载体 | 外部文件/备份载体 | 外部对象/备份载体 | 内容寻址不可变引用；载体存在绝不覆盖 D1 Forget 墓碑 |

## 2. 持久性、围栏与崩溃恢复边界

1. **提交持久性底线：** Phase 1 MUST 以 `journal_mode=WAL`、`synchronous=FULL`、`foreign_keys=ON` 运行 `brain.sqlite`（仅 WAL fsync 返回 `OK` 后持久）。Phase 2+ 拆分部署下 D1/D4 MUST 提供后端无关等价 ACID、稳定存储持久提交与引用完整性（MUST NOT 对非 SQLite 后端要求 SQLite PRAGMA）。
2. **Checkpoint 安全：** `PASSIVE`/`RESTART` checkpoint MUST NOT 截断仍被活跃读快照或恢复校验钉住的 WAL 帧；checkpoint 争用 MUST NEVER 回滚已提交事务。
3. **单签发者 ForgetFence 与投影追赶：** 若 D1 提交 `commit_watermark = W` 后、独立 D2/D3 追赶前崩溃，启动恢复 MUST 以 D1 为准重放至 `W`。Owner D 是唯一 ForgetFence 与 `object_generation` 签发者（源自同一 D 定义命名空间与序列）；D1 仅持久化/执行 D 签发值，MUST NOT 自行铸造、递增、重建、替代或重编号。各消费方 MUST 按精确 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 解析最新适用围栏，仅在同一 D 命名空间内比较 `object_generation`（分区级高水位仅用于传播/溯源校验，MUST NOT 误拒无关目标；重建对象须具严格更大的 D 签发 `object_generation`）。消费方 MUST NOT 将独立对象局部 revision 与 ForgetFence 代次比较，亦 MUST NOT 以分片本地计数器、存储本地序列、`commit_watermark`、时间戳或到达顺序替代 D 签发代次。缺失、畸形、不可验证或范围/命名空间歧义的围栏/代次 MUST fail closed；派生域 MUST NOT 服务高于 `W` 或被适用围栏拒绝的条目。
4. **外部载体（D5）与恢复围栏启动：** D1/D4 提交前写入的孤立 D5 产物保持不可见；D1 落盘 Forget 墓碑后 D5 引用立即不可读（fail-closed），无需等待异步清理。恢复或崩溃重启时，任一域水位/围栏与 D1 或外部 Witness 高水位不一致 MUST 保持 `RESTORE_FENCED`（fail-closed）直至对账完成。
5. **Phase 2+ 跨库分裂提交恢复与 JF-10 2PC 组合（`fencing_epoch` 与稳定操作身份）：** 当独立 D1 与 D4 依据 `storage-physical-consistency-contract.md` 及 `phase-3.6.2-jf10-cross-authority-recovery-protocol.md`（JF-10 v2）参与跨库提交时，D1 与 D4 作为持久化 2PC 参与者按升序秩（`D4 -> D1`）记录 `Prepare-Hidden` 持久化预备记录与投票，**Owner I 策略域定序器**（JF-10 协调器决策日志）为**唯一持久化 `COMMIT`/`ABORT` 终态决策权威**。执行顺序严格为：(i) D4/D1 持久化 `Prepare-Hidden` 投票 -> (ii) Owner I 定序器落盘唯一 `COMMIT`/`ABORT` 终态决策 -> (iii) D1/D4 执行带 epoch 围栏的幂等收敛（双库确认前 D5 保持隔离）。单主恢复协调器驱动收敛至该 Owner I 决策，且 MUST 持有由持久化线性一致租约权威分配的严格单调持久化 `fencing_epoch`（与 JF-10 `LeaseEpoch` 协同校验，严禁由协调器进程自生成，且 MUST NEVER 覆盖已提交的 Owner I 终态决策）。稳定逻辑操作身份（`PublicationOperationId` + `RequestDigest`，参见 `phase-3.6.2-jf10-cross-authority-recovery-protocol.md`）与协调器任期令牌（`fencing_epoch`）严格区分：未知结果恢复 MUST 复用原 `(PublicationOperationId, RequestDigest)`（严禁铸造新 ID；相同 ID 但摘要或安全绑定元组变更 MUST 作为硬冲突 fail closed）。继任者变更任一存储前，D1 与 D4 MUST 持久化采纳严格更高的 `fencing_epoch`，租约权威在双库确认前 MUST NOT 激活新任期，不可用时 fail closed。每次 D1/D4 `commit`、`visibility_transition`（晋升为可读/公开）、`compensation`、`abort` 事务 MUST 在同一事务内原子校验 `presented_fencing_epoch == store_accepted_epoch`（过期/缺失/无法原子校验均 fail closed；更高活跃 epoch 可无缝续接同一 `(PublicationOperationId, RequestDigest)`）。无论 D1 成功/D4 失败（`PENDING_D4`）或 D4 成功/D1 失败（`PENDING_D1`），在 D1 与 D4 针对同一 `(PublicationOperationId, RequestDigest)` 持有匹配的持久结果前，任一存储及 D5 均 MUST NOT 转为外部可见；活跃协调器以原 `(PublicationOperationId, RequestDigest)` 与当前 `fencing_epoch` 重试失败侧。在 `UNKNOWN` 或单侧成功场景下，恢复 MUST 严格服从 Owner I 定序器终态决策（`COMMIT` 驱动滞后库幂等补齐；`ABORT` 驱动幂等补偿）。仅当不存在 Owner I `COMMIT` 决策且遇不可重试永久错误或重试预算耗尽时才可进入终态 `ABORT`；因耗尽不等于对端未提交，须先核验 Owner I 决策与对端结果或落盘原子 epoch 校验的终态围栏/中止，再追加幂等补偿/墓碑（绝不回滚已成功库），随后未引用 D5 方可进入 GC。

## 3. 跨库全局锁获取顺序

为消除多域写入的 AB-BA 死锁，所有多域写入方 MUST 按严格升序获取锁：

`Rank 1: D4（事件存储） -> Rank 2: D1（主规范库） -> Rank 3: D2（FTS5） -> Rank 4: D3（向量分片） -> Rank 5: D5（外部载体）`

1. **Phase 1（V3 OD-01）：** D4、D1、D2 共用 `brain.sqlite` 单次 `BEGIN IMMEDIATE` `SqliteUnitOfWork`（零嵌套 SQLite 文件锁）；秩序约束逻辑写入顺序及向独立 D3/D5 的交接边界。
2. **Phase 2+ 多存储：** 跨库一致性依托事务性 outbox 交接与单调 `commit_watermark`/`forget_fence_generation` 围栏；任何跨库临界区 MUST 严格遵守升序秩，零逆序加锁。
3. **锁争用 Fail-Closed：** 超过 `busy_timeout`（基线 5 秒）MUST 干净中止并返回 `STORAGE_BUSY_RETRYABLE`，零部分可见性。

## 4. 可证伪一致性与恢复验收向量

| 向量 ID | 故障 / 并发场景 | 预期结果 | 状态 |
|---|---|---|---|
| `SC-5D-01` | D 签发目标围栏 `G+1`、D1 落盘后、D3 清理前崩溃（§2.3） | D3 按 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 拒绝 `object_generation < G+1` 且不误拒无关目标，收敛后零复活 | `NOT RUN` |
| `SC-5D-02` | `brain.sqlite` WAL checkpoint 期间断电且存在活跃读快照（§2.2） | 已提交 `SqliteUnitOfWork` 经 WAL 恢复完整保留，零撕裂页，快照一致 | `NOT RUN` |
| `SC-5D-03` | 并发 D4 入口写入与 D1 Forget 传播（§3） | 严格遵循 `D4 -> D1 -> D2 -> D3 -> D5`（或 outbox 交接），零 AB-BA 死锁 | `NOT RUN` |
| `SC-5D-04` | JF-10 2PC（`Prepare-Hidden` + Owner I 终态决策）下的 Phase 2+ 跨库分裂提交（`PENDING_D4` / `PENDING_D1`）、迟到过期协调器、更高 epoch 接管或摘要/元组冲突（§2.5） | D4/D1 记录持久化 `Prepare-Hidden` 投票，Owner I 定序器持有唯一 `COMMIT`/`ABORT` 终态决策；线性一致 `fencing_epoch` 双库采纳 + 每次 `commit`/`visibility_transition`/`compensation`/`abort` 原子 epoch 校验，即使在最终公开阶段也阻断陈旧协调器；更高 epoch 继任者复用原 `(PublicationOperationId, RequestDigest)` 续接恢复（同 ID 异摘要或安全绑定元组变更按硬冲突 fail closed）；绝不回滚已成功库，双库持久结果匹配前禁止 D1/D4/D5 外部可见。(a) `PENDING_D4`：D1 结果保持不可读，以原 `(PublicationOperationId, RequestDigest)` 与当前活跃 epoch 重试 D4；终态失败前核验 D4 结果或落盘原子 epoch 校验的 D4 终态围栏/中止，再执行幂等 D1 补偿/墓碑并标记 D5 可 GC。(b) `PENDING_D1`：持久保留 D4 源事件与幂等记录且不发布 D1/D5，以原 `(PublicationOperationId, RequestDigest)` 与当前活跃 epoch 重试 D1；终态失败前核验 D1 结果或落盘原子 epoch 校验的 D1 终态围栏/中止，再追加保留原事件的幂等 D4 补偿/中止并标记未引用 D5 可 GC | `NOT RUN` |
