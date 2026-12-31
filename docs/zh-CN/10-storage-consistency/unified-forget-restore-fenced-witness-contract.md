---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3336"
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3375"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "候选 D/I 联合架构契约中文镜像，待 Owner D 与 Owner I 双方正式批复（approver: null），已更新修复 B-01 CoordinatorEpoch 封印解耦、Witness 只读查询原语、租约权威高可用边界、阶段 4/5 19 步有限格收敛证明与 barrier_state 枚举澄清（#3336、#3375）；尚未证明实现、崩溃注入或生产环境一致性。"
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
    canonical_scope: "Backend-neutral multi-domain Forget, five-phase RESTORE_FENCED coordination, and independent anti-rollback witness contract"
    canonical_scope_id: "consistency-recovery/unified-forget-restore-fenced-witness"
    canonical_scope_keywords:
      - unified-forget
      - restore-fenced
      - five-domain-coordination
      - anti-rollback-witness
      - crash-recovery
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/unified-forget-restore-fenced-witness-contract.md"
    en: "docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md"
    zh-CN: null
---

# 统一 Forget、RESTORE_FENCED 与独立防回滚 Witness 契约

- 版本：1.1.0-draft
- 状态：**Under-Review（候选 D/I 联合契约；依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4，在 Owner D 与 Owner I 双方明确批复前不具规范性效力）**
- 源规范：[候选源规范](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md)
- 源版本：b89425405ca5d9a4ed1f5c8229452c9a405d837f
- 范围：纯架构收敛（#3375、#3336）；严守既有 24 条架构不变量（`I-01`–`I-24`；不新增不变量）；不声称已存在 Rust 实现或运行时一致性（§10 登记全部解冻后实施债务）。

## 1. 权威边界与端到端主链路

本文档是后端无关五域 Forget、五阶段 `RESTORE_FENCED` 恢复与独立防回滚 Witness 验证的候选 D/I 联合架构契约（当前处于 `Under-Review` 且非规范性状态，依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 待 Owner D 与 Owner I 双方明确批复；`approver: null`，`evidence_reference: []`），与 #3178（`five-domain-physical-consistency-and-lock-order.md`）、#3064、#3094、#3096、#3114、#3118、#3132、#3336、#3375 互补且绝不削弱既有约束。

1. **权威划分**：Owner D 是 `ForgetOperationId`、`ForgetFenceCursor`、目标集摘要与单调 `FenceEpoch` 的唯一发行方；权限权威（I）拥有 `PermissionEpoch`，并依据 JF-10（`storage-physical-consistency-contract.md` §2.4）保留独立策略授权与协调器决策权威。协调器严格在 Owner I 的 JF-10 决策权威下执行；`CoordinatorDecisionRecord` 仅为经 Owner I 授权决策的持久化执行/审计证据，绝不构成独立决策权威。存储层仅持久化并强制执行上述值，严禁（MUST NOT）自行铸造、降低、重解释或独立推进。参与者回执仅证明物理持久化，不代表逻辑 Forget 或全局策略完成。
2. **封闭五域集合与锁顺序**：`DomainId` 恰好包含五个必需参与者（每项 `required = 1`）：`primary_canonical`（**D1**，后端无关逻辑主存储，包含逻辑子表面 **D1.a** 主规范表/元数据与 **D1.b** `context_version_store`，内部无环子锁序 `D1.a -> D1.b`；Phase 1 映射至共置主存储/统一事务工作单元，Phase 2+ 映射至独立主库）、`lexical_index`（**D2**）、`vector_index`（**D3**）、`event_store`（**D4**）与 `external_carrier`（**D5**）。D1.b 不是第六个 DomainId、独立回执或独立锁序。缺少、重复或未知注册一律拒绝接纳。所有跨域加锁必须（MUST）遵守 **Rank 0**（严禁持任何库锁发起网络/跨进程 RPC）并严格遵守升序 `D4 -> D1 (D1.a -> D1.b) -> D2 -> D3 -> D5`，禁止逆序加锁。
3. **端到端主链路（`Canonical Write → Context Build → Forget → Old-Backup Restore`）**：
   - *Canonical Write*：D4 接纳源事件，D1 以 D 发行之 `object_generation` 提交规范真相；D2/D3/D5 为派生投影或内容寻址载体，绝不覆盖 D1/D4。
   - *Context Build*：D1.b（`context_version_store`）将上下文头绑定到 D1 真相，并在最终单快照线性化提交/读取边界核验全局屏障与适用 D 围栏。
   - *Forget*：D 将围栏安装与生产者准入/发布串行化；协调器在逻辑线性化前持久化全局拒绝准入屏障（`barrier_state = DENY`），对 D1–D5 执行 prepare/commit，并在异步物理清理完成前持续隐藏受影响内容。
   - *Old-Backup Restore*：旧快照仅是数据而非权威。恢复在 `RESTORE_FENCED`（五门全闭）下执行，对账最新 D/I high-water，通过独立 `AntiRollbackWitness` 密封校验，遇任何 Witness 或权威回退即 fail-closed（`ABORTED_ROLLBACK_DETECTED`）。

## 2. 术语与身份标识

- **IdempotencyToken**：限定于 `(tenant_scope, operation_kind, DomainId)` 的不透明令牌，绑定不可变规范请求摘要，严禁跨租户或跨操作复用。
- **FenceScopeKey 与 FenceEpoch**：`fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`（遵循 #3178）。`FenceEpoch`（`fence_generation`）由 D 发行并**严格在精确 `fence_scope_key` 内**单调；不同分区或不同目标 Scope 的代次相互独立，严禁（MUST NOT）互相比较，也不得以提交游标、时间戳或权限 epoch 替代。
- **BarrierState（`barrier_state ∈ {DENY, OPEN}`）**：运行时全局准入屏障状态枚举（`DENY` 阻断受保护流量；`OPEN` 放行正常非遗忘流量）。本契约中全部 `OPEN` 字面量均严格指代该运行时枚举值 `barrier_state = OPEN`，绝非治理未决项或待办状态。
- **RestoreId 与 CoordinatorEpoch**：`RestoreId` 标识一次恢复谱系（重试复用）；`CoordinatorEpoch` 为严格单调的协调器 fencing 令牌，故障切换时必须严格递增，并与 `five-domain-physical-consistency-and-lock-order.md` 中的 `fencing_epoch` 共享同一共识租约权威源（§7.2）。
- **ParticipantReceipt**：经持久化读回确认的回执，绑定 `DomainId`、操作/恢复 ID、规范语义 `request_digest`、`fence_generation`、`committed_epoch`、`rebound_epoch`（不变量：`committed_epoch <= rebound_epoch`，其中 `committed_epoch` 记录实际执行持久变更的任期，`rebound_epoch` 记录故障切换重绑定后的当前活跃任期）、参与者本地持久化位置、处置结果与完整性摘要。
- **CoordinatorDecisionRecord**：协调器账本中记录经 Owner I 依据 JF-10（`storage-physical-consistency-contract.md` §2.4）授权之终态决策（`COMMIT` 或 `ABORT_PRE_COMMIT`）的持久化执行/审计证据（绝非独立决策权威），绑定 `operation_id`/`RestoreId`、`decision_epoch`（首次持久落盘该授权决策的 `CoordinatorEpoch`）、`takeover_epoch`（不变量：`decision_epoch <= takeover_epoch`，继任者接管时单调更新）与不可变 `semantic_seal_digest`。
- **Witness tuple**：`(tenant_scope, witness_epoch, fence_scope_key, fence_generation, semantic_seal_digest)`，配合独立单任期信封 `issuer_tenure_meta`。`witness_epoch` 在 Witness 自身的 `tenant_scope` 账本域内严格单调；`fence_generation` 严格按精确 `fence_scope_key` 单调；`semantic_seal_digest` 承诺规范状态且严格排除 `CoordinatorEpoch`（§7.1）。
- **隐藏（Hidden）**：对所有普通读取、搜索、导出、缓存、快照、投递与派生发布路径不可访问。

## 3. 后端无关参与者 Port（`memory-storage`）

`ForgetParticipant` 与 `RestoreParticipant` 是位于后端无关 `memory-storage` 边界的规范性抽象（具体适配器实现它们；`memory-storage` 严禁（MUST NOT）依赖 具体存储适配器包、驱动依赖或适配器错误类型）。

```rust
trait ForgetParticipant: Send + Sync {
    fn domain_id(&self) -> DomainId;
    fn prepare_forget(&self, req: &ForgetRequest) -> Result<ForgetPreparedReceipt, ParticipantError>;
    fn commit_forget(&self, prepared: &ForgetPreparedReceipt) -> Result<ParticipantReceipt, ParticipantError>;
    fn resolve_forget(&self, id: &ForgetIdentity) -> Result<ForgetResolution, ParticipantError>;
}

trait RestoreParticipant: Send + Sync {
    fn domain_id(&self) -> DomainId;
    fn close_restore_gate(&self, req: &RestoreRequest) -> Result<ParticipantReceipt, ParticipantError>;
    fn stage_restore(&self, req: &RestoreRequest) -> Result<RestoreStageReceipt, ParticipantError>;
    fn reconcile_restore(&self, req: &RestoreRequest) -> Result<RestoreReconcileReceipt, ParticipantError>;
    fn commit_prepared_restore(&self, req: &RestoreRequest) -> Result<RestoreCommitPreparedReceipt, ParticipantError>;
    fn activate_restore(&self, req: &RestoreRequest) -> Result<ParticipantReceipt, ParticipantError>;
    fn release_restore_gate(&self, req: &RestoreRequest) -> Result<ParticipantReceipt, ParticipantError>;
    fn abort_restore(&self, req: &RestoreAbortRequest) -> Result<RestoreSafeAbortReceipt, ParticipantError>;
    fn release_restore_abort_gate(&self, req: &RestoreAbortRequest) -> Result<ParticipantReceipt, ParticipantError>;
    fn resolve_restore(&self, id: &RestoreIdentity) -> Result<RestoreResolution, ParticipantError>;
}
```

**强制 Port 与失败闭环规则**：
1. 每次请求必须携带 `tenant_scope`、`DomainId`、`ForgetOperationId`/`RestoreId`、`IdempotencyToken`、规范版本化请求摘要、发行方认证证明、`fence_scope_key`/`fence_generation`、`CoordinatorEpoch` 与链路追踪 ID。本地挂钟时间仅用于诊断。
2. 规范语义 `request_digest` 仅覆盖不可变操作语义（`tenant_scope`、`DomainId`、`ForgetOperationId`/`RestoreId`、`IdempotencyToken` 及目标/清单/状态摘要），**不包含**单次任期 `CoordinatorEpoch`。相同身份 + 相同语义摘要绝不重复执行状态副作用：同 `CoordinatorEpoch` 返回原始持久化回执（`committed_epoch == rebound_epoch`）；发生协调器故障切换并携带严格更新的 `CoordinatorEpoch` 重放时（含 `abort_restore` 与 `release_restore_abort_gate`），参与者须校验单调 `CoordinatorEpoch` 围栏（对过期协调器返回 `STALE_COORDINATOR`），不得返回 `IDEMPOTENCY_CONFLICT`，而应保留原始 `committed_epoch`、执行摘要与结果并重新签发/重绑定 `rebound_epoch = 当前 CoordinatorEpoch`（`committed_epoch <= rebound_epoch`）的持久化 `ParticipantReceipt`。相同身份 + 变更语义摘要返回 `IDEMPOTENCY_CONFLICT`。`resolve_forget` / `resolve_restore` 严格只读，绝不新建操作或推进围栏。
3. 参与者**仅在**持久化读回 intent/projection/receipt 后方可回报成功。超时、断连或丢失 ACK 均为 `PARTICIPANT_STATE_UNKNOWN`——**严禁**静默吞错、视为成功或视为中止。
4. `activate_restore` 仅记录就绪，严禁（MUST NOT）打开可见性。可见性**仅能**在持久化 `COMMIT`、五个激活回执、最终 Witness 验证以及持久化 `READY` + Witness seal 读回全部完成后，通过幂等 `release_restore_gate`（或等价持久化 `READY` 观测边界校验）释放。
5. 幂等 `abort_restore` 与 `release_restore_abort_gate` **仅允许**在阶段 1–3 执行（阶段 4 持久化 `COMMIT` 后严禁/MUST NOT 调用）；每次调用必须（MUST）绑定 `RestoreId`、`CoordinatorEpoch` 与 `state_digest`。`abort_restore` 仅丢弃私有暂存、证明原线上映像完好并持久化读回 `RestoreSafeAbortReceipt`，同时保持参与者本地门关闭；仅当五份持久化 `RestoreSafeAbortReceipt`、Witness 一致性核验与持久化提交前中止决策全部读回后，协调器方可在全局准入屏障维持 `DENY` 的前提下向 D1–D5 派发幂等 `release_restore_abort_gate`（未知 ACK 必须通过同一身份的只读 `resolve_restore` 解析）。

### 3.1 确定性错误分类与闭合失败转换

后端错误字符串仅用于诊断，严禁（MUST NOT）改变协调器状态机决策；所有失败必须确定性映射到闭合的 fail-closed 结果：

| 错误码 | 触发条件 | 强制协调器转换（零静默吞错） |
|---|---|---|
| `INVALID_REQUEST`、`UNKNOWN_DOMAIN`、`MISSING_REQUIRED_PARTICIPANT`、`DUPLICATE_REQUIRED_PARTICIPANT`、`UNAUTHENTICATED_ISSUER` | 请求格式非法、D1–D5 注册非法或发行方证明无效 | 产生副作用前拒绝；保持任何既有门关闭 |
| `STALE_COORDINATOR` | `CoordinatorEpoch` 低于已持久化代次 | 拒绝过期协调器；保持全门关闭；零修改 |
| `IDEMPOTENCY_CONFLICT` | 同一 `ForgetOperationId`/`RestoreId` 或 `IdempotencyToken` 以不同规范语义 `request_digest` 重提 | 产生任何状态修改前拒绝冲突请求；必须（MUST）原样保留原始持久化操作记录、回执、阶段/终态、fence 及所有活动门/全局 `DENY` 不变（若原操作处于非终态，则仍可按既有状态机规则以原始 `request_digest` 恢复/完成；若原操作已处于 `ABORTED_ROLLBACK_DETECTED` 等终态，则必须（MUST）永久保持终态且 MUST NOT 恢复、完成或解除）；冲突请求本身严禁（MUST NOT）将非终态操作升级为 `ABORTED_ROLLBACK_DETECTED` |
| `FENCE_REGRESSION`、`FENCE_CONFLICT`、`INTEGRITY_FAILURE` | 同一 `fence_scope_key` 下更低的 `fence_generation`（`FENCE_REGRESSION`）、相同 fence 对但 `semantic_seal_digest`/目标/权威状态变更或 Witness/权威 fence 分叉（`FENCE_CONFLICT`），或规范摘要不匹配、schema 完整性不匹配、无效 MAC/签名（`INTEGRITY_FAILURE`） | 进入终态 `ABORTED_ROLLBACK_DETECTED`（与 §5.2 终态触发条件严格 1:1 对齐）；保留取证证据；拒绝所有受保护访问 |
| `PARTICIPANT_UNAVAILABLE`、`WITNESS_UNAVAILABLE`、`PARTICIPANT_STATE_UNKNOWN`、`DURABILITY_FAILURE` | 参与者/Witness 不可达、超时、未知 ACK 或读回失败 | 进入 `DEGRADED_FENCED`；保持全局屏障与全门关闭；使用同身份有界重试（`resolve_*` / `resolve_seal` / `read_high_water`）后升级人工介入 |
| `RESTORE_VALIDATION_FAILED` | 暂存映像或权威投影未通过阶段 2/3 校验 | 仅在证明安全后清理私有暂存；保持线上门关闭直至安全中止或新谱系 |
| `SERIALIZATION_CONFLICT` | 与并发屏障/围栏 CAS 竞争失败 | 解析原身份结果；绝不铸造替代令牌 |

## 4. 五域统一 Forget 与全局准入屏障

单一持久化、线性一致的**全局准入屏障**同时统辖 D1–D5 的 Forget 与 Restore（本节全部 `DENY` 与 `OPEN` 字面量均严格指代运行时状态枚举 `barrier_state ∈ {DENY, OPEN}`）：
- **唯一线性化权威与严格单调 `barrier_epoch`**：单一持久化、线性一致的屏障权威（Phase 1 Local-First 下与 D1 `primary_canonical` 共置于统一 `SqliteUnitOfWork`；Phase 2+ 分库部署下为 D1–D5 共同可达的单一协调器/D1 线性化控制面权威）持有唯一权威记录 `(barrier_state ∈ {DENY, OPEN}, barrier_epoch, operation_id, coordinator_epoch, state_digest)`，其中 `barrier_epoch` 严格单调递增。
- **先于线性化建立与按操作专用的原子 CAS 释放**：`barrier_state = DENY` 必须（MUST）在逻辑 Forget 或 Restore 线性化前持久化提交（推进 `barrier_epoch`），并持续生效直至全部五个参与者本地门均已持久化关闭并读回。全局 `barrier_state: DENY -> OPEN` 必须（MUST）通过单次原子比较并交换（CAS）完成，严格将 `barrier_epoch` 递增 `+1`，并校验当前 `operation_id`、`barrier_epoch` 与 `CoordinatorEpoch`（竞争失败或过期 CAS 返回 `SERIALIZATION_CONFLICT` 并维持 `DENY`），且严格遵循以下操作专属释放契约：
  - **Restore 释放 CAS**：同时以当前 `CoordinatorEpoch`、持久化 `READY`、精确 Witness seal（`semantic_seal_digest`）、全部五份持久化参与者 `release_restore_gate` 回执以及匹配的 `RestoreId`/`state_digest` 为前置条件。
  - **Restore 提交前中止 CAS** *（仅限阶段 1–3；阶段 4 持久化 `COMMIT` 后严禁使用）*：同时以当前 `CoordinatorEpoch`、匹配的 `RestoreId` 与当前 `barrier_epoch`、全部五份持久化 `RestoreSafeAbortReceipt` 证明（确认私有暂存已丢弃且原有线上映像完好）、Witness 一致性核验（确认无已提交更新元组）、持久化提交前中止决策、在全局屏障维持 `DENY` 期间读回的全部五份持久化 `release_restore_abort_gate` 回执以及匹配的 `state_digest` 为前置条件（任何崩溃或未知回执均维持 `DENY` 并按同一 `RestoreId` 幂等恢复）。
  - **Forget 释放 CAS**：同时以当前 `CoordinatorEpoch`、匹配的 `ForgetOperationId` 与当前 `barrier_epoch`、持久化 D 签发 `(fence_scope_key, fence_generation)`、经持久化读回核验的全部五份参与者 `commit_forget` 回执以及匹配的 `state_digest` 为前置条件。
  - **Forget 决策前中止 CAS** *（仅限提交决策前；持久化 `commit_forget` 决策后严禁使用）*：同时以当前 `CoordinatorEpoch`、匹配的 `ForgetOperationId` 与当前 `barrier_epoch`、持久化决策前中止证明（确认零围栏提交且全部已 prepare 参与者已回滚或保持 fenced）以及匹配的 `state_digest` 为前置条件。
- **线性化最终边界强校验（零陈旧 `barrier_state = OPEN`）**：D1（含 D1.b）–D5 的每条受保护读、写、搜索、导出、快照、投递、重建与发布路径，都必须（MUST）在**最终可见性/提交边界**读取或同步核验线性化屏障权威及其当前 `barrier_epoch`（及适用围栏）；仅准入时检查、未经验证的本地缓存以及异步/最终一致副本严禁（MUST NOT）授权 `barrier_state = OPEN`。任何权威不可用、网络分区、状态不可读回或 `barrier_epoch` 失配一律 Fail-Closed 维持 `DENY`（`DEGRADED_FENCED`）。; **禁止静默释放**：任一参与者未确认关门即进入 `DEGRADED_FENCED`，按同身份有界重试并升级人工介入；超时或部分 ACK 严禁（MUST NOT）释放屏障。

**Forget 生命周期**：
1. 校验发行方、规范请求与 D1–D5 注册；D 将围栏安装与生产者准入/发布串行化。
2. 协调器持久化意图并向 D1–D5 分发 `prepare_forget`；各参与者持久化封闭可见性后返回 prepared 回执。
3. 仅当全部五个 prepared 回执一致匹配 `(tenant_scope, ForgetOperationId, target_digest, fence_scope_key, fence_generation)`，协调器方持久化提交决策并向 D1–D5 分发 `commit_forget`（未知 ACK 通过 `resolve_forget` 解析）。
4. 仅当全部五份持久化 `commit_forget` 回执均经读回核验后，协调器方可执行 **Forget 释放 CAS**（`barrier_state: DENY -> OPEN`，`barrier_epoch + 1`），绑定 `(CoordinatorEpoch, ForgetOperationId, 当前 barrier_epoch, D 签发围栏, 5 份持久化 commit 回执, state_digest)`。解除全局准入屏障仅恢复正常非遗忘业务流量；被遗忘对象在 D1–D5 全域仍永久受持久化 D 签发围栏抑制，严禁（MUST NOT）重新可见。Forget 释放 CAS 前崩溃一律维持 `DENY`（Fail-Closed），通过 `resolve_forget` 幂等前滚后再执行 CAS；任何过期 Forget CAS 或并发操作身份失配均返回 `SERIALIZATION_CONFLICT` 并维持 `DENY`。
5. 提交决策前失败仅在可证明无围栏提交且已 prepare 参与者已回滚或保持 fenced 时方可中止（仅在取得持久化中止证明后，通过绑定同一 `ForgetOperationId`、`barrier_epoch` 与 `CoordinatorEpoch` 的原子中止 CAS 解除 `DENY`）；提交决策后失败**仅允许前滚**。可见性封闭后物理清理幂等推进，清理延迟绝不重新开放可见性。

## 5. 五阶段 `RESTORE_FENCED` 状态机

### 5.1 收敛规范状态空间

协调器状态机由 **5 个顺序阶段**、**2 个边界态**（`IDLE`、`READY`）与 **2 个闭门故障态**（`DEGRADED_FENCED`、`ABORTED_ROLLBACK_DETECTED`）构成。`RESTORE_FENCED` 是贯穿五阶段与两故障态的统一闭门不变量（非冗余中间态）。

`IDLE → PHASE_1_FENCE_SNAPSHOT → PHASE_2_STAGE_VALIDATE → PHASE_3_RECONCILE → PHASE_4_COMMIT_PREPARED → PHASE_5_ACTIVATE → READY`

| 阶段 | 进入前提 | 必需动作（短本地事务；Rank 0 严禁跨 RPC 持有库锁） | 退出谓词（须持久化读回） |
|---|---|---|---|
| **1. `PHASE_1_FENCE_SNAPSHOT`** | 已认证 `RestoreRequest`；D1–D5 已注册；Witness 可达；无冲突 `RestoreId` | 持久化 `RestoreId` 与全局拒绝屏障（`barrier_state = DENY`）；关闭全部五门（在 V3 OD-01/#3178 的 Phase 1 Local-First 中，同置于 Phase 1 主存储的 D4、D1 含 D1.b 与 D2 必须（MUST）在外部 RPC 前通过统一排他写事务工作单元原子提交屏障与闭门状态）；采集源快照 ID、权威水位、参与者 high-water 与先前 Witness tuple；密封阶段 1 `semantic_seal_digest` | 五门持久化关闭；快照清单与阶段 1 Witness seal 读回一致 |
| **2. `PHASE_2_STAGE_VALIDATE`** | 阶段 1 回执与 Witness seal 已验证；五门保持关闭 | 私有暂存 D1–D5 恢复映像；校验 Schema、完整性、租户范围、跨域引用、事件/上下文谱系与水位边界 | 全部 5 份 stage 回执绑定同一 `RestoreId`/清单摘要；零暂存可见性；阶段 2 Witness 校验通过 |
| **3. `PHASE_3_RECONCILE`** | 阶段 2 完成；D/I 权威可达；五门保持关闭 | 重放权威 D Forget 围栏/投影与 I `PermissionEpoch`；对账生产者屏障与规范水位；基于合资格行重建 D2/D3；清理/抑制不合格 D5 引用；拒绝围栏后派生 | 各域证明已应用水位 >= 权威要求；零账本缺口/未知态；全部 5 份对账回执匹配公共摘要 |
| **4. `PHASE_4_COMMIT_PREPARED`** | 阶段 3 完成；Witness tuple 单调；当前 `CoordinatorEpoch` 有效 | 持久化单一 `CoordinatorDecisionRecord`（`COMMIT`、`decision_epoch`、`semantic_seal_digest`）；在 Witness 以独立 `issuer_tenure_meta` 密封 commit-intent `semantic_seal_digest`（若 ACK 丢失并切换至 `E+1`，须先调用只读 `resolve_seal`/`read_high_water` 再按相同 `semantic_seal_digest` 续接）；在五门保持关闭下向 D1–D5 分发幂等 `commit_prepared_restore` | 持久化 `CoordinatorDecisionRecord`（`COMMIT`）、Witness seal（`semantic_seal_digest`）与全部 5 份 commit-prepared 回执读回并绑定同一 `RestoreId`、有效 `committed_epoch <= rebound_epoch` 与摘要 |
| **5. `PHASE_5_ACTIVATE`** | 阶段 4 完成；Witness 校验已提交 `semantic_seal_digest`；无分叉/回退 | 向 D1–D5 分发 `activate_restore`；待全部 5 份激活回执持久化且最终 Witness 校验通过后，持久化并读回 `READY` + Witness seal；在**单一全局准入屏障保持 `DENY`** 下向 D1–D5 分发 `release_restore_gate`；**仅在全部 5 份释放回执均读回后**通过原子 CAS（`barrier_epoch + 1`）将 `barrier_state: DENY -> OPEN`，条件同时绑定 `(CoordinatorEpoch, 持久化 READY, 精确 Witness semantic_seal_digest, 全部 5 份释放回执, RestoreId, state_digest)` | 全部 5 份激活回执、持久化 `READY` + Witness seal、全部 5 份参与者门释放回执及全局屏障原子解除均针对已提交 epoch 与摘要校验通过 |

### 5.2 转换不变量与崩溃恢复

- **单调且不可跳步**：状态转换绝不跳过阶段、降低 epoch 或凭耗时推断缺失回执。
- **提交分界点**：持久化 `COMMIT` 前（阶段 1–3），经证明的安全中止须先执行 `abort_restore`（在保持本地门关闭下清理私有暂存并保留原线上映像），核验全部五份持久化 `RestoreSafeAbortReceipt` 与 Witness 一致性并持久化提交前中止决策，在全局屏障维持 `DENY` 期间向 D1–D5 派发幂等 `release_restore_abort_gate`，且**仅能**在全部五份持久化中止门释放回执读回后，经 §4 **Restore 提交前中止 CAS**（`barrier_state: DENY -> OPEN`，`barrier_epoch + 1`）退回 `IDLE`（任何崩溃或未知回执均维持 `DENY` 并进入闭门恢复）；持久化 `COMMIT` 后（阶段 4–5）**仅允许前滚**，禁止中止或回退旧映像。; **`DEGRADED_FENCED`（可重试故障态）**：任一非终态遇可用性或未知结果时进入。保持全门关闭；仅在通过持久化回执与只读 Witness `resolve_seal`/`read_high_water` 读回重新证明全部谓词后，以相同 `RestoreId` 与严格更大的 `CoordinatorEpoch` 从原中断阶段幂等恢复（对已执行幂等步骤——含部分 `abort_restore`/`release_restore_abort_gate` 及阶段 4 Witness 封印丢失 ACK——按 §3 规则 2 与 §7.1 执行纪元重绑定，不重复变更状态，绝不触发 `IDEMPOTENCY_CONFLICT` 或误报 `ABORTED_ROLLBACK_DETECTED`）。未受影响租户范围仅在隔离显式、持久且独立验证防泄漏时方可继续。; **`ABORTED_ROLLBACK_DETECTED`（终态故障）**：任一阶段仅在触发 §3.1 终态故障条件时进入：真实 Witness/权威回滚或围栏回退（`FENCE_REGRESSION`）、Witness/权威围栏分叉或同围栏对下 `semantic_seal_digest`/目标/权威状态变更（`FENCE_CONFLICT`），或规范摘要失配、Schema 完整性失配、无效 MAC/签名（`INTEGRITY_FAILURE`）——绝不因被拒绝的 `IDEMPOTENCY_CONFLICT` 重复请求触发（此类冲突请求须原样保留原 `RestoreId`：非终态操作仍可按原 `request_digest` 恢复，已终态 `RestoreId` 须永久保持终态不可恢复）。对该 `RestoreId` 为终态；禁止自动重试、本地备份覆盖或时钟比较释放，必须经人工取证审查并签发新 `RestoreId` 与严格更新的 Witness tuple。; **严格 `READY` 序与全局原子可见性**：持久化 `READY` + Witness seal 必须（MUST）严格**先于**任何 `release_restore_gate` 指令完成读回；且在**全部 5 份**参与者门释放回执持久化读回并由线性化屏障权威提交原子 CAS（`barrier_epoch + 1`）翻转单一全局准入屏障（`barrier_state: DENY -> OPEN`，条件绑定 `(CoordinatorEpoch, READY, Witness seal, 全部 5 份释放回执, RestoreId, state_digest)`）前，外部读写/查询必须（MUST）持续保持拒绝（任一参与者单独释放或陈旧缓存 `OPEN` 绝不得提前暴露局部跨域状态）。若在 `READY`、部分门释放与屏障 CAS 之间崩溃，全局屏障保持 `DENY`（Fail-Closed），恢复仅重放剩余幂等门释放并在五域齐备后执行原子 CAS。
**5.3 阶段 4/5 19 步有限格收敛证明**: 一旦协调器持久化 `CoordinatorDecisionRecord(COMMIT, decision_epoch, semantic_seal_digest)`，阶段 4 与阶段 5 的提交后执行构成高度为 19 的**有限并半格（finite join-semilattice）`(L, ⊑)`**（`S01 ⊑ S02 ⊑ ... ⊑ S19`）。每一步状态推进均严格单调、幂等，且由不可变 `(RestoreId, semantic_seal_digest)` 键控，而非易变 `CoordinatorEpoch`：
- `S01` | `COMMIT_DECISION_DURABLE` | `CoordinatorDecisionRecord`（Owner I JF-10 授权 `COMMIT` 证据、`decision_epoch <= takeover_epoch`、`semantic_seal_digest`） | 记录 `takeover_epoch = E_new`；仅允许前滚 ;; `S02` | `WITNESS_PHASE4_SEALED` | Witness 对精确 `semantic_seal_digest`（不含 `CoordinatorEpoch`）的持久化封印 | 调用只读 `resolve_seal` / `read_high_water`；已存在则直接采纳，否则以相同 `semantic_seal_digest` + `issuer_tenure_meta(E_new)` 提交 `seal`; `S03` | `WITNESS_PHASE4_VERIFIED` | `verify` 确认 `semantic_seal_digest` 与单调 `(witness_epoch, fence_generation)` | 在 `E_new` 下重新校验读回封印 ;; `S04`–`S08` | `COMMIT_PREPARED_D4..D5`（5 步：D4、D1、D2、D3、D5） | 5 份持久化 `RestoreCommitPreparedReceipt`（`committed_epoch <= rebound_epoch`） | 调用只读 `resolve_restore`；幂等重放以重绑定 `rebound_epoch = E_new`，零 `IDEMPOTENCY_CONFLICT`; `S09`–`S13` | `ACTIVATED_D4..D5`（5 步：D4、D1、D2、D3、D5） | 5 份持久化 `activate_restore` `ParticipantReceipt`（`committed_epoch <= rebound_epoch`，本地门仍关闭） | 调用 `resolve_restore`；在 `E_new` 下幂等补齐缺失或未重绑定域 ;; `S14` | `WITNESS_FINAL_VERIFIED` | 最终 Witness `verify` / `read_high_water` 确认零分叉/回退 | 在 `E_new` 下只读复核; `S15` | `READY_DURABLE` | 协调器持久化 `READY` + Witness seal 读回（`barrier_state` 仍为 `DENY`） | 读回 `READY` 或在 `E_new` 下幂等落盘 ;; `S16`–`S18` | `GATES_RELEASED_QUORUM`（`S16`：D4/D1；`S17`：D2/D3；`S18`：D5——全部 5 份持久化 `release_restore_gate` 回执） | 在 `barrier_state == DENY` 下全部 5 份参与者门释放回执读回完成 | 在 `E_new` 下幂等重放剩余 `release_restore_gate`; `S19` | `BARRIER_OPEN_TERMINAL` | 原子 CAS 翻转 `barrier_state: DENY -> OPEN`（`barrier_epoch + 1`），绑定 `(E_new, READY, semantic_seal_digest, 5 份释放回执)` | 唯一终态顶元；过期 CAS 以 `SERIALIZATION_CONFLICT` 拒绝
**收敛性论证：** （1）*有限性与单调性*：`L` 仅含 19 个有序状态，且提交后任何转换严禁回退（禁止 `S_k -> S_j` 且 `j < k`）。（2）*纪元解耦幂等性（B-01 彻底闭合）*：由于参与者 `request_digest`（§3 规则 2）与 Witness `semantic_seal_digest`（§7.1）均严格排除 `CoordinatorEpoch`，在任意 `S_k` 发生崩溃或 ACK 丢失并切换至 `takeover_epoch = E+1` 时，新协调器均可通过只读 `resolve_seal` / `read_high_water` / `resolve_restore` 精确还原已持久化进度、重绑定 `rebound_epoch = E+1`（`committed_epoch <= rebound_epoch`）并严格向 `S19` 推进，实现零重复变更、零 `IDEMPOTENCY_CONFLICT` 与零误报 `ABORTED_ROLLBACK_DETECTED`。（3）*闭合故障出口与活性边界*：`DEGRADED_FENCED` 为可重试的 fail-closed 保持态（保持 `barrier_state = DENY` 与当前 `S_k`）：在依赖永久/未恢复不可用期间系统无限期安全围栏于 `DEGRADED_FENCED`（零不安全可见性），一旦依赖恢复则经受控/运维续接重放单调收敛至 `S19`；真实密码学或回滚违规终态停机于 `ABORTED_ROLLBACK_DETECTED`。

## 6. 五域专属门禁增量要求（D1–D5）

全部五个域均遵守 §§3–5 公共规则（Rank 0 锁外 I/O、最终边界屏障校验、私有暂存、绑定同一 `RestoreId`/语义摘要、`committed_epoch <= rebound_epoch` 回执追踪、`resolve_*` 读回恢复、以及全局 `READY` + Witness seal 前禁止本地开门——仅在阶段 1–3 提交前安全中止路径中，于持久化提交前中止决策与 Witness 一致性核验完成后允许通过 `release_restore_abort_gate` 释放）。各域专属义务：

| 域 | 权威角色 | 专属 Forget 与恢复门增量要求 |
|---|---|---|
| **D1 `primary_canonical`** *（含 D1.a 主规范表与 D1.b `context_version_store`，子锁序 `D1.a -> D1.b`；Phase 1 共置主存储，Phase 2+ 独立主库）* | 规范主真相、操作账本及 D1.b 上下文版本/头/pinned-truth 引用 | 暂存前关闭读/写/查询/快照/导出；校验 D 围栏代次、提交游标与 `PermissionEpoch`；拒绝低于权威/Witness 水位的候选；统一 D1 投影覆盖历史 `context_forget_fences`（历史状态不得降低围栏）；强制 `D1.a` 与 `D1.b` 单快照线性化读边界；在 Phase 1 Local-First（V3 OD-01/#3178）中，D1（含 D1.b）必须（MUST）与同库 D4、D2 共同在统一事务工作单元（排他写事务）内原子完成阶段 1 屏障/闭门持久化，且严禁跨 RPC 持有库锁。 |
| **D2 `lexical_index`** | 派生全文索引（非权威） | 封闭搜索/导出/重建；对照 D1 快照核验暂存索引或仅基于 Forget/权限对账后合资格行重建；READY 与门释放前禁止发布。 |
| **D3 `vector_index`** | 派生向量与水位（非权威） | 持久化 `restore_gate_state` 在门关闭、过期、未知或失配时，必须（MUST）在开启写事务前拒绝 `begin_write`，在读取向量/返回命中前拒绝 `search`，并拦截批量导入、压缩、重建与水位推进。 |
| **D4 `event_store`** | 权威事件接纳与 Forget 投影 | 封闭载荷读取、事件接纳、outbox 重放与重建；将 `authoritative_forget_projections` 与 `authoritative_target_fences` 统一绑定到协调器身份；拒绝空/未绑定投影、缺口、未知结果与围栏后派生。 |
| **D5 `external_carrier`** | 内容寻址外部对象、备份与清单（对象存在不构成权威） | 隔离暂存清单/对象；阶段 3 对账完整引用图；经 `QUARANTINED -> SWEEP_RESERVED -> SWEEP_ELIGIBLE -> SWEPT`（有限 `max_upload_ttl <= 900s` 并与 `max_offline_witness_sync_lease_ms` 对账、`D4 -> D1` 持久落盘 `SWEEP_RESERVED` 围栏阻断新引用、Rank 0 锁外清理）幂等抑制并物理清理已遗忘、过期、撤销或孤儿对象及全部可达引用；绝不以对象存在推断有效性或成功。 |

## 7. 独立 `AntiRollbackWitness`

### 7.1 故障域隔离、单调性命名空间键、B-01 解耦封印绑定与 Port

`AntiRollbackWitness` 必须（MUST）位于独立故障域（独立信任根、凭据与持久化单调存储——绝不得仅存放在可与 D1–D5 一并回滚的数据库、备份、快照、卷或云控制面中）。

- **分离单调性命名空间（与 #3178 对齐）**：
  - `witness_epoch`：Witness 自身 `tenant_scope` 账本域内的无符号严格单调计数器（独立于 D 的围栏代次）。每个新接受的 tuple 在 `tenant_scope` 内必须（MUST）具有严格更大的 `witness_epoch`。
  - `fence_generation`：**严格**限定于精确 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 的无符号单调计数器。新 tuple 必须（MUST）满足 `fence_generation >= last_accepted[fence_scope_key]`。同一租户内 Partition A / Scope X 已记录的更高 `fence_generation`，严禁（MUST NOT）导致 Partition B / Scope Y 上合法的较低 `fence_generation` 被误判为回滚。
  - 相同 `(witness_epoch, fence_scope_key, fence_generation)` **仅**在精确幂等重放（相同操作 ID、tuple 与 `semantic_seal_digest`，即使故障切换导致 `issuer_tenure_meta.coordinator_epoch` 推进）时接受。任何回退、`semantic_seal_digest` 变更、分叉、nonce 重复且语义载荷变更或 MAC/签名无效均 fail-closed（`ABORTED_ROLLBACK_DETECTED`）。   - `seal`、`verify`、`resolve_seal`、`read_high_water` 与崩溃恢复读回必须（MUST）使用完全一致的 `(tenant_scope, fence_scope_key)` 键。
- **解耦密码学绑定（`semantic_seal_digest` vs. `issuer_tenure_meta` — B-01 彻底修复）**：
  - **`semantic_seal_digest`（不可变语义承诺——严格排除 `CoordinatorEpoch`）**：规范域分离字节，绑定 `(d_authority_ledger_id, namespace_or_partition_id, forget_target_scope_digest, d_checkpoint_id, d_checkpoint_digest, witness_profile_id, operation_id_or_restore_id, phase, witness_epoch, fence_scope_key, fence_generation, state_digest)`（其中 `state_digest` 承诺 D1–D5 语义回执摘要、清单、权威水位、`PermissionEpoch`、先前 tuple 与状态根）。跨账本、跨分区、跨目标 Scope、跨 checkpoint、改摘要或跨 profile 替换即使签名有效也必须（MUST）拒绝。   - **`issuer_tenure_meta`（独立单任期信封）**：携带 `(coordinator_epoch, issuer_signature_or_mac, lease_token_ref)`。Witness 对照权威租约纪元校验单调 `coordinator_epoch`（对过期协调器返回 `STALE_COORDINATOR` 且零账本写入）。若继任协调器携带严格更高的 `coordinator_epoch` 重试阶段 4 丢失 ACK 的 `seal`，且其 `semantic_seal_digest` 与 `(tenant_scope, operation_id_or_restore_id, phase)` 已提交记录完全一致，Witness 必须（MUST）将其视为幂等命中（返回针对当前任期重认证的持久化 `WitnessSeal`），严禁（MUST NOT）误报 `ABORTED_ROLLBACK_DETECTED`。密钥轮换单调并保留未过期证明校验能力；私钥永不进入回执或日志。
- **ACK 丢失故障切换恢复协议（`resolve_seal` 与 `read_high_water`）**：超时/ACK 丢失或切换至 `E+1` 后重试 `seal` 前，继任协调器必须（MUST）先调用只读 `resolve_seal` 与 `read_high_water` 查验已提交 Witness 状态（不推进 `witness_epoch`）。若精确 `semantic_seal_digest` 已封印，则直接采纳持久化 `WitnessSeal` 并前滚；若未封印，则携带完全相同的 `semantic_seal_digest` 与新 `issuer_tenure_meta(E+1)` 提交 `seal`。

```rust
trait AntiRollbackWitness: Send + Sync {
    fn seal(&self, req: &WitnessSealRequest) -> Result<WitnessSeal, WitnessError>;
    fn verify(&self, proof: &WitnessProof) -> Result<VerifiedWitnessTuple, WitnessError>;
    fn resolve_seal(&self, query: &WitnessSealLookup) -> Result<Option<WitnessSeal>, WitnessError>;     fn read_high_water(&self, scope: &WitnessScopeQuery) -> Result<WitnessHighWater, WitnessError>;
}
```

`resolve_seal` 与 `read_high_water` 严格为只读线性化查询（绝不修改状态或推进 `witness_epoch`）。任何 Witness API 均不得支持递减、重置、从备份恢复或调用方自选较低 epoch。
### 7.2 Witness 配置 Profile、协调器租约权威高可用、时序边界与 Fail-Closed 真值矩阵

1. **`LocalHardwareWitness`**：采用带认证策略的 TPM 2.0 NV 单调计数器（或等价隔离硬件单调介质；NV 递增即线性化点；支持时密封密钥不可导出）。OS Keychain / Secure Enclave 仅可在与硬件单调计数器配对时持有签名密钥。普通文件、软件钥匙串或同机随库计数器均无效。硬件清除/重置/失去 attestation 即配置失效（禁止从备份冷启；换机迁移须经独立认证交接证明严格更新的 tuple）。
   - **TPM 2.0 NV 递增限流与闪存磨损保护**：实现必须（MUST）对 `TPM2_NV_Increment` 施加有界限流与合并纪元/批处理写入预算，防止高频操作或重试循环耗尽 TPM NV 闪存擦写寿命或引发 NV 磨损 DoS，同时严禁跳过或削弱已提交 Forget/Restore 线性化点的持久化。具体限流与写预算阈值标注为 `[TO_VALIDATE]`，待 Owner I 在未决 Issue `#3582` 中完成硬件配置校准；触发限流或 NV 写预算耗尽时必须（MUST）fail-closed 进入 `DEGRADED_FENCED`（严禁绕过硬件单调性）。
   - **字典攻击（Dictionary Attack，DA）锁定处置与恢复**：任何 `TPM_RC_LOCKOUT` 或硬件字典攻击锁定事件均必须（MUST）立即 fail-closed 进入 `DEGRADED_FENCED`，零回退至软件计数器、本地文件或未校验状态。自动调用方必须（MUST）实施有界退避/熔断，避免重试延长锁定时长。恢复必须（MUST）经认证且受策略授权的 DA 锁定重置（`TPM2_DictionaryAttackLockReset` 或等价硬件证明恢复），并在恢复业务前完成单调 NV 计数器与 attestation 读回核验（跟踪于未决 Issue `#3582`）。
   - **硬件能力分级离线 Lease 限制**：离线 Lease 资格与允许时长必须（MUST）严格受经验证的硬件能力分级约束，与 Owner I 在未决 Issue `#3582` 中的四级分类对齐：
     - `TIER_1_HW_MONOTONIC_NV`（TPM 2.0 NV / 专用硬件单调计数器）：唯一允许在 Owner I 策略上限内签发完整本地防回滚离线 Lease 的能力等级（具体数值上限标为 `[TO_VALIDATE]`，待 Owner I 在未决 Issue `#3582` 中完成校准）。
     - `TIER_2_HW_KEY_ATTESTED_NO_NV`（具备硬件证明密钥但无应用级 NV 计数器，如 Secure Enclave / StrongBox）：必须（MUST）受限于严格短于 Tier 1 的 Owner I 治理在线对账租约上限（标为 `[TO_VALIDATE]`，待 Owner I 在未决 Issue `#3582` 中完成校准），严格绑定至单个 `(boot_id, clock_epoch)` 单调时钟域（见 `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2；跨重启或掉电冷启动时，`(boot_id, clock_epoch)` 变更或单调时钟连续性不可验证将使离线租约立即失效并 fail-closed 进入 `DEGRADED_FENCED`——严禁恢复激活、全局 Forget 完成证明及冷启动进入 `LOCAL_OFFLINE_WORKING_DEGRADED`——直至在线 `CloudExternalWitness` 对账成功；另行区分：在同一存活 `(boot_id, clock_epoch)` 内、无待决恢复候选的已挂载活库上，Phase 1 桌面端仅可在 Tier 2 校准仍为 `[TO_VALIDATE]` 期间进入有界 `LOCAL_OFFLINE_WORKING_DEGRADED`，绝不得在已校准租约过期或重启/掉电后进入），且在未完成在线 `CloudExternalWitness` 对账前严禁（MUST NOT）声称具备独立本地快照防回滚保护。
     - `TIER_3_OS_KEYCHAIN_ONLY`（仅 OS Keychain / DPAPI，缺失可硬件验证的非回滚单调时钟）：离线 Lease 上限必须（MUST）为 `0` ms（缺乏可硬件验证的非回滚单调时钟时禁止离线 Lease；需通过在线 `CloudExternalWitness` 校验，断连时显式 fail-closed 进入 `DEGRADED_FENCED`；严禁声称具备独立本地快照防回滚保护）。
     - `TIER_4_UNTRUSTED_SOFTWARE`（无硬件信任根的纯软件存储）：离线 Lease 上限必须（MUST）为 `0` ms（禁止离线模式；严禁承载高敏 Forget 证明）。
2. **`CloudExternalWitness` 与协调器租约权威高可用契约**：外部 KMS/HSM 签名权威 + 独立于 D1–D5 及其备份的 CFT 共识仲裁账本（单一最终一致对象存储无效），并配套统辖 `CoordinatorEpoch` / `fencing_epoch` 的多副本 CFT 共识租约权威组：
   - 投票成员 `N = 2f + 1`（`N >= 3`，容错预算 `f = floor((N - 1) / 2)`）；超过 `f` 节点不可用即 fail-closed。
   - Leader 绑定严格单调 `fencing_epoch` 并与 `CoordinatorEpoch` 共享单一权威源；成员与参与者拒绝过期 Leader/过期纪元的提案与提交（`STALE_COORDINATOR`）。
   - 显式单调 `membership_epoch` 与成员集绑定每次 seal/读/lease/成员变更；过期 epoch 响应无效。
   - 严格读写仲裁交集 `Q_r + Q_w > N` 且 `Q_w > N/2`；seal 与租约分配仅在 `Q_w` 持久化提交后确认。
   - 成员变更通过联合共识或单节点渐进变更保留完整单调历史，禁止截断或分叉。
   - 仲裁丢失、成员不明、term 过期或历史未验证一律维持 `DEGRADED_FENCED`（零单节点或本地缓存回退）。
3. **统一规范时序与离线 Lease 边界**：
   - Witness 与租约权威 RPC 超时上限 `rpc <= 5s`；超时返回 `WITNESS_UNAVAILABLE`（非成功亦非否决证明）。
   - 在线 Lease `lease_ttl <= 30s`，在剩余有效期降至 `2 * clock_skew + 1 * rpc_deadline` 前续租；协调器与 Witness/租约权威最大允许时钟偏差 `clock_skew <= 2s`（超限即 Lease 失效）。Lease 过期以 Witness/租约权威单调/共识时间为准（协调器挂钟仅参考）；Lease 绝不授权较低 epoch。
   - 离线同步 Lease（与 `CloudExternalWitness` 断连期间）：受显式配置的有限整数 `max_offline_witness_sync_lease_ms`（`[TO_VALIDATE]`）约束，并按未决 Issue `#3582`（`I-22`）跟踪的 Owner I 批准分级硬上限 `policy_upper_bound_ms(capability_tier)` 校验：`TIER_1_HW_MONOTONIC_NV = [TO_VALIDATE]`、`TIER_2_HW_KEY_ATTESTED_NO_NV = [TO_VALIDATE]`（经 Owner I 校准批准后严格短于 Tier 1）、`TIER_3_OS_KEYCHAIN_ONLY = 0` ms（缺乏可硬件验证的非回滚单调时钟时禁止离线 Lease）、`TIER_4_UNTRUSTED_SOFTWARE = 0` ms（禁止离线模式；严禁承载高敏 Forget 证明）。在未决 Issue `#3582` 完成 Owner I 版本化校准与批准前，任何未校准数值上限均不具规范性效力。完成校准后，Tier 1–2 必须（MUST）满足严格双边校验 `0 < max_offline_witness_sync_lease_ms <= policy_upper_bound_ms(capability_tier)`，Tier 3–4 必须（MUST）强制 `max_offline_witness_sync_lease_ms == 0`。任何 `policy_upper_bound_ms(capability_tier)` 不可用、未校准（`[TO_VALIDATE]`）、非有限或非法，或 `max_offline_witness_sync_lease_ms` 缺失、格式非法、非有限、越界（Tier 1–2 中 `<= 0` 或 `> policy_upper_bound_ms`；Tier 3–4 中 `!= 0`）的配置，均必须（MUST）fail-closed 拒绝（禁用离线模式，断连时进入 `DEGRADED_FENCED`）。实现一致性测试套件必须（MUST）覆盖边界用例：`0`、`policy_upper_bound_ms(tier)`、`policy_upper_bound_ms(tier) + 1`（针对已校准的 Tier 1–2）、Tier 3–4 非零值拒绝，以及策略上限缺失/未校准（`[TO_VALIDATE]`）/非法时的拒绝。该 Lease 必须（MUST）密码学绑定证明 tuple、设备 attestation、能力分级与最后已确认 Witness 水位，并由与能力分级匹配的可硬件验证非回滚单调时钟计量：对 `TIER_1_HW_MONOTONIC_NV`，采用跨休眠/重启连续的硬件单调 NV 计数器/时钟；对 `TIER_2_HW_KEY_ATTESTED_NO_NV`，采用严格绑定至单个 `(boot_id, clock_epoch)` 时钟域的单调时钟（见 `sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2，仅在同一次启动内跨休眠/唤醒连续，任何重启或掉电均使该时钟域失效并立即终止租约）。Lease 过期、绑定缺失/越界/未校准、跨重启/掉电 `(boot_id, clock_epoch)` 变更或重启后时钟连续性不可证一律 fail-closed 进入 `DEGRADED_FENCED`，直至在线 Witness 对账成功（零挂钟回退或 Lease 重置）。
   - **Phase 1 Local-First 桌面端离线降级边界（`LOCAL_OFFLINE_WORKING_DEGRADED` —— SSOT-6 / Issue `#4247` 与 `ADR-TEC-010` 冲突仲裁）**：为消解 `ADR-TEC-010` / `ADR-NEG-03`（明文禁止假设 Windows/Apple 通用应用级 TPM NV Counter API）与 `TIER_3_OS_KEYCHAIN_ONLY` `0` ms 离线防回滚租约上限（及 `#3582` 下未校准的 Tier 1–2 `[TO_VALIDATE]` 上限）叠加导致的桌面端离线不可用死结，Phase 1 Local-First 桌面端在断连 `CloudExternalWitness` 时严格分离两个运行平面：
     - **全局防回滚恢复与高敏遗忘证明平面（维持严格 Fail-Closed）**：`TIER_3_OS_KEYCHAIN_ONLY` 与 `TIER_4_UNTRUSTED_SOFTWARE` 严格维持 `max_offline_witness_sync_lease_ms == 0` ms；任何备份/快照恢复激活（`PHASE_1..5`）或高敏 `GLOBAL_FORGET_COMPLETE` / `PhysicalErasureComplete` 签发 MUST 保持 Fail-Closed（`DEGRADED_FENCED`），直至在线 `CloudExternalWitness` 对账成功（或经校准的 `TIER_1_HW_MONOTONIC_NV` 租约核验通过）。
     - **有界本地工作平面（`LOCAL_OFFLINE_WORKING_DEGRADED`，仅限同一存活会话已挂载活库的 Phase 1 Tier 2/3 桌面端）**：严格限定于同一 `(boot_id, clock_epoch)` 下无待决恢复候选、无重启/掉电冷启动、无 TPM NV 清除/attestation 丢失、且无已校准离线租约过期的已挂载活库会话中，在未校准（`#3582` 下 `[TO_VALIDATE]`）`TIER_2_HW_KEY_ATTESTED_NO_NV` 上限（如 Secure Enclave / 不可导出 TPM 签名密钥）或 `0` ms `TIER_3_OS_KEYCHAIN_ONLY` 防回滚上限（OS Keychain / DPAPI）下与 `CloudExternalWitness` 断连的 Phase 1 桌面端，MAY 继续执行常规本地读写并强制执行全部已提交本地 `ForgetFence` 抑制；新提交的本地遗忘请求 MUST 立即安装本地只拒绝围栏并记入仅追加签名哈希链日志（`GLOBAL_FORGET_PENDING_WITNESS_SYNC`）。该降级工作平面严格不得宽于有效已校准 Tier 1–2 离线租约的权限边界；严禁（MUST NOT）在重启/掉电冷启动后、已校准租约过期后或 `TIER_4_UNTRUSTED_SOFTWARE` 上进入，严禁挂载/激活任何恢复、严禁降低任何 `ForgetFence` 或 `PermissionEpoch`、严禁离线签发 `GLOBAL_FORGET_COMPLETE`、且严禁宣称具备独立本地快照防回滚能力。恢复 `CloudExternalWitness` 连通后，MUST 先完成在线 Witness 对账（`read_high_water` + 哈希链锚点提交 + 待决遗忘排空），方可推进待决遗忘完成态或允许恢复激活。
4. **Witness 分区与离线租约 Fail-Closed 真值矩阵**：

   | Witness / 网络状态 | 租约与时钟状态 | 封印 / Epoch 条件 | 必选处置结果 |
   | --- | --- | --- | --- |
   | 在线仲裁健康（`reachable >= Q_w`） | `lease_ttl <= 30s`、`remaining > 2*clock_skew + rpc`、`clock_skew <= 2s` | `semantic_seal_digest` 与单调 `CoordinatorEpoch` 有效 | 允许 `seal`、`verify`、`resolve_seal`、`read_high_water` |
   | 在线仲裁健康 | 租约与时钟有效 | 相同 `semantic_seal_digest` 且 `issuer_tenure_meta.coordinator_epoch` 严格更新 | 幂等命中；返回持久化封印（零误报回滚） |
   | 在线仲裁健康 | 租约与时钟有效 | 过期 `issuer_tenure_meta.coordinator_epoch` | 拒绝并返回 `STALE_COORDINATOR`；零写入 |
   | 分区 / `< Q_w`（`> f` 不可用）或 `rpc > 5s` | 任意 | 任意 | 返回 `WITNESS_UNAVAILABLE` -> `DEGRADED_FENCED`；维持 `barrier_state = DENY` |
   | 在线或分区 | 租约过期、`clock_skew > 2s` 或 `membership_epoch` 过期 | 任意 | 租约失效 -> `DEGRADED_FENCED`；维持 `barrier_state = DENY` |
   | 断连（`CloudExternalWitness` 离线） | 有效 `0 < max_offline_witness_sync_lease_ms <= policy_upper_bound_ms(capability_tier)`（仅限已校准的 Tier 1–2；Tier 3–4 禁止）、与能力分级匹配的硬件单调时钟（Tier 1 跨重启连续；Tier 2 仅限单个 `(boot_id, clock_epoch)`）、能力分级与 attestation 已验证 | 处于离线租约窗口内 | 允许本地围栏执行，且（在无待决恢复候选的已挂载活库上）允许有界本地读写与本地只拒绝遗忘排队（`GLOBAL_FORGET_PENDING_WITNESS_SYNC`）；**严禁**签发新全局恢复 `seal`、恢复激活、解除屏障或离线签发 `GLOBAL_FORGET_COMPLETE` |
   | 断连（离线——仅限已挂载活库的 Phase 1 桌面端） | Tier 1–2 策略上限未校准（`#3582` 下 `[TO_VALIDATE]`）或 `TIER_3_OS_KEYCHAIN_ONLY`（`0` ms 防回滚租约），且严格处于同一 `(boot_id, clock_epoch)` 内、无重启/掉电、无待决恢复候选、无 TPM 清除/attestation 丢失 | 无已校准租约过期 | 所有恢复激活与全局遗忘完成证明均 Fail-Closed 进入 `DEGRADED_FENCED`；Phase 1 桌面端 MAY 进入严格有界的 `LOCAL_OFFLINE_WORKING_DEGRADED`（仅限本地读写 + 已提交 `ForgetFence` 执行 + 本地只拒绝遗忘排队；严禁恢复挂载、严禁宣称独立防回滚、重连后强制在线 Witness 对账） |
   | 断连（离线） | 已校准离线租约过期、策略上限不可用/畸形、配置缺失/`<=0`/`>policy_upper_bound_ms`/畸形（或 Tier 3–4 `!= 0`）、重启/掉电冷启动（`(boot_id, clock_epoch)` 变更或重启后时钟连续性不可证）、TPM NV 被清除 / attestation 丢失、`TIER_4_UNTRUSTED_SOFTWARE` 或存在待决恢复候选 | 任意 | 双平面一律 Fail-Closed 进入 `DEGRADED_FENCED`（严禁进入 `LOCAL_OFFLINE_WORKING_DEGRADED`、零本地写入、零恢复激活、零全局遗忘完成证明），直至在线 `CloudExternalWitness` 对账成功 |
   | 任意 | 任意 | `semantic_seal_digest` 失配、回滚、分叉或签名/MAC 无效 | 终态 `ABORTED_ROLLBACK_DETECTED`；保持全门关闭 |

## 8. 跨域并发与可观测性不变量

1. 围栏安装与生产者准入及最终发布串行化；所有重试、DLQ 重放与重建必须保留原始谱系身份并重新核验当前围栏与 `PermissionEpoch`。
2. 结构化、租户脱敏的仅追加证据记录操作/恢复 ID、`DomainId`、阶段、`CoordinatorEpoch`（`committed_epoch`/`rebound_epoch`、`decision_epoch`/`takeover_epoch`）、`fence_scope_key`、`fence_generation`、处置结果、回执摘要、`witness_epoch`、`semantic_seal_digest`、转换结果与有界错误码（严禁记录原始载荷、密钥、凭据或敏感目标内容）。
3. 指标明确区分参与者不可用、Witness 不可用、完整性失败、权威过期、未知结果、degraded-fenced 时长与回滚检测。监控看板严禁（MUST NOT）将低错误率或超时流逝解释为开门许可。

## 9. 一致性与崩溃注入验收矩阵（未来实现门禁）

以下向量为必需的未来一致性测试（不声称已执行）。通过须为每个域/阶段提供持久化证据，且每个负向向量均在受保护可见性之前拒绝（内存 mock 无效）。

### 9.1 Forget 端到端（`F-01`–`F-09`）与五阶段崩溃注入（`R-01`–`R-14`）

| ID | 故障 / 场景 | 必需结果 |
|---|---|---|
| `F-01` | Forget 目标横跨 D1（含 D1.b）、D2、D3、D4、D5 | 五域共同 prepare 并 commit 同一 D 围栏；D1.b 由 D1 覆盖（`D1.a -> D1.b`）；零遗漏 |
| `F-02` | 参与者 prepare 后、协调器 commit 前崩溃 | 五域保持 fenced 或解析为已证中止；同令牌恢复 |
| `F-03` | 参与者持久化 commit 后丢失 ACK | `resolve_forget` 返回原始回执；零重复逻辑副作用 |
| `F-04` / `F-05` | 同令牌同摘要重放（`F-04`）vs 相同 `ForgetOperationId`/`RestoreId` 携带不同语义 `request_digest` 的冲突重复请求（`F-05`） | 返回相同回执（`F-04`）；以 `IDEMPOTENCY_CONFLICT` 拒绝冲突重复请求且不触发 `ABORTED_ROLLBACK_DETECTED`，证明原 `ForgetOperationId`/`RestoreId` 持久化记录与回执零污染、非终态原操作仍可凭原始 `request_digest` 持续恢复/完成（已终态操作保持永久终态），且零可见性变更或全局 `DENY` 绕过（`F-05`） |
| `F-06` | 生产者准入/最终发布与围栏安装并发竞争 | 唯一串行序；零围栏后可见派生 |
| `F-07` / `F-08` | 参与者缺失/重复/代次过期（`F-07`）；重试/DLQ/延迟结果引用已遗忘谱系（`F-08`） | 拒绝接纳或保持 fenced，绝不部分成功（`F-07`）；拒绝/隔离，零发布（`F-08`） |
| `F-09` | Forget `barrier_state: DENY -> OPEN` 屏障 CAS 前后崩溃、并发 Forget/Restore 操作或过期 Forget CAS | 五份 `commit_forget` 持久化读回与匹配 `(ForgetOperationId, barrier_epoch, CoordinatorEpoch)` 的 CAS 成功前维持 `DENY`；过期/并发 CAS 返回 `SERIALIZATION_CONFLICT`；屏障解除后被遗忘目标仍受 D 围栏永久抑制 |
| `R-01` / `R-02` / `R-03` | 阶段 1 写意图前（`R-01`）、五门全闭前（`R-02`）或阶段 1 Witness ACK 前（`R-03`）崩溃 | 同 `RestoreId` 重复阶段 1（`R-01`）；关闭余门（`R-02`）；通过 `resolve_seal`/`read_high_water` 核验并重试精确 `semantic_seal_digest`，五门保持关闭（`R-03`） |
| `R-04` / `R-05` | 阶段 2 暂存期间（`R-04`）或协调器落盘 stage 回执前（`R-05`）崩溃 | 幂等清理/复用私有暂存且零可见性（`R-04`）；`resolve_restore` 恢复精确回执（`R-05`） |
| `R-06` / `R-07` | 阶段 3 重放期间（`R-06`）或对账回执后进入阶段 4 前（`R-07`）崩溃 | 幂等重放权威投影并拒绝回退（`R-06`）；核验水位并仅从阶段 4 继续（`R-07`） |
| `R-08` / `R-09` | **B-01 反例向量**：阶段 4 Witness `seal` 持久化后 ACK 丢失且协调器故障切换至 `CoordinatorEpoch = E+1`（写 commit-prepared 前，`R-08`），或持久化 `COMMIT` 后激活前崩溃（`R-09`） | 新协调器调用只读 `resolve_seal`/`read_high_water`，校验与 `CoordinatorEpoch` 解耦的相同 `semantic_seal_digest` 并携带 `issuer_tenure_meta(E+1)`，沿 `S01..S19` 确定性收敛且**绝不误报 `ABORTED_ROLLBACK_DETECTED`**（`R-08`）；仅前滚，禁止中止（`R-09`） |
| `R-10` / `R-11` / `R-12` | 激活 1–4 域后（`R-10`）、5 域激活后写 `READY` 前（`R-11`）或写 `READY` 后部分门释放/原子 `barrier_state: DENY -> OPEN` 屏障 CAS 前（`R-12`）崩溃 | 第 5 域激活与 `READY` 前保持全门关闭（`R-10`）；读回并幂等发布 `READY`（`R-11`）；屏障维持 `DENY`，拒绝过期释放/CAS，重放余门释放后执行原子 CAS（`R-12`） |
| `R-13` | 阶段 1–3 通过 `abort_restore` + `release_restore_abort_gate` 提交前安全中止期间出现部分完成、ACK 丢失与幂等重试、中止决策/中止门释放与 Restore 提交前中止 CAS 之间崩溃或过期/并发中止 CAS | 未知 `abort_restore`/`release_restore_abort_gate` ACK 通过只读 `resolve_restore` 解析并幂等重试；在全部五份持久化 `RestoreSafeAbortReceipt`、Witness 一致性核验、持久化提交前中止决策、全部五份持久化 `release_restore_abort_gate` 回执与匹配 `(RestoreId, barrier_epoch, CoordinatorEpoch)` 的中止 CAS 成功前维持 `DENY`；过期/并发 CAS 返回 `SERIALIZATION_CONFLICT`；阶段 4 `COMMIT` 后严禁使用 |
| `R-14` | 恢复或中止途中发生协调器故障切换（严格更新 `CoordinatorEpoch`），伴随部分 `abort_restore`/`release_restore_abort_gate` 完成、旧纪元 ACK 丢失及旧协调器并发重试 | 新协调器经只读 `resolve_restore`/`resolve_seal` 核实后，以不变语义 `request_digest` 与 `semantic_seal_digest` 幂等重放（零 `IDEMPOTENCY_CONFLICT`、零重复变更、零误报回滚）获取纪元重绑定 `ParticipantReceipt`（`committed_epoch <= rebound_epoch`），补齐剩余域并完成原子 CAS；旧协调器被 `STALE_COORDINATOR` 拒绝且零变更 |

### 9.2 域级负向（`D-01`–`D-11`）与 Witness 攻击（`W-01`–`W-12`）向量

| ID | 攻击 / 故障 | 必需 Fail-Closed 拒绝 |
|---|---|---|
| `D-01` / `D-02` / `D-03` | 围栏期间 D3 `begin_write`（`D-01`）、`search`（`D-02`）或重建/导入/压缩（`D-03`） | 开启事务/读向量/返回命中前拒绝；零水位推进 |
| `D-04` / `D-05` / `D-06` | 恢复期间 D1.b `commit_version`（`D-04`）或 `load_version`/`load_latest_head`（`D-05`）；历史 `context_forget_fences` 冲突（`D-06`） | 提交/读取前拒绝（`D-04`/`D-05`）；统一 D 投影胜出，历史状态不得降围栏（`D-06`） |
| `D-07` / `D-08` / `D-09` | D4 空/未绑定投影（`D-07`）；D2 含已遗忘行重建（`D-08`）；D1 候选低于 Witness/权威水位（`D-09`） | 校验失败（`D-07`）；排除遗忘行并保持 fenced（`D-08`）；拒绝候选并记录回滚（`D-09`） |
| `D-10` | 门关闭/过期/低于水位时 D5 读取、导出、投递或激活 | 访问载体前拒绝；绝不暴露旧或已遗忘外部制品 |
| `D-11` | Phase 2+ 分库部署下，某域读取陈旧缓存/异步副本 `barrier_state = OPEN`、失配 `barrier_epoch`，或网络分区致屏障权威不可达 | 在最终可见性边界 Fail-Closed 维持 `DENY`（`DEGRADED_FENCED`）；零部分跨域可见 |
| `W-01` / `W-02` / `W-03` | 有效认证的旧库+旧本地 anchor（`W-01`）；重放旧签名证明（`W-02`）；同 tuple 异 `semantic_seal_digest`（`W-03`） | `ABORTED_ROLLBACK_DETECTED`；保持全门关闭 |
| `W-04` / `W-05` / `W-06` | 云 Witness 断网（`W-04`）；时钟偏差 `> 2s` 或 Lease 过期（`W-05`）；TPM NV 清除/失去 attestation（`W-06`） | `DEGRADED_FENCED` + 同身份重试（`W-04`）；拒绝 Lease/激活（`W-05`）；配置不可用且禁从备份冷启（`W-06`） |
| `W-07` / `W-08` | Witness 密钥轮换（`W-07`）；Forget 或任一恢复阶段在 `issuer_tenure_meta` 中提交过期 `CoordinatorEpoch`（`W-08`） | 保留旧版本校验并拒绝已撤销根（`W-07`）；`STALE_COORDINATOR` 且零修改/释放（`W-08`） |
| `W-09` | 跨 `d_authority_ledger_id`、`namespace_or_partition_id`、`forget_target_scope_digest`、`d_checkpoint_id`/摘要或 `witness_profile_id` 替换有效签名证明 | 作为 `semantic_seal_digest` tuple 绑定失配拒绝 |
| `W-10` / `W-11` | `LocalHardwareWitness` NV 递增后 ACK 前崩溃（`W-10`）；离线 Lease 达 `max_offline_witness_sync_lease_ms` 或重启后时钟连续性不可证（`W-11`） | 视为 unknown；通过 `resolve_seal`/`read_high_water` 读回硬件计数器/tuple 并同身份解析且不递减（`W-10`）；`DEGRADED_FENCED` 直至在线对账成功（`W-11`） |
| `W-12` | 同租户跨分区/跨目标 Scope 乱序 `fence_generation`：Partition A / Scope X 密封 `20`，Partition B / Scope Y 携严格更大 `witness_epoch` 合法密封 `4`，随后 A/X 企图密封 `19` 或 B/Y 企图密封 `3` | B/Y（`4`）接受且零误报回滚，因 `fence_generation` 严格按 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 键控；后续回退（A/X `19`、B/Y `3`）作为回滚 fail-closed 拒绝 |

## 10. 解冻后 Rust 实施债务登记表与证据边界

以下条目均延后至仓库正式解冻后实施（crate 分层规则持续生效：`memory-storage` 定义 Port，适配器实现，严禁向下导入适配器）：

| 债务 ID | 目标路径 | 延后实施工作 |
|---|---|---|
| `UFD-01` | `crates/memory-storage/` | 定义 `DomainId`、Forget/Restore 请求/回执/错误类型（`committed_epoch <= rebound_epoch`）、`CoordinatorDecisionRecord`、`semantic_seal_digest`/`issuer_tenure_meta` 与 `ForgetParticipant` / `RestoreParticipant` / `AntiRollbackWitness`（`resolve_seal`、`read_high_water`）Port |
| `UFD-02` | 主存储适配器恢复门模块 | 将恢复校验、认证 anchor 与暂存激活适配到五阶段 `RestoreParticipant` |
| `UFD-03` | 事件存储适配器权威围栏模块 | 将 `AuthoritativeForgetFence`、`AuthorityRestoreGate`、`authoritative_forget_projections` 与 `authoritative_target_fences` 适配至协调器回执 |
| `UFD-04` | 主存储适配器上下文版本模块 | 以统一 D1 围栏投影替代独立 `context_forget_fences`；强制 `D1.a -> D1.b` 锁序并门控 commit/load/head |
| `UFD-05` | 向量索引适配器模块 | 持久化并在 `begin_write`、`search`、重建、导入与水位变更前强制校验 `restore_gate_state` |
| `UFD-06` | 主库与词法索引适配器模块（D1 与 D2） | 实现 D1/D2 参与者注册、prepare/commit 回执、可见性抑制与恢复门 |
| `UFD-07` | 适配器装配（D1–D5） | 为每个 `DomainId` 装配唯一权威参与者至协调器且无向上依赖 |
| `UFD-08` | Witness 适配器模块 | 实现 `LocalHardwareWitness` 与 `CloudExternalWitness`，支持分离 `(tenant_scope, fence_scope_key)` 单调性、解耦 `semantic_seal_digest`/`issuer_tenure_meta`、`resolve_seal`/`read_high_water`、Lease 与密钥轮换 |
| `UFD-09` | 协调器模块 | 实现持久化日志（`CoordinatorDecisionRecord`）、阶段 4/5 19 步有限格转换、`CoordinatorEpoch` 高可用租约、崩溃恢复与 fail-closed 状态 |
| `UFD-10` | 集成与故障注入测试 | 实现全部 §9 向量（`F-01`–`F-09`、`R-01`–`R-14`、`D-01`–`D-11`、`W-01`–`W-12`）与确定性崩溃钩子 |

**证据边界**：通过文档/双语门禁仅证明文档结构、源 blob 指针完整性与链接完整性，不证明 Rust 实现、物理删除、硬件 attestation、仲裁行为或运行时一致性。
