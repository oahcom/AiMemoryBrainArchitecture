---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    source: "06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md"
    en: "docs/en/06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md"
    zh-CN: null
---

# 上下文协调可恢复 Saga、11 类漂移矩阵、G-CON-01..07 与 CVI-01..08 一致性契约（CM19-05）

- 源规范： [06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md](../../../06-memory-context/context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md)
- 源版本： 893260b7c7d11dfc0562e5d5864b080d7f523f55

## 1. 作用域、Owner、不变量与非重叠边界

- **作用域与 Issue 绑定**：关闭 `#3765`（`CM19-05`）。冻结以下字段级规范契约：
  1. `EntryDriftClassificationAndCompensationTable`（11 类条目漂移严格排他优先级与补偿决策矩阵）；
  2. `ResumableReconciliationSagaAndRaceLinearizationContract`（可恢复 CAS-Rebase 协调 Saga 检查点信封与 `G-CON-01..07` 竞态线性化谓词）；
  3. `CVI01To08ImmutabilityConformanceMatrix`（面向 `CV-IMM-01` / `CVI-01..08` 的声明式正/负向一致性测试向量）；
  4. 8 个 Fail-Closed 错误码（`ERR_CM19_*`）与 6 条可证伪 CI 验收门禁（`GATE-CM19-05-01..06`）。
- **责任 Owner**：
  - 主责 Owner：`Owner G`（Storage / Context）。
  - 协同依赖 Owner：`Owner D`（Memory Brain / Governance / ForgetFence）、`Owner F`（Memory Runtime / 索引水位线）、`Owner H`（BMCP Protocol / Adapter ACK）、`Owner I`（Security / Auth / Isolation / PermissionEpoch）。
- **强约束不变量**：`I-07`、`I-08`、`I-10`、`I-14`、`I-16`、`I-17`、`I-20`、`I-22`、`I-23`、`I-24`。
- **基线缺口锚点（`origin/release/2026-12-10`）**：
  - `06-memory-context/context-reconciliation.md` §4（11 类漂移与 CAS 重算此前仅为散文）、§6（可恢复 Saga 幂等键缺失检查点信封）、§7（`TO_VALIDATE` / `OPEN`）、§9.3（`G-CON-01..07` 缺少精确线性化谓词与 Fail-Closed 错误码）与 §9.4（`G-CF-01..20` `NOT RUN`）。
  - `06-memory-context/context-version-immutability-decision.md`（`CV-IMM-01` / `CVI-01..08` 此前仅为单行评审判据；`#1144` 与 `#1151` 仍为 `OPEN` / `Unverified`）。
- **严格非重叠边界**：不重复 `CM16-04`（`#3493` 外科式压缩与 NoOp 代数）、`CM17-05`（`#3541` 子模覆盖率/预算）、`CM17-06`（`#3542` 水位线重连与作用域证明）及 `CM18-05`（`#3660` 增量保留与快照哈希）。纯架构规范红线：零 `crates/**` 或运行时代码修改。

### 1.1 针对的四类生产故障模式

| 编号 | 生产故障模式 | 违背不变量 | 契约防御机制 |
|---|---|---|---|
| `FM-01` | 静默覆盖 `ConflictChanged` 争议声明（用单一首选声明替换冲突条目或反向篡改 Canonical 胜出方） | `I-14`, `I-07` | 第 7 优先级 `DEFER_AND_PRESERVE_DISPUTE` 完整保留 `competing_claim_refs[]`；违规拒绝 `ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE` |
| `FM-02` | Saga 在 Step 3 写入墓碑后崩溃重试，未重载持久化墓碑即重放旧输入导致墓碑复活 | `I-16`, `I-20` | `STAGE_3_TOMBSTONE_INSTALLED` 不可逆枢轴屏障 + 恢复时强制重载持久化墓碑、`D ForgetFenceCursor` 与 `I PermissionEpoch`；违规拒绝 `ERR_CM19_FORGET_RESURRECTION_ATTEMPT` |
| `FM-03` | 普通更新与 Forget/权限撤销并发竞争 Head CAS，盲目 rebase 静默丢弃并发 Forget | `I-17`, `I-20`, `G-CON-04..05` | 每次 CAS rebase 强制重过 D 围栏与 I 权限门禁；有界 `max_cas_rebase_attempts`（`[TO_VALIDATE]`）耗尽后转 `BLOCKED_CAS_BUDGET_EXHAUSTED` |
| `FM-04` | 原地修改已提交 `ContextVersion` 回写投递/`Applied` 或 Forget 状态 | `CVI-01`, `CVI-05`, `I-10`, `I-17` | 不可变版本内核与外部追加式运行态严格隔离；违规拒绝 `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` / `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED` |

### 1.2 外部一手标准与论文对标

- **Sagas (SIGMOD 1987)**：Garcia-Molina & Salem, *Sagas*（`https://dl.acm.org/doi/10.1145/38713.38742`）— 将 Step 3 安全墓碑定义为不可逆 Pivot 屏障，崩溃恢复仅允许前向收敛，MUST NEVER（绝对不得）撤销已持久化墓碑。
- **Level-Triggered Reconciliation & Optimistic CAS**：Kubernetes Controllers（`https://kubernetes.io/docs/concepts/architecture/controller/`）与 Kubernetes API Concepts（`https://kubernetes.io/docs/reference/using-api/api-concepts/`）— 基于权威状态重算 diff，并通过有界乐观 CAS（`expected_base_version`）重试。
- **Idempotence**：Pat Helland, *Idempotence Is Not a Medical Condition*（ACM Queue 2012，`https://queue.acm.org/detail.cfm?id=2187821`）— 同键同摘要幂等重放，同键异摘要 Fail-Closed 拒绝。
- **Durable Execution & Durable Linearizability**：Temporal Durable Execution（`https://docs.temporal.io/durable-execution`）与 D'Osualdo et al., POPL 2023（`https://dl.acm.org/doi/pdf/10.1145/3571219`）— 追加式检查点历史与跨崩溃墓碑偏序保持。

---

## 2. `EntryDriftClassificationAndCompensationTable`（11 类排他优先级决策矩阵）

### 2.1 确定性分类规则

当同一 Context 条目在协调 Step 8 叠加多个漂移信号时，所有输入首先规范化为非空候选类别集合 `candidate_classes`：

- 每个已识别信号映射为其精确 `priority_rank`（`1..=11`）；
- 若 `observed_signals` 为空、包含任何格式损坏或未识别信号变体，或缺少/不可达/不可比较任意必要权威输入（`D`/`I`），则向 `candidate_classes` 注入 `Unknown`（`priority_rank = 5`）。

随后分类器 MUST 选取 **`priority_rank` 最小**的唯一胜出类别：

`winning_drift_class = argmin_{c in candidate_classes} priority_rank(c)`

因此，任何经鉴权的 1–4 级安全信号（`Forgotten`、`PermissionRevoked`、`ScopeMismatch`、`Retracted`）严格优先于 `Unknown`（`priority_rank = 5`）：共现的未识别信号或局部不可用 MUST NEVER（绝对不得）将 1–4 级信号降级或抑制其强制持久化 `deny_tombstone`（该未识别/降级状态仍须记录审计并 Fail-Closed 阻断投递晋升）。反之，当不存在 1–4 级信号时，`Unknown`（`priority_rank = 5`）严格优先于 6–11 级并执行 `BLOCK_FAIL_CLOSED`。任何 Fail-Open 降级 MUST 以 `ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN` 拒绝。

### 2.2 11 类漂移优先级与补偿矩阵

| `priority_rank` | `drift_class` | 权威信号来源 | 立即持久化 `deny_tombstone`？ | 强制补偿动作 | 禁止行为与 Fail-Closed 错误码 |
|---|---|---|---|---|---|
| `1` | `Forgotten` | `D` ForgetFence / `E` Forget 事件 | **是（触发已知信号在 Step 4 前强制；Step 8 新发现条目在可见性/CAS 前强制）** | 按规范血缘 + `ScopeRef` 持久化 `deny_tombstone`；取消/替代待执行 ChangeSet 与投递；生成排除该条目的后继版本；向 `I` 输出 `G` 侧目标证据 | 重试/重放复活条目（`ERR_CM19_FORGET_RESURRECTION_ATTEMPT`） |
| `2` | `PermissionRevoked` | `I` `PermissionEpoch` / 授权决议 | **是（触发已知信号在 Step 4 前强制；Step 8 新发现条目在可见性/CAS 前强制）** | 持久化 `deny_tombstone` / 纪元阻断；作废旧纪元活跃/待投递记录；重建前重新鉴权 | 使用过期纪元服务或晋升 `Applied`（`ERR_CM19_AUTH_EPOCH_STALE`） |
| `3` | `ScopeMismatch` | `I` / `B` 精确 `ScopeRef` 绑定 | **是（触发已知信号在 Step 4 前强制；Step 8 新发现条目在可见性/CAS 前强制）** | 为失配 `ScopeRef` 持久化 `deny_tombstone`；阻断跨作用域投递；强制重新解析作用域并生成新版本 | 复用旧作用域投递或宽泛名称匹配（`ERR_CM19_AUTH_EPOCH_STALE`） |
| `4` | `Retracted` | `D` 规范撤回状态 | **是（触发已知信号在 Step 4 前强制；Step 8 新发现条目在可见性/CAS 前强制）** | 持久化 `deny_tombstone`；在后继 `ContextVersion` 中移除；Context `REMOVE` 严格限于局部（`I-07`/`I-08`） | 将 Context `REMOVE` 升级为 Canonical Forget 或继续服务已撤回引用（`ERR_CM19_FORGET_RESURRECTION_ATTEMPT`） |
| `5` | `Unknown` | 缺失、损坏、未识别或权威不可用信号 | **否（原地阻断，Fail-Closed）** | `BLOCK_FAIL_CLOSED`：阻断受影响条目及投递晋升；在权威状态恢复前将受影响引用标记为 `Blocked` | Fail-Open 纳入、静默跳过或信任过期缓存权威（`ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`） |
| `6` | `Expired` | 条目 TTL / Context 生命周期过期 | **否** | `REMOVE_OR_EXPIRE_IN_SUCCESSOR`：通过后继 ChangeSet 附带过期溯源移除条目（`I-07`/`I-08`） | 由 Context 过期触发 Canonical Forget 或原地修改前驱版本（`ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION`） |
| `7` | `ConflictChanged` | `D` 竞争声明 / 冲突图更新 | **否** | `DEFER_AND_PRESERVE_DISPUTE`：完整保留全部 `competing_claim_refs[]` 与溯源；标记争议/延后；严禁单方静默裁决（`I-14`） | 单方静默替换或篡改 Canonical 真值（`ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE`） |
| `8` | `SourceUnavailable` | `F` 索引滞后/截断或证据源不可用 | **否** | `DEFER_AND_PRESERVE_COVERAGE_GAP`：严禁将索引遗漏推断为删除；直接向 `D` 校验或保守阻断；保留覆盖缺口 | 将索引遗漏视作删除或压缩抹除未知覆盖区间（`ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`） |
| `9` | `Superseded` | `D` 规范后继链 | **否** | `UPDATE_TO_VALIDATED_SUCCESSOR_OR_REMOVE`：经 `D` 解析精确后继引用、经 `I` 重鉴权并校验 `D` 围栏后，以显式 ChangeSet 加入 | 未经 D/I/围栏校验即隐式浮动引用至最新版本（`ERR_CM19_STALE_DELIVERY_TARGET`） |
| `10` | `StaleRevision` | `D` 更新的合格规范修订 | **否** | `UPDATE_TO_VALIDATED_REVISION`：经 D/I 校验后以显式后继 ChangeSet 替换为精确修订 | 在已提交版本上原地覆盖修订号（`ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION`） |
| `11` | `Valid` | 全部 `D`、`I`、`B`、`F`/`E` 校验通过 | **否** | `RETAIN_UNCHANGED`：在目标 Context 状态中保留该条目 | 无必要变更或伪造空 ChangeSet |

### 2.3 字段级 Schema：`EntryDriftClassificationRecord`

| 字段 | 类型 / 约束 | 规范要求 |
|---|---|---|
| `entry_id` | `OpaqueId`（必填） | 被评估 `base_context_version` 内的不可变 Context 条目标识 |
| `canonical_memory_ref` | `TypedCanonicalRef`（必填） | 自 `D` 解析的精确 `(memory_id, revision_id)` |
| `source_lineage_refs` | `List<TypedCanonicalRef>`（非空） | 用于校验 `D ForgetFenceCursor` 的传递血缘集合；新 ID 或渲染哈希不得逃逸血缘覆盖 |
| `observed_signals` | `Set<DriftSignal>`（必填） | 优先级归约前自 `D`/`E`/`F`/`I`/`H` 收集的原始类型化信号 |
| `winning_drift_class` | `Enum(11 类)`（必填） | 在 `candidate_classes` 上按最小 `priority_rank` 确定性归约（空/损坏/未识别/权威不可用输入注入 `Unknown` 第 5 级；1–4 级安全信号严格优先于 `Unknown`） |
| `priority_rank` | `uint8`（`1..=11`，必填） | 与第 2.2 节完全一致的优先级秩 |
| `tombstone_required` | `bool`（必填） | 当且仅当 `priority_rank in {1, 2, 3, 4}` 时为 `true` |
| `tombstone_ref` | `Optional<TombstoneId>` | 当 `tombstone_required == true` 时 MUST 非空，且对触发已知信号在 Step 4 前持久化、对隔离态 Steps 4–8 新发现条目在任何可见性跃迁、CAS 提交或投递晋升前持久化 |
| `compensation_action` | `Enum`（必填） | 第 2.2 节规定的补偿动作；Context `REMOVE` MUST NOT 触发 Canonical Forget（`I-07`/`I-08`） |
| `competing_claim_refs` | `List<TypedClaimRef>` | 当 `winning_drift_class == ConflictChanged` 时 MUST 非空（基数 `>= 2` 且携带溯源引用，`I-14`） |
| `authority_vector_ref` | `WatermarkVectorDigest`（必填） | 将分类结果绑定至观测到的精确类型化权威游标向量 |

---

## 3. `ResumableReconciliationSagaAndRaceLinearizationContract`

### 3.1 复合幂等键与类型化水位线向量分离

每次协调 Saga 执行 MUST 持久化将稳定查询身份与独立校验摘要分离的复合幂等元组：

`idempotency_identity = (trigger_id, scope_ref, target_watermark_vector)`
`idempotency_record = (idempotency_identity, payload_hash)`

- `target_watermark_vector` MUST 保持各独立权威游标的类型分离：
  - `d_canonical_commit_cursor`、`d_forget_fence_cursor`、`d_producer_registry_version`、`d_producer_registration_high_water`（`Owner D`）；
  - `i_permission_epoch`、`i_producer_domain_inventory_epoch`、`i_target_inventory_seal`（`Owner I`）；
  - `f_index_watermarks[]`（逐索引/分区水位线及完整性/截断标志，`Owner F`）；
  - `g_base_context_version`（`Owner G`）；
  - `h_capability_epoch`（`Owner H`）。
- 将上述独立权威游标折叠为单一整数或跨权威做数值比较/算术运算属于严格 FORBIDDEN（严禁）。
- **幂等定律**：相同 `idempotency_identity = (trigger_id, scope_ref, target_watermark_vector)` 且相同 `payload_hash` MUST 幂等重放既有检查点/结果；相同 `idempotency_identity` 但 `payload_hash` 不同 MUST 以 `ERR_CM19_IDEMPOTENCY_KEY_REUSE` Fail-Closed 拒绝。

### 3.2 追加式检查点信封与不可逆枢轴屏障

`ReconciliationSagaCheckpointEnvelope` 为追加式持久化记录，包含：`saga_run_id`、`idempotency_identity`、`payload_hash`、`stage_id`（`STAGE_1..STAGE_12`）、`pivot_barrier_crossed`（`bool`）、`durable_tombstone_refs[]`、`observed_authority_vector`、`cas_attempt_index`、`max_cas_rebase_attempts`（`[TO_VALIDATE]`）、`status`（`RUNNING | RECONCILED | BLOCKED_FAIL_CLOSED | BLOCKED_CAS_BUDGET_EXHAUSTED`）与 `recorded_at`。

1. **不可逆安全枢轴（`STAGE_3_TOMBSTONE_INSTALLED`）**：
   - 所有触发已知的秩 1–4 墓碑 MUST 在进入 `STAGE_4_STATE_LOADED` 前持久化落盘，并将 `pivot_barrier_crossed` 置为 `true`。`STAGE_4_STATE_LOADED` 至 `STAGE_8` 严格在隔离态（不可见、不可投递）下执行；在隔离态重鉴权、规范解析或 Step 8 分类中新发现的任意秩 1–4 条目，MUST 在任何制品可见性跃迁、`STAGE_10` CAS 提交或投递晋升前持久化 `deny_tombstone`。
   - 若在 `STAGE_4_STATE_LOADED` 及之后任意阶段崩溃恢复，恢复器 MUST：(a) 重载 `(scope_ref, lineage)` 全部持久化 `deny_tombstone`，(b) 刷新权威 `D ForgetFenceCursor` 与 `I PermissionEpoch`，(c) 仅允许前向收敛。撤销 Step 3 墓碑或重放旧输入属于 FORBIDDEN（严禁），且 MUST 触发 `ERR_CM19_FORGET_RESURRECTION_ATTEMPT`。
2. **有界 CAS-Rebase 协议（`STAGE_10_CAS_COMMITTED`）**：
   - Step 10 携带 `expected_base_version` 原子提交 ChangeSet。
   - 发生 CAS 冲突时，Saga MUST NOT（不得）盲目 rebase：MUST 递增 `cas_attempt_index`，重新加载最新 `ContextVersion` head 与持久化墓碑，重跑 Step 5（`I PermissionEpoch` 重鉴权）、Step 6（`D` 规范状态与 `ForgetFenceCursor` 解析）、Step 8（11 类分类）与 Step 9（补偿规划）后再重试 CAS。
   - 重试上限 `max_cas_rebase_attempts` 与退避/抖动策略显式标为 `[TO_VALIDATE]`（`I-22`）。当 `cas_attempt_index >= max_cas_rebase_attempts` 时，Saga MUST 确定性转入终态 `BLOCKED_CAS_BUDGET_EXHAUSTED` 并保留全部 Step 3 墓碑与审计证据。
3. **运行级 `Reconciled` 语义（`STAGE_12_RUN_RECORDED`）**：
   - `Reconciled` 仅作为绑定于 `(scope_ref, target_watermark_vector)` 的单次运行结果记录，MUST NOT 写入 Context 生命周期、Delivery 或 Entry 生命周期状态。

### 3.3 `G-CON-01..07` 竞态线性化点与胜出谓词

（配套故障类 `G-CON-08..14` 继续受 `06-memory-context/context-reconciliation.md` §9.3 约束；下表冻结 `G-CON-01..07` 的精确线性化点、胜出谓词与 Fail-Closed 错误码。）

| 编号 | 并发竞态 | 线性化点 | 权威胜出谓词 | 强制 Fail-Closed 错误码 / 结果 |
|---|---|---|---|---|
| `G-CON-01` | 重复 ChangeSet | 按 `(principal, context_id, family, idempotency_key)` 的原子幂等账本查询/写入 | 同规范化 `payload_hash` -> 重放原始 `ContextVersion`/回执；不同 `payload_hash` -> 拒绝 | `ERR_CM19_IDEMPOTENCY_KEY_REUSE`（head 不变） |
| `G-CON-02` | 重复 / 未鉴权 ACK（`I-10`） | 按 `(adapter_id, delivery_id, attempt_id, ack_id)` 的原子 ACK 账本查询/写入 + 显式已鉴权 Adapter ACK 绑定校验 | 首次 `Applied` 晋升必须具备绑定至精确 `(delivery_id, attempt_id, target_version, G 摘要, H/C 摘要)` 的显式已鉴权 Adapter ACK；同摘要 -> 幂等返回不二次晋升；异摘要 -> 冲突/隔离；缺失/未鉴权/不匹配 ACK -> 阻断 `Applied` | `ERR_CM19_IDEMPOTENCY_KEY_REUSE` / `ERR_CM19_STALE_DELIVERY_TARGET` / `ERR_CM19_AUTH_EPOCH_STALE` |
| `G-CON-03` | 乱序 ACK | 逐尝试单调序号与失效顺序相对当前 head/投递账本的校验 | 新尝试 / 当前 head 恒胜；旧/已替代 ACK 仅作历史证据留存，严禁回滚 head 或当前 Applied 指针 | `ERR_CM19_STALE_DELIVERY_TARGET`（若尝试晋升） |
| `G-CON-04` | Context 更新 vs. 投递 | Context head 原子 CAS（`expected_base_version -> successor_version`）+ 发送/应用前 head 复检 | 更新 CAS 先提交则旧投递转 `Superseded`；投递先准备则最终发送/应用门禁复检当前 head 并中止过期目标；CAS 败者重载 head 并重过 D/I 门禁 | `ERR_CM19_STALE_DELIVERY_TARGET`（预算耗尽转 `BLOCKED_CAS_BUDGET_EXHAUSTED`） |
| `G-CON-05` | Forget vs. 投递 | `D ForgetFence` 安装 + 权威 `I PermissionEpoch` 校验在可见性/应用前串行化纳入原子 `PublishDerivedIfFenceCurrent` 可见性门禁（`context-reconciliation.md` §8.1） | **Forget 在可见性跃迁或最终推理提交前恒胜**：墓碑立即拒绝、暂存制品保持私有、投递取消/替代；若在围栏前已提交推理则保留历史请求证据、失效当前使用并下发 Adapter 清理 | `ERR_CM19_FORGET_RESURRECTION_ATTEMPT`（任何围栏后发布/重放尝试） |
| `G-CON-06` | 权限撤销 vs. Applied | 在原子发布可见性门禁（`context-reconciliation.md` §8.1）与最终推理提交边界两处串行化执行权威 `I PermissionEpoch` / 授权校验 | **权限撤销在制品可见性跃迁或最终提交边界前恒胜**：中止发布/可见性并禁止晋升 `Full Applied`；若有效提交先于撤销则保留历史 `Applied` 并标记当前使用失效 | `ERR_CM19_AUTH_EPOCH_STALE` |
| `G-CON-07` | 重连 vs. 旧投递重放 | `H` 新鲜鉴权 + `CapabilityEpoch` + `I PermissionEpoch` + `D ForgetFence` + 权威 `G` head 查询（`CR-01`） | 新鲜重连抑制/取消恒胜于排队/旧 Snapshot 或 Delta 重放；仅允许应用最新权威授权目标 | `ERR_CM19_STALE_DELIVERY_TARGET`（命中围栏/撤销时叠加 `ERR_CM19_FORGET_RESURRECTION_ATTEMPT` / `ERR_CM19_AUTH_EPOCH_STALE`） |

---

## 4. `CVI01To08ImmutabilityConformanceMatrix`（`CV-IMM-01`）

### 4.1 不可变版本内核与外部可变运行态隔离

- **不可变 `ContextVersion` 内核**：`context_id`、`context_session_id`、`version_id`、单调 `sequence`、`parent_base_version_ref`、完整有序 `ContextEntryVersion[]`（遵循 `context-versioning.md` §14.7.1 冻结的 16 字段 Rust 投影；已废弃的 28 名称投影属于 FORBIDDEN（严禁））、逐条目身份/修订/内容摘要/限定符/状态/投递相关元数据、规范化 Profile 标识（`ContextSnapshotCanonicalization-V1`）、快照引用与 SHA-256 摘要（`sha256:` + 64 位小写十六进制）、提交身份/时间、来源修订引用及适用 `D ForgetFenceCursor` 引用。
- **严格位于 `ContextVersion` 之外（外部追加式记录/投影）**：`current_head_pointer`、投递尝试、传输回执、重试记录、`Applied` 证明（分别独立绑定 G 快照摘要与 H/C `agent-integration/managed-region/v1+sha-256`）、Forget 传播目标状态、运行健康态及可重建索引/缓存/投影。

### 4.2 `CVI-01..08` 声明式正/负向一致性测试向量

| 规则编号 | 正向向量（MUST PASS） | 负向向量（MUST FAIL） | 强制拒绝 / 错误码 |
|---|---|---|---|
| `CVI-01` | 提交 `v7` 后多次回读与跨读取方验证不可变字节逐比特一致 | 原地修改已提交 `v7` 的任意字段、条目顺序、内容或来源引用 | `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-02` | 校验已提交 `v7` 完整包含 15 字段 Snapshot 投影、16 字段有序 `ContextEntryVersion` 与 `ForgetFenceCursor` 引用 | 省略必填不可变元数据（如 `parent_base_version_ref`、条目顺序或 `ForgetFenceCursor`）或编码已废弃的 28 名称条目形状 | `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-03` | 通过声明 `expected_base_version = v7` 的 ChangeSet 经原子 CAS 将 head 推进至 `v8` | 未经后继 ChangeSet 或携带过期 `expected_base_version = v6` 推进 head | 过期基线 CAS 冲突 / `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-04` | 更正、移除、策略变更或 Forget 生成带溯源/原因的后继 `v8`，`v7` 保持原样仅作非服务审计历史 | 原地编辑 `v7` 剔除被遗忘/移除条目 | `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-05` | 将投递尝试、健康态、Forget 传播状态写入外部追加式账本，且仅在收到绑定精确 `(delivery_id, attempt_id, target_version, G 摘要, H/C 摘要)` 的显式已鉴权 Adapter ACK 后于外部账本晋升 `Applied`（`I-10`），`v7` 字节零变化 | 在已提交 `ContextVersion` 内嵌 `delivery_state`/`applied_flag`/`forget_ack`/投影，或在缺失、过期、不匹配或未鉴权 Adapter ACK 下晋升 `Applied`（`I-10`） | `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`（内嵌可变态）/ `ERR_CM19_STALE_DELIVERY_TARGET` 或 `ERR_CM19_AUTH_EPOCH_STALE`（无效/缺失 ACK） |
| `CVI-06` | 可信提交边界按 `ContextSnapshotCanonicalization-V1` 对有序条目重算 SHA-256；Delta 重放验证 `Base -> Ops -> Target -> SHA-256` | 接受调用方不匹配摘要、改变条目顺序而摘要不变或混用 G 摘要与 H/C 托管区摘要 | `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` |
| `CVI-07` | 重放相同 `(idempotency_key, payload_hash)` 返回原 `v8` 回执且不推进至 `v9` | 相同 `idempotency_key` 提交不同 ChangeSet 载荷/摘要 | `ERR_CM19_IDEMPOTENCY_KEY_REUSE` |
| `CVI-08` | 自动化对等审计确认 `docs/en/` 与 `docs/zh-CN/` 表达完全一致的不可变边界、合法路径、错误码与 CVI-01..08 向量 | EN 与 ZH-CN 镜像出现语义偏离或缺失负向向量/错误码 | `GATE-CM19-05-06` FAIL |

---

## 5. Fail-Closed 错误码注册表与六条可证伪 CI 门禁

### 5.1 Fail-Closed 错误码注册表

| 错误码 | 触发条件 | 强制处置 | 必填非明文审计字段 |
|---|---|---|---|
| `ERR_CM19_FORGET_RESURRECTION_ATTEMPT` | 重试、重放、rebase 或围栏后发布尝试暴露/复活已墓碑化或受围栏覆盖血缘 | 硬拒绝 / 阻断 | `saga_run_id`, `scope_ref`, `tombstone_ref`, `d_forget_fence_cursor`, `version_id` |
| `ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE` | 补偿将 `ConflictChanged` 条目静默替换为单一声明或篡改 Canonical 胜出方 | 硬拒绝 | `saga_run_id`, `entry_id`, `competing_claim_refs[]`, `canonical_memory_ref` |
| `ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN` | 分类器或执行器将 `Unknown` / 权威不可用 / 索引不完整按 `Valid` 放行或静默跳过 | 硬拒绝 / 阻断 | `saga_run_id`, `entry_id`, `observed_signals`, `authority_vector_ref` |
| `ERR_CM19_IDEMPOTENCY_KEY_REUSE` | 相同 ChangeSet/Saga/ACK 幂等键携带不同规范化 `payload_hash` 或 ACK 摘要提交 | 硬拒绝 / 隔离 | `principal`, `context_id`, `idempotency_key`, `expected_hash`, `received_hash` |
| `ERR_CM19_STALE_DELIVERY_TARGET` | 投递发送、重放或 ACK 晋升指向已替代 `ContextVersion` 或过期尝试 | 硬拒绝 / 替代 | `delivery_id`, `attempt_id`, `target_version`, `current_head_version` |
| `ERR_CM19_AUTH_EPOCH_STALE` | 协调、投递、重连或 `Applied` 晋升依赖过期 `I PermissionEpoch` 或失配 `ScopeRef` | 硬拒绝 / 阻断 | `principal`, `scope_ref`, `stale_epoch`, `authoritative_epoch` |
| `ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` | 尝试原地修改已提交 `ContextVersion` 字节/字段/顺序、绕过 CAS 或接受不匹配摘要 | 硬拒绝 | `context_id`, `version_id`, `expected_digest`, `observed_digest` |
| `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED` | 尝试在 `ContextVersion` 内嵌 `current_head_pointer`、投递/`Applied` 状态或投影态 | 硬拒绝 | `context_id`, `version_id`, `forbidden_field_path` |

*审计脱敏规则*：审计日志 MUST NOT 仅为证明清理或报错而记录受保护记忆明文。

### 5.2 六条可证伪 CI 验收门禁（`GATE-CM19-05-01..06`）

| 门禁编号 | 可证伪验证判据 | 通过条件 |
|---|---|---|
| `GATE-CM19-05-01` | 覆盖全部 11 类漂移的单信号与多信号叠加测试向量（含 `{Forgotten, UnrecognizedSignal}` -> `Forgotten` 第 1 级且 `tombstone_required = true`，以及 `{UnrecognizedSignal, Valid}` -> `Unknown` 第 5 级 `BLOCK_FAIL_CLOSED`） | 100% 按最小 `priority_rank` 确定性分类且 1–4 级严格优先于 `Unknown`；`ConflictChanged` 零静默单方替换（`ERR_CM19_DISPUTED_CLAIM_SILENT_OVERWRITE`）；`Unknown` 100% Fail-Closed（`ERR_CM19_UNKNOWN_DRIFT_FAIL_OPEN`） |
| `GATE-CM19-05-02` | 在 `STAGE_3_TOMBSTONE_INSTALLED` 之后、`STAGE_4..STAGE_10` 任意点注入崩溃并恢复重试 | `0` 已墓碑化/受围栏条目复活；所有复活尝试 100% 触发 `ERR_CM19_FORGET_RESURRECTION_ATTEMPT` |
| `GATE-CM19-05-03` | 并发 Context 更新与 Forget/权限撤销竞争 Head CAS | 100% 拒绝未重过 D 围栏/I 权限门禁的盲目 rebase；超 `max_cas_rebase_attempts`（`[TO_VALIDATE]`）100% 转入 `BLOCKED_CAS_BUDGET_EXHAUSTED` |
| `GATE-CM19-05-04` | 针对全部 7 类竞态 `G-CON-01..07` 的竞态注入测试套件 | 100% 满足第 3.3 节线性化点、胜出谓词与 Fail-Closed 错误码 |
| `GATE-CM19-05-05` | 针对 `CVI-01..08` 全部 8 条规则与 `I-10` 显式 Adapter ACK 门禁的正/负向测试向量 | 正向向量 100% 通过（含已鉴权绑定 Adapter ACK 的 `Applied` 晋升）；负向向量 100% Fail-Closed 拒绝（`ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION` / `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED` / `ERR_CM19_IDEMPOTENCY_KEY_REUSE` / `ERR_CM19_STALE_DELIVERY_TARGET` / `ERR_CM19_AUTH_EPOCH_STALE`） |
| `GATE-CM19-05-06` | 治理合规、双语对等（`I-23`/`I-24`）与 `[TO_VALIDATE]` 参数审计（`I-22`） | 根目录 + `docs/en/` + `docs/zh-CN/` 镜像通过 `GOV-DOC-001` 与链接校验；所有运行调优参数（`max_cas_rebase_attempts`、CAS 退避/抖动、扇出上限、传播延迟 SLA、重连收敛超时）均显式标注 `[TO_VALIDATE]` |

### 5.3 `[TO_VALIDATE]` 运行参数登记表（`I-22`）

| 参数 | 作用范围 | 当前状态 |
|---|---|---|
| `max_cas_rebase_attempts` | Step 10 转入 `BLOCKED_CAS_BUDGET_EXHAUSTED` 前的有界 CAS rebase 重试上限 | `[TO_VALIDATE]` |
| `cas_rebase_backoff_policy` | CAS rebase 重试间的退避基准、上限与抖动策略 | `[TO_VALIDATE]` |
| `reconciliation_fanout_limit` | Context / Adapter 协调并发扇出上限 | `[TO_VALIDATE]` |
| `forget_propagation_lag_target` | 端到端 G/H 遗忘传播延迟 SLO | `[TO_VALIDATE]` |
| `reconnect_convergence_timeout` | 离线 Adapter 重连收敛超时边界 | `[TO_VALIDATE]` |

### 5.4 一致性处置声明

- **当前状态**：`CONTRACT SPECIFIED / IMPLEMENTATION AND EXECUTION NOT VERIFIED`（契约已规范化 / 实现与执行未验证）。
- 本文档冻结 `CM19-05`（`#3765`）的 Stage-1 规范契约，不宣称 `G-CF-01..20`、`#1144`、`#1151` 或下游 Rust crate 实现已执行或通过验证。面向 `06-memory-context/context-reconciliation.md` 与 `06-memory-context/context-version-immutability-decision.md`（及其 `docs/en/` 与 `docs/zh-CN/` 镜像）的双目标 Stage-2 最小回链均已同步落地，不改变既有 `Unverified` / `NOT RUN` 诚实性声明。
