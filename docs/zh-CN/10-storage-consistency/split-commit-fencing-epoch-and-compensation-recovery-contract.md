---
document_metadata:
  domain: consistency-recovery
  role: design-specification
  steward: "Architecture Governance"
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
> **契约状态：** 候选 / 待 Owner 裁决（`Draft`、`Unverified`、`Non-Canonical`、`Informative`）。本规范在 Pure-Arch 边界下定义 Issue #3459（`SR19-05`）的 Phase 2+ 跨库拆仓提交恢复架构，不声称任何运行时实现，且严守既有规范不变量集合 `I-01`–`I-24`。
- 源规范：[规范性原文](../../../10-storage-consistency/split-commit-fencing-epoch-and-compensation-recovery-contract.md)
- 源版本: 2614959dc2f0ff83ddef5f6d9bf1d9d74beea3ca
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

## 3. $2F+1$ 租约权威与升序 `D4 -> D1` 两阶段预激活握手
1. **单调纪元分配：** 持久化、可线性化的 $2F+1$ 共识租约权威分配严格单调递增的 64 位 `fencing_epoch`（$E_{k+1} > E_k$）。任何协调器进程均不得自行铸造、递增或本地推断其 `fencing_epoch`。
2. **强制升序 `D4 -> D1` 两阶段接管（`ALLOCATED -> ADOPTING_D4 -> ADOPTING_D1 -> ACTIVE`）：** 严格对齐 `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md`（§2.5、§3），纪元 $E$ 的任期激活 MUST 按全局升序锁等级执行（`Rank 1: D4 -> Rank 2: D1`；严禁逆序 `D1 -> D4` 采纳）：
   - `ALLOCATED`：共识租约权威持久化分配 $E$；禁止任何存储写入。
   - `ADOPTING_D4`：先在 D4（Rank 1）经原子比较推进（$E > \text{store\_accepted\_epoch}$）执行 `adopt_epoch(D4, E)`，持久化 $\text{store\_accepted\_epoch} \leftarrow E$ 并确认持久化回读。
   - `ADOPTING_D1`：**仅在** D4 持久化采纳回读成功后，方可在 D1（Rank 2）经原子比较推进执行 `adopt_epoch(D1, E)` 并确认持久化回读。
   - `ACTIVE`：仅在依次完成 `adopt_epoch(D4, E)` 与 `adopt_epoch(D1, E)` 后，租约权威方可激活 `activate_tenure(E)`。
3. **Fail-Closed 预激活门禁与强制 Crash-Skip 规则：** 各存储仅在 $E > \text{store\_accepted\_epoch}$ 时接受 `adopt_epoch(store, E)` 并在应答前持久化 $\text{store\_accepted\_epoch} \leftarrow E$。若 D4 或 D1 不可达、持久化失败或已持有更高纪元，`activate_tenure(E)` MUST fail-closed 拒绝并返回 `ERR_TENURE_ACTIVATION_REJECTED`。协调器在确认 `ACTIVE` 任期（`activate_tenure(E)`）前 MUST NOT 执行任何 `commit`、`visibility_transition`、`compensation` 或 `abort` 写入。**Crash-Skip 规则：** 若协调器在 `ALLOCATED`、`ADOPTING_D4` 或 `ADOPTING_D1` 期间崩溃、超时或租约失效，恢复流程 MUST NOT 续用或复用部分采纳的纪元 $E$，MUST 强制跳过 $E$ 并向共识租约权威申请严格更高的 $E+1$，完整执行 `ALLOCATED(E+1) -> ADOPTING_D4(E+1) -> ADOPTING_D1(E+1) -> ACTIVE(E+1)` 后方可写入。
## 4. 事务内严格等式守卫与幂等冲突矩阵
1. **事务内严格等式守卫（严禁 `>=`，严禁应用层 TOCTOU）：**; D1 与 D4 的每一笔写事务（`commit`、`visibility_transition`、`compensation`、`abort`）都必须在同一 ACID 事务内原子校验： $$\text{presented\_fencing\_epoch} == \text{store\_accepted\_epoch}$$; 严禁使用 `>=`（更高纪元必须先经双库预激活握手正式采纳）。; 严禁应用层“先查后写”（TOCTOU）。; 任何纪元失配、缺失或不可验证均须在事务内 Fail-Closed 中止并返回 `ERR_STALE_FENCING_EPOCH`。
2. **稳定逻辑操作标识与冲突矩阵：**; 逻辑操作标识绑定不可变元组 `(PublicationOperationId, RequestDigest, security_binding_tuple)`，与协调者任期 `fencing_epoch` 严格正交。; 继任协调者在更高纪元 $E' > E$ 恢复未知结果操作时，必须复用完全一致的 `(PublicationOperationId, RequestDigest, security_binding_tuple)`。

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
### 5.2 非对称恢复路径与仅限权威决策的终态中止（Issue #4245）
- **严禁重试预算耗尽越权中止（`five-domain` §2.5 与 `storage-physical-consistency-contract.md` §2.4）：** 超时、本地缺行、租约过期、**重试预算耗尽**或部分成功本身 MUST NOT 隐含 `ABORT` 或授权执行 `TERMINAL_ABORT_FENCE` / `COMPENSATED_ABORT`。仅当处于 `ACTIVE` 任期的协调器持有**已持久化且经认证的归属权威终态中止决策**（Owner D 持久化未准入证明、Owner I 持久化拒绝/吊销终态记录或协调器持久化 `ABORT` 决策）时，方可进入终态中止补偿；缺乏该权威终态中止决策时，操作 MUST 保持 `UNKNOWN` / `QUARANTINED`（fail-closed）并保持 D5 恢复钉选锁定。
1. **`PENDING_D4`（D1 已提交，D4 未知或失败）：** 保持 D1 记录为不可读/未发布状态（`UNPUBLISHED_PENDING_D4`）并锁定 D5。在活跃 `fencing_epoch` 下使用完全一致的原 `(PublicationOperationId, RequestDigest, security_binding_tuple)` 重试 D4 写入。若 D4 成功，将双端提升至 `BOTH_COMMITTED` 并释放 D5 恢复钉选。**仅在持有持久化、经认证的归属权威终态中止决策时**（严禁仅因重试预算耗尽或超时中止）：先核验 D4 结果（无已提交 Event）并在 **D4**（失败端，Rank 1）持久化写入 `TERMINAL_ABORT_FENCE(PublicationOperationId, fencing_epoch)` 以永久阻断延迟/僵尸重放；仅在 D4 持久化回读确认 `TERMINAL_ABORT_FENCE` **之后**，方可在 **D1**（成功端，Rank 2）追加幂等前向墓碑 `COMPENSATED_ABORT`。转入 `FENCED_ABORT_AND_COMPENSATED` 后解锁 D5 恢复钉选，使未引用 D5 产物进入 GC 资格。
2. **`PENDING_D1`（D4 已提交，D1 未知或失败）：** 持久化保留 D4 源 Event 与幂等账本而不发布 D1 或 D5（`UNPUBLISHED_PENDING_D1`）。在活跃 `fencing_epoch` 下使用完全一致的原 `(PublicationOperationId, RequestDigest, security_binding_tuple)` 重试 D1 写入。若 D1 成功，提升至 `BOTH_COMMITTED` 并释放 D5 恢复钉选。**仅在持有持久化、经认证的归属权威终态中止决策时**（严禁仅因重试预算耗尽或超时中止）：先核验 D1 结果并在 **D1**（失败端）持久化写入 `TERMINAL_ABORT_FENCE(PublicationOperationId, fencing_epoch)`；仅在 D1 持久化回读确认 `TERMINAL_ABORT_FENCE` **之后**，方可在 **D4** 追加幂等 `COMPENSATED_ABORT` 前向记录（保留原不可变源 Event）。转入 `FENCED_ABORT_AND_COMPENSATED` 后解锁 D5 恢复钉选以进行 D5 GC。
### 5.3 D5 Recovery Pin 生命周期
D5 Recovery Pin 在 `INIT`、`PENDING_D4`、`PENDING_D1` 与 `ABORT_FENCING_IN_PROGRESS` 全阶段必须保持锁定；仅允许在持久化进入 `BOTH_COMMITTED` 或 `FENCED_ABORT_AND_COMPENSATED` 终态后解锁。任何提前解锁尝试均须 Fail-Closed 拒绝（`ERR_PREMATURE_D5_PIN_RELEASE`）。
## 6. 混沌验证向量（`SC-5D-04-A`..`H`）

| 向量 ID | 故障 / 对抗场景 | 预期契约结果 | 状态 |
|---|---|---|---|
| `SC-5D-04-A` | 旧主发生 GC 停顿后携带旧 `fencing_epoch` $E$ 迟到写入（继任者已采纳 $E+1$） | D1/D4 在事务内原子拒绝并返回 `ERR_STALE_FENCING_EPOCH`；零撕裂提交 | `NOT RUN` |
| `SC-5D-04-B` | 继任者完成 `adopt_epoch(D4, E+1)`（Rank 1），但因分区或接管中崩溃导致 `adopt_epoch(D1, E+1)`（Rank 2）失败 | `activate_tenure(E+1)` 被拒绝（`ERR_TENURE_ACTIVATION_REJECTED`）；继任者零写入；Crash-Skip 规则强制下次恢复申请 `E+2`（`D4 -> D1`） | `NOT RUN` |
| `SC-5D-04-C` | `PENDING_D4`：D1 提交、D4 失败且持有权威终态中止决策（对比仅重试预算耗尽无权威决策） | 持有持久化归属权威终态中止决策时：D4 先写 `TERMINAL_ABORT_FENCE`，再于 D1 写幂等 `COMPENSATED_ABORT`（零回滚；`FENCED_ABORT_AND_COMPENSATED` 解锁 D5）；仅重试耗尽时 MUST 保持 `UNKNOWN`/`QUARANTINED` 且锁定 D5 | `NOT RUN` |
| `SC-5D-04-D` | `PENDING_D1`：D4 提交成功、D1 永久失败 | 先在 D1 写 `TERMINAL_ABORT_FENCE`，再在 D4 写幂等 `COMPENSATED_ABORT` 并保留原始 Event；零物理回滚 | `NOT RUN` |
| `SC-5D-04-E` | 复用既有 `PublicationOperationId` 但篡改 `RequestDigest` | Fail-Closed 返回 `ERR_DIGEST_CONFLICT`；零状态变更 | `NOT RUN` |
| `SC-5D-04-F` | 复用既有 `PublicationOperationId` 但 `security_binding_tuple` 发生漂移 | Fail-Closed 返回 `ERR_SECURITY_BINDING_MISMATCH`（`I-13`）；零状态变更 | `NOT RUN` |
| `SC-5D-04-G` | 在失败库写入 `TERMINAL_ABORT_FENCE` 后、已成功库写入 `COMPENSATED_ABORT` 前发生二次崩溃 | 更高纪元继任者观测到持久化 `TERMINAL_ABORT_FENCE`，幂等补写 `COMPENSATED_ABORT` 并收敛至 `FENCED_ABORT_AND_COMPENSATED` | `NOT RUN` |
| `SC-5D-04-H` | 后台清理器或异常调用方在 `PENDING_D4`/`PENDING_D1`/`ABORT_FENCING_IN_PROGRESS` 阶段尝试提前释放 D5 Recovery Pin | Fail-Closed 拒绝（`ERR_PREMATURE_D5_PIN_RELEASE`）；D5 保持锁定直至终态 | `NOT RUN` |

## 7. 可证伪验收门禁（纯规范定义）
- **`GATE-SR19-05-01`：** 携带旧 `fencing_epoch` 的僵尸写入在 D1/D4 事务内 100% 被严格等式守卫（`==`）拒绝，零 `>=` 或应用层 TOCTOU 绕过。
- **`GATE-SR19-05-02`：** 继任协调器 MUST 按升序执行 `ALLOCATED -> ADOPTING_D4 -> ADOPTING_D1 -> ACTIVE`（`adopt_epoch(D4, E)` 持久化回读严格先于 `adopt_epoch(D1, E)`），并在崩溃/超时时强制跳过部分采纳纪元 `E` 至 `E+1` 后方可 `activate_tenure`。
- **`GATE-SR19-05-03`：** 复用同一 `PublicationOperationId` 但篡改 `RequestDigest` 或 `security_binding_tuple` 时 100% 返回 `ERR_DIGEST_CONFLICT` / `ERR_SECURITY_BINDING_MISMATCH`。
- **`GATE-SR19-05-04`：** `PENDING_D4` 与 `PENDING_D1` 中止路径均须持有已持久化、经认证的归属权威终态中止决策（严禁因重试预算耗尽或超时越权中止），并严格先于失败端落盘 `TERMINAL_ABORT_FENCE` 再于成功端追加 `COMPENSATED_ABORT`，零物理回滚。
- **`GATE-SR19-05-05`：** 8 项混沌向量 `SC-5D-04-A`..`H` 全量可复现且 D5 Recovery Pin 零提前解锁。
- **`GATE-SR19-05-06`：** EN/ZH 1:1 双语镜像、元数据完整性与零碰撞锚点追溯全部通过（`I-23`/`I-24`）。
## 8. 一手参考资料
- Martin Kleppmann (2016), *How to do distributed locking — Fencing Tokens*（`https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html`）
- Mike Burrows (OSDI '06), *The Chubby Lock Service for Loosely-Coupled Distributed Systems*（`https://research.google/pubs/the-chubby-lock-service-for-loosely-coupled-distributed-systems/`）
- etcd v3.5 Architecture & Raft Leases（`https://etcd.io/docs/v3.5/learning/why/`）
- Jim Gray & Leslie Lamport (ACM TODS '06), *Consensus on Transaction Commit*（`https://lamport.azurewebsites.net/video/consensus-on-transaction-commit.pdf`）
- Hector Garcia-Molina & Kenneth Salem (1987), *Sagas*（`https://www.cs.princeton.edu/techreports/1987/070.pdf`）
- CockroachDB *Parallel Commits*（`https://www.cockroachlabs.com/blog/parallel-commits/`）
