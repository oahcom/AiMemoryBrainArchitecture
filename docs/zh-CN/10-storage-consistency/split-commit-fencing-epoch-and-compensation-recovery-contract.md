---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "Architecture Governance（Owner G 主责；Owner D、Owner I、Owner A 会签；候选契约待 Owner 裁决）"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2027-418；Issue #3459 (SR19-05)；仅为候选提案，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选架构契约；Owner 批准与实现核验尚待完成。"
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
    canonical_status: Non-Canonical
    canonical_scope: "Phase 2+ 拆库提交 fencing_epoch 租约权威、非对称恢复与零回滚补偿候选契约"
    canonical_scope_id: "consistency-recovery/split-commit-fencing-epoch-and-compensation-recovery-contract"
    canonical_scope_keywords:
      - "fencing-epoch"
      - "split-commit"
      - "zero-rollback"
      - "compensation-recovery"
      - "SC-5D-04"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md"
---

# Phase 2+ 拆库提交 Fencing Epoch 租约权威、非对称 PENDING_D1/D4 恢复与零回滚补偿契约（SR19-05 / SC-5D-04）

> **契约状态：** 候选 / 待 Owner 裁决（`Draft`、`Unverified`、`Non-Canonical`、`Informative`）。本规范在 Pure-Arch 边界下定义 Issue #3459（`SR19-05`）的 Phase 2+ 跨库拆仓提交恢复架构，不声称任何运行时实现，且严守既有规范不变量集合 `I-01`–`I-24`（严禁新增 `I-25`）。

- 源规范：[规范性原文](../../../10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md)
- 源版本: 48c8057b6e88fef4ae5db64a481fe005b7cafeb7

## 1. 范围、锚点对齐与两阶段零冲突交付边界

本契约收敛以下锚点中识别的 Phase 2+ 跨库拆仓提交缺口（`SC-5D-04`）：

- `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`（§2.5 与 §4 `SC-5D-04`）
- `10-storage-consistency/storage-physical-consistency-contract.md`（Phase 2+ D1/D4 拆库物理一致性边界）

**Stage 1（本 PR，零碰撞纯增补）：** 新建本独立规范及其 1:1 `docs/en/` 与 `docs/zh-CN/` 双语镜像，不修改任何高冲突既有文件。

**Stage 2（既有重叠 OPEN PR 合入后最小反链）：** 在 `five-domain-physical-consistency-and-lock-order.md` 与 `storage-physical-consistency-contract.md` 中补齐指向本契约的最小指针。

**关联规范不变量：** `I-13`（显式 Scope 与安全绑定隔离）、`I-16`（重试幂等与不重复）、`I-20`（遗忘/墓碑单调不复活）、`I-23` / `I-24`（双语对等与结构对齐）。Phase 1 单文件 `brain.sqlite`（`SqliteUnitOfWork`，V3 OD-01）不受影响。

## 2. 跨层纪元正交隔离

为杜绝跨层概念混用，`fencing_epoch` 与数据面遗忘纪元及授权纪元严格正交隔离：

| 纪元标识 | 签发权威 | 作用域与语义 | 严禁混用约束 |
|---|---|---|---|
| `fencing_epoch` (u64) | $2F+1$ 共识租约权威（Owner G 边界） | Phase 2+ D1/D4 拆库提交协调者写任期 | 严禁替代 `authoritative_forget_fence_generation` 或 `PermissionEpoch` |
| `authoritative_forget_fence_generation` | Owner D（唯一 ForgetFence 签发者，`SR19-02`） | 数据面逻辑遗忘与防复活围栏 | 严禁用于控制协调者选主，亦严禁由 D1/D4 铸造 |
| `PermissionEpoch` / `i_permission_epoch` | Owner I（授权权威） | 安全主体与作用域撤销新鲜度 | 严禁与存储写任期混用 |

## 3. $2F+1$ 租约权威与双库预激活握手

1. **单调纪元分配：** 由持久化、线性一致的 $2F+1$ 共识租约权威分配严格单调递增的 64 位 `fencing_epoch`（$E_{k+1} > E_k$）。任何协调者进程均不得自行铸造、递增或本地推断 `fencing_epoch`。
2. **强制双库预激活握手（`adopt_epoch`）：** 新任协调者在获取纪元 $E$ 的活跃写任期前，必须先在 D1 与 D4 双库完成持久化采纳：
   $$\text{adopt\_epoch}(D1, E) \land \text{adopt\_epoch}(D4, E) \implies \text{activate\_tenure}(E)$$
3. **Fail-Closed 预激活门禁：**
   - 仅当 $E > \text{store\_accepted\_epoch}$ 时，目标库方可接受 `adopt_epoch(store, E)` 并在持久化落盘 $\text{store\_accepted\_epoch} \leftarrow E$ 后返回确认。
   - 若 D1 或 D4 任一侧不可达、持久化失败或已持有更高纪元，`activate_tenure(E)` 必须 Fail-Closed 拒绝并返回 `ERR_TENURE_ACTIVATION_REJECTED`。
   - 在 `activate_tenure(E)` 获确认前，协调者严禁执行任何 `commit`、`visibility_transition`、`compensation` 或 `abort` 写入。

## 4. 事务内严格等式守卫与幂等冲突矩阵

1. **事务内严格等式守卫（严禁 `>=`，严禁应用层 TOCTOU）：**
   - D1 与 D4 的每一笔写事务（`commit`、`visibility_transition`、`compensation`、`abort`）都必须在同一 ACID 事务内原子校验：
     $$\text{presented\_fencing\_epoch} == \text{store\_accepted\_epoch}$$
   - 严禁使用 `>=`（更高纪元必须先经双库预激活握手正式采纳）。
   - 严禁应用层“先查后写”（TOCTOU）。
   - 任何纪元失配、缺失或不可验证均须在事务内 Fail-Closed 中止并返回 `ERR_STALE_FENCING_EPOCH`。
2. **稳定逻辑操作标识与冲突矩阵：**
   - 逻辑操作标识绑定不可变元组 `(PublicationOperationId, RequestDigest, security_binding_tuple)`，与协调者任期 `fencing_epoch` 严格正交。
   - 继任协调者在更高纪元 $E' > E$ 恢复未知结果操作时，必须复用完全一致的 `(PublicationOperationId, RequestDigest, security_binding_tuple)`。

| 相同 `PublicationOperationId` 下的条件 | 存储与协调者强制行为 | 错误码 / 结果 |
|---|---|---|
| `RequestDigest` 与 `security_binding_tuple` 均一致 | 幂等重放 / 恢复续传（`I-16`） | 返回既有持久化结果或在活跃 `fencing_epoch` 下继续恢复 |
| `RequestDigest` 不同 | 硬 Fail-Closed 拒绝；零状态变更 | `ERR_DIGEST_CONFLICT` |
| `security_binding_tuple`（principal、tenant、audience、scope 或策略绑定）漂移 | 硬 Fail-Closed 拒绝（`I-13`）；零状态变更 | `ERR_SECURITY_BINDING_MISMATCH` |
| `presented_fencing_epoch != store_accepted_epoch` | 事务内原子中止；零状态变更 | `ERR_STALE_FENCING_EPOCH` |

## 5. 非对称 `PENDING_D4` / `PENDING_D1` 恢复状态机与零回滚补偿

### 5.1 可见性隔离与零回滚不变量

- 在 D1 与 D4 就同一 `(PublicationOperationId, RequestDigest, security_binding_tuple)` 均持有匹配持久化结果之前，D1、D4 及 D5 外部载体均严禁对外可见或发布。
- **零物理回滚（`I-16`、`I-20`）：** 一旦 D1 或 D4 任一侧已持久化提交记录，恢复流程严禁物理删除或回滚已提交记录；终态中止只能通过前向、纪元围栏保护的幂等墓碑表达。

### 5.2 非对称恢复路径与严格顺序约束

1. **`PENDING_D4`（D1 已提交，D4 未知或失败）：**
   - 保持 D1 记录处于不可读/未发布状态（`UNPUBLISHED_PENDING_D4`），并维持 D5 Recovery Pin 锁定。
   - 在活跃 `fencing_epoch` 下复用原始 `(PublicationOperationId, RequestDigest, security_binding_tuple)` 重试 D4 写入。
   - 若 D4 成功，双侧推进至 `BOTH_COMMITTED` 并释放 D5 Recovery Pin。
   - 进入终态中止（不可重试永久错误或重试预算耗尽）时：
     1. 必须先核验 D4 结果或在 **D4**（失败库）持久化写入 `TERMINAL_ABORT_FENCE(PublicationOperationId, fencing_epoch)`，永久阻断迟到或僵尸重放。
     2. 仅在 `TERMINAL_ABORT_FENCE` 于 D4 持久化落盘**之后**，方可在 **D1**（已成功库）追加幂等前向墓碑 `COMPENSATED_ABORT`。
     3. 迁移至 `FENCED_ABORT_AND_COMPENSATED` 后，方可解锁 D5 Recovery Pin 使未引用 D5 载体进入 GC 候选。
2. **`PENDING_D1`（D4 已提交，D1 未知或失败）：**
   - 持久化保留 D4 源 Event 与幂等账本记录，严禁发布 D1/D5（`UNPUBLISHED_PENDING_D1`）。
   - 在活跃 `fencing_epoch` 下复用原始 `(PublicationOperationId, RequestDigest, security_binding_tuple)` 重试 D1 写入。
   - 若 D1 成功，推进至 `BOTH_COMMITTED` 并释放 D5 Recovery Pin。
   - 进入终态中止时：
     1. 必须先核验 D1 结果或在 **D1**（失败库）持久化写入 `TERMINAL_ABORT_FENCE(PublicationOperationId, fencing_epoch)`。
     2. 仅在 `TERMINAL_ABORT_FENCE` 于 D1 持久化落盘**之后**，方可在 **D4**（已成功库）追加幂等前向记录 `COMPENSATED_ABORT`（保留原始不可变源 Event）。
     3. 迁移至 `FENCED_ABORT_AND_COMPENSATED` 后，方可解锁 D5 Recovery Pin 以供 D5 GC。

### 5.3 D5 Recovery Pin 生命周期

D5 Recovery Pin 在 `INIT`、`PENDING_D4`、`PENDING_D1` 与 `ABORT_FENCING_IN_PROGRESS` 全阶段必须保持锁定；仅允许在持久化进入 `BOTH_COMMITTED` 或 `FENCED_ABORT_AND_COMPENSATED` 终态后解锁。任何提前解锁尝试均须 Fail-Closed 拒绝（`ERR_PREMATURE_D5_PIN_RELEASE`）。

## 6. 混沌验证向量（`SC-5D-04-A`..`H`）

| 向量 ID | 故障 / 对抗场景 | 预期契约结果 | 状态 |
|---|---|---|---|
| `SC-5D-04-A` | 旧主发生 GC 停顿后携带旧 `fencing_epoch` $E$ 迟到写入（继任者已采纳 $E+1$） | D1/D4 在事务内原子拒绝并返回 `ERR_STALE_FENCING_EPOCH`；零撕裂提交 | `NOT RUN` |
| `SC-5D-04-B` | 继任者完成 `adopt_epoch(D1, E+1)`，但 `adopt_epoch(D4, E+1)` 因分区失败 | `activate_tenure(E+1)` 被拒绝（`ERR_TENURE_ACTIVATION_REJECTED`）；继任者零写入 | `NOT RUN` |
| `SC-5D-04-C` | `PENDING_D4`：D1 提交成功、D4 永久失败 | 先在 D4 写 `TERMINAL_ABORT_FENCE`，再在 D1 写幂等 `COMPENSATED_ABORT`；零物理回滚；仅在 `FENCED_ABORT_AND_COMPENSATED` 解锁 D5 | `NOT RUN` |
| `SC-5D-04-D` | `PENDING_D1`：D4 提交成功、D1 永久失败 | 先在 D1 写 `TERMINAL_ABORT_FENCE`，再在 D4 写幂等 `COMPENSATED_ABORT` 并保留原始 Event；零物理回滚 | `NOT RUN` |
| `SC-5D-04-E` | 复用既有 `PublicationOperationId` 但篡改 `RequestDigest` | Fail-Closed 返回 `ERR_DIGEST_CONFLICT`；零状态变更 | `NOT RUN` |
| `SC-5D-04-F` | 复用既有 `PublicationOperationId` 但 `security_binding_tuple` 发生漂移 | Fail-Closed 返回 `ERR_SECURITY_BINDING_MISMATCH`（`I-13`）；零状态变更 | `NOT RUN` |
| `SC-5D-04-G` | 在失败库写入 `TERMINAL_ABORT_FENCE` 后、已成功库写入 `COMPENSATED_ABORT` 前发生二次崩溃 | 更高纪元继任者观测到持久化 `TERMINAL_ABORT_FENCE`，幂等补写 `COMPENSATED_ABORT` 并收敛至 `FENCED_ABORT_AND_COMPENSATED` | `NOT RUN` |
| `SC-5D-04-H` | 后台清理器或异常调用方在 `PENDING_D4`/`PENDING_D1`/`ABORT_FENCING_IN_PROGRESS` 阶段尝试提前释放 D5 Recovery Pin | Fail-Closed 拒绝（`ERR_PREMATURE_D5_PIN_RELEASE`）；D5 保持锁定直至终态 | `NOT RUN` |

## 7. 可证伪验收门禁（纯规范定义）

- **`GATE-SR19-05-01`：** 携带旧 `fencing_epoch` 的僵尸写入在 D1/D4 事务内 100% 被严格等式守卫（`==`）拒绝，零 `>=` 或应用层 TOCTOU 绕过。
- **`GATE-SR19-05-02`：** 未完成 `adopt_epoch(D1, E)` 与 `adopt_epoch(D4, E)` 双库持久化采纳前，新协调者 100% 拒绝激活（`activate_tenure` 阻断）。
- **`GATE-SR19-05-03`：** 复用同一 `PublicationOperationId` 但篡改 `RequestDigest` 或 `security_binding_tuple` 时 100% 返回 `ERR_DIGEST_CONFLICT` / `ERR_SECURITY_BINDING_MISMATCH`。
- **`GATE-SR19-05-04`：** `PENDING_D4` 与 `PENDING_D1` 中止路径 100% 满足失败库 `TERMINAL_ABORT_FENCE` 先于已成功库 `COMPENSATED_ABORT`，零物理回滚。
- **`GATE-SR19-05-05`：** 8 项混沌向量 `SC-5D-04-A`..`H` 全量可复现且 D5 Recovery Pin 零提前解锁。
- **`GATE-SR19-05-06`：** EN/ZH 1:1 双语镜像、元数据完整性与零碰撞锚点追溯全部通过（`I-23`/`I-24`）。

## 8. 一手参考资料

- Martin Kleppmann (2016), *How to do distributed locking — Fencing Tokens*（`https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html`）
- Mike Burrows (OSDI '06), *The Chubby Lock Service for Loosely-Coupled Distributed Systems*（`https://research.google/pubs/the-chubby-lock-service-for-loosely-coupled-distributed-systems/`）
- etcd v3.5 Architecture & Raft Leases（`https://etcd.io/docs/v3.5/learning/why/`）
- Jim Gray & Leslie Lamport (ACM TODS '06), *Consensus on Transaction Commit*（`https://lamport.azurewebsites.net/video/consensus-on-transaction-commit.pdf`）
- Hector Garcia-Molina & Kenneth Salem (1987), *Sagas*（`https://www.cs.princeton.edu/techreports/1987/070.pdf`）
- CockroachDB *Parallel Commits*（`https://www.cockroachlabs.com/blog/parallel-commits/`）
