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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "候选 D/I 联合架构契约，待 Owner D 与 Owner I 双方正式批复（approver: null）；尚未证明实现、崩溃注入或生产环境一致性。"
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
    canonical_status: Candidate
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

- 版本：1.0.0-draft
- 状态：**Under-Review（候选 D/I 联合契约；依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4，在 Owner D 与 Owner I 双方明确批复前不具规范性效力）**
- 源规范：[候选源规范](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md)
- 源版本：4133567170aa9a651e163b7429f1cbabb5177013
- 范围：纯架构收敛；不声称已存在 Rust 实现或运行时一致性（§10 登记全部解冻后实施债务）。

## 1. 权威边界与端到端主链路

本文档是后端无关五域 Forget、五阶段 `RESTORE_FENCED` 恢复与独立防回滚 Witness 验证的候选 D/I 联合架构契约（当前处于 `Under-Review` 且非规范性状态，依据 `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4 待 Owner D 与 Owner I 双方明确批复；`approver: null`，`evidence_reference: []`），与 #3178（`five-domain-physical-consistency-and-lock-order.md`）、#3064、#3094、#3096、#3114、#3118、#3132 互补且绝不削弱既有约束。

1. **权威划分**：Owner D 是 `ForgetOperationId`、`ForgetFenceCursor`、目标集摘要与单调 `FenceEpoch` 的唯一发行方；权限权威（I）拥有 `PermissionEpoch`。存储层仅持久化并强制执行上述值，严禁（MUST NOT）自行铸造、降低、重解释或独立推进。参与者回执仅证明物理持久化，不代表逻辑 Forget 或全局策略完成。
2. **封闭五域集合与锁顺序**：`DomainId` 恰好包含五个必需参与者（每项 `required = 1`）：`primary_canonical`（**D1**，后端无关逻辑主存储，包含逻辑子表面 **D1.b** `context_version_store`；Phase 1 映射至 `brain.sqlite` / `SqliteUnitOfWork`，Phase 2+ 映射至 PostgreSQL 或等价主库）、`fts5`（**D2**）、`vector_index`（**D3**）、`event_store`（**D4**）与 `external_carrier`（**D5**）。D1.b 不是第六个 DomainId、独立回执或独立锁序。缺少、重复或未知注册一律拒绝接纳。所有跨域加锁必须（MUST）严格遵守 `D4 -> D1 -> D2 -> D3 -> D5`，禁止逆序加锁。
3. **端到端主链路（`Canonical Write → Context Build → Forget → Old-Backup Restore`）**：
   - *Canonical Write*：D4 接纳源事件，D1 以 D 发行之 `object_generation` 提交规范真相；D2/D3/D5 为派生投影或内容寻址载体，绝不覆盖 D1/D4。
   - *Context Build*：D1.b（`context_version_store`）将上下文头绑定到 D1 真相，并在最终提交/读取边界核验全局屏障与适用 D 围栏。
   - *Forget*：D 将围栏安装与生产者准入/发布串行化；协调器在逻辑线性化前持久化全局拒绝准入屏障，对 D1–D5 执行 prepare/commit，并在异步物理清理完成前持续隐藏受影响内容。
   - *Old-Backup Restore*：旧快照仅是数据而非权威。恢复在 `RESTORE_FENCED`（五门全闭）下执行，对账最新 D/I high-water，通过独立 `AntiRollbackWitness` 密封校验，遇任何 Witness 或权威回退即 fail-closed（`ABORTED_ROLLBACK_DETECTED`）。

## 2. 术语与身份标识

- **IdempotencyToken**：限定于 `(tenant_scope, operation_kind, DomainId)` 的不透明令牌，绑定不可变规范请求摘要，严禁跨租户或跨操作复用。
- **FenceScopeKey 与 FenceEpoch**：`fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`（遵循 #3178）。`FenceEpoch`（`fence_generation`）由 D 发行并**严格在精确 `fence_scope_key` 内**单调；不同分区或不同目标 Scope 的代次相互独立，严禁（MUST NOT）互相比较，也不得以提交游标、时间戳或权限 epoch 替代。
- **RestoreId 与 CoordinatorEpoch**：`RestoreId` 标识一次恢复谱系（重试复用）；`CoordinatorEpoch` 为严格单调的协调器 fencing 令牌，故障切换时必须严格递增。
- **ParticipantReceipt**：经持久化读回确认的回执，绑定 `DomainId`、操作/恢复 ID、请求摘要、`fence_generation`、`CoordinatorEpoch`、参与者本地持久化位置、处置结果与完整性摘要。
- **Witness tuple**：`(tenant_scope, witness_epoch, fence_scope_key, fence_generation, state_digest)`。`witness_epoch` 在 Witness 自身的 `tenant_scope` 账本域内严格单调；`fence_generation` 严格按精确 `fence_scope_key` 单调；`state_digest` 承诺规范状态。
- **隐藏（Hidden）**：对所有普通读取、搜索、导出、缓存、快照、投递与派生发布路径不可访问。

## 3. 后端无关参与者 Port（`memory-storage`）

`ForgetParticipant` 与 `RestoreParticipant` 是位于后端无关 `memory-storage` 边界的规范性抽象（具体适配器实现它们；`memory-storage` 严禁（MUST NOT）依赖 `memory-storage-sqlite`、`memory-event-store-sqlite`、`rusqlite` 或适配器错误类型）。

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
2. 规范语义 `request_digest` 仅覆盖不可变操作语义（`tenant_scope`、`DomainId`、`ForgetOperationId`/`RestoreId`、`IdempotencyToken` 及目标/清单/状态摘要），**不包含**单次任期 `CoordinatorEpoch`。相同身份 + 相同语义摘要绝不重复执行状态副作用：同 `CoordinatorEpoch` 返回原始持久化回执；发生协调器故障切换并携带严格更新的 `CoordinatorEpoch` 重放时（含 `abort_restore` 与 `release_restore_abort_gate`），参与者须校验单调 `CoordinatorEpoch` 围栏（对过期协调器返回 `STALE_COORDINATOR`），不得返回 `IDEMPOTENCY_CONFLICT`，而应保留原始执行摘要与结果并重新签发/重绑定携带当前 `CoordinatorEpoch` 的持久化 `ParticipantReceipt`。相同身份 + 变更语义摘要返回 `IDEMPOTENCY_CONFLICT`。`resolve_forget` / `resolve_restore` 严格只读，绝不新建操作或推进围栏。
3. 参与者**仅在**持久化读回 intent/projection/receipt 后方可回报成功。超时、断连或丢失 ACK 均为 `PARTICIPANT_STATE_UNKNOWN`——**严禁**静默吞错、视为成功或视为中止。
4. `activate_restore` 仅记录就绪，严禁（MUST NOT）打开可见性。可见性**仅能**在持久化 `COMMIT`、五个激活回执、最终 Witness 验证以及持久化 `READY` + Witness seal 读回全部完成后，通过幂等 `release_restore_gate`（或等价持久化 `READY` 观测边界校验）释放。
5. 幂等 `abort_restore` 与 `release_restore_abort_gate` **仅允许**在阶段 1–3 执行（阶段 4 持久化 `COMMIT` 后严禁/MUST NOT 调用）；每次调用必须（MUST）绑定 `RestoreId`、`CoordinatorEpoch` 与 `state_digest`。`abort_restore` 仅丢弃私有暂存、证明原线上映像完好并持久化读回 `RestoreSafeAbortReceipt`，同时保持参与者本地门关闭；仅当五份持久化 `RestoreSafeAbortReceipt`、Witness 一致性核验与持久化提交前中止决策全部读回后，协调器方可在全局准入屏障维持 `DENY` 的前提下向 D1–D5 派发幂等 `release_restore_abort_gate`（未知 ACK 必须通过同一身份的只读 `resolve_restore` 解析）。

### 3.1 确定性错误分类与闭合失败转换

后端错误字符串仅用于诊断，严禁（MUST NOT）改变协调器状态机决策；所有失败必须确定性映射到闭合的 fail-closed 结果：

| 错误码 | 触发条件 | 强制协调器转换（零静默吞错） |
|---|---|---|
| `INVALID_REQUEST`、`UNKNOWN_DOMAIN`、`MISSING_REQUIRED_PARTICIPANT`、`DUPLICATE_REQUIRED_PARTICIPANT`、`UNAUTHENTICATED_ISSUER` | 请求格式非法、D1–D5 注册非法或发行方证明无效 | 产生副作用前拒绝；保持任何既有门关闭 |
| `STALE_COORDINATOR` | `CoordinatorEpoch` 低于已持久化代次 | 拒绝过期协调器；保持全门关闭；零修改 |
| `IDEMPOTENCY_CONFLICT` | 相同 `ForgetOperationId`/`RestoreId` 或 `IdempotencyToken` 携带不同规范语义 `request_digest` | 产生副作用前拒绝冲突请求；严禁（MUST NOT）转换或终止原操作（保持原持久化记录、回执、阶段/终态、围栏及所有活动门/全局 `DENY` 完好无损，确保未终结的原操作仍可凭原始 `request_digest` 恢复，已终结的操作保持永久终态） |
| `FENCE_REGRESSION`、`FENCE_CONFLICT`、`INTEGRITY_FAILURE` | 同一 `fence_scope_key` 内 `fence_generation` 回退、同对但摘要/目标冲突，或摘要/MAC/Schema 完整性校验失败 | 进入终态 `ABORTED_ROLLBACK_DETECTED`；保留取证证据；拒绝所有受保护访问 |
| `PARTICIPANT_UNAVAILABLE`、`WITNESS_UNAVAILABLE`、`PARTICIPANT_STATE_UNKNOWN`、`DURABILITY_FAILURE` | 参与者/Witness 不可达、超时、未知 ACK 或读回失败 | 进入 `DEGRADED_FENCED`；保持全局屏障与全门关闭；使用同身份有界重试（`resolve_*`）后升级人工介入 |
| `RESTORE_VALIDATION_FAILED` | 暂存映像或权威投影未通过阶段 2/3 校验 | 仅在证明安全后清理私有暂存；保持线上门关闭直至安全中止或新谱系 |
| `SERIALIZATION_CONFLICT` | 与并发屏障/围栏 CAS 竞争失败 | 解析原身份结果；绝不铸造替代令牌 |

## 4. 五域统一 Forget 与全局准入屏障

单一持久化、线性一致的**全局准入屏障**同时统辖 D1–D5 的 Forget 与 Restore：
- **唯一线性化权威与严格单调 `barrier_epoch`**：单一持久化、线性一致的屏障权威（Phase 1 Local-First 下与 D1 `primary_canonical` 共置于统一 `SqliteUnitOfWork`；Phase 2+ 分库部署下为 D1–D5 共同可达的单一协调器/D1 线性化控制面权威）持有唯一权威记录 `(barrier_state ∈ {DENY, OPEN}, barrier_epoch, operation_id, coordinator_epoch, state_digest)`，其中 `barrier_epoch` 严格单调递增。
- **先于线性化建立与按操作专用的原子 CAS 释放**：`DENY` 必须（MUST）在逻辑 Forget 或 Restore 线性化前持久化提交（推进 `barrier_epoch`），并持续生效直至全部五个参与者本地门均已持久化关闭并读回。全局 `DENY -> OPEN` 必须（MUST）通过单次原子比较并交换（CAS）完成，严格将 `barrier_epoch` 递增 `+1`，并校验当前 `operation_id`、`barrier_epoch` 与 `CoordinatorEpoch`（竞争失败或过期 CAS 返回 `SERIALIZATION_CONFLICT` 并维持 `DENY`），且严格遵循以下两类之一的操作专属释放契约：
  - **Restore 释放 CAS**：同时以当前 `CoordinatorEpoch`、持久化 `READY`、精确 Witness seal、全部五份持久化参与者 `release_restore_gate` 回执以及匹配的 `RestoreId`/`state_digest` 为前置条件。
  - **Restore 提交前中止 CAS** *（仅限阶段 1–3；阶段 4 持久化 `COMMIT` 后严禁使用）*：同时以当前 `CoordinatorEpoch`、匹配的 `RestoreId` 与当前 `barrier_epoch`、全部五份持久化 `RestoreSafeAbortReceipt` 证明（确认私有暂存已丢弃且原有线上映像完好）、Witness 一致性核验（确认无已提交更新元组）、持久化提交前中止决策、在全局屏障维持 `DENY` 期间读回的全部五份持久化 `release_restore_abort_gate` 回执以及匹配的 `state_digest` 为前置条件（任何崩溃或未知回执均维持 `DENY` 并按同一 `RestoreId` 幂等恢复）。
  - **Forget 释放 CAS**：同时以当前 `CoordinatorEpoch`、匹配的 `ForgetOperationId` 与当前 `barrier_epoch`、持久化 D 签发 `(fence_scope_key, fence_generation)`、经持久化读回核验的全部五份参与者 `commit_forget` 回执以及匹配的 `state_digest` 为前置条件。
  - **Forget 决策前中止 CAS** *（仅限提交决策前；持久化 `commit_forget` 决策后严禁使用）*：同时以当前 `CoordinatorEpoch`、匹配的 `ForgetOperationId` 与当前 `barrier_epoch`、持久化决策前中止证明（确认零围栏提交且全部已 prepare 参与者已回滚或保持 fenced）以及匹配的 `state_digest` 为前置条件。
- **线性化最终边界强校验（零陈旧 `OPEN`）**：D1（含 D1.b）–D5 的每条受保护读、写、搜索、导出、快照、投递、重建与发布路径，都必须（MUST）在**最终可见性/提交边界**读取或同步核验线性化屏障权威及其当前 `barrier_epoch`（及适用围栏）；仅准入时检查、未经验证的本地缓存以及异步/最终一致副本严禁（MUST NEVER）授权 `OPEN`。任何权威不可用、网络分区、状态不可读回或 `barrier_epoch` 失配一律 Fail-Closed 维持 `DENY`（`DEGRADED_FENCED`）。
- **禁止静默释放**：任一参与者未确认关门即进入 `DEGRADED_FENCED`，按同身份有界重试并升级人工介入；超时或部分 ACK 严禁（MUST NEVER）释放屏障。

**Forget 生命周期**：
1. 校验发行方、规范请求与 D1–D5 注册；D 将围栏安装与生产者准入/发布串行化。
2. 协调器持久化意图并向 D1–D5 分发 `prepare_forget`；各参与者持久化封闭可见性后返回 prepared 回执。
3. 仅当全部五个 prepared 回执一致匹配 `(tenant_scope, ForgetOperationId, target_digest, fence_scope_key, fence_generation)`，协调器方持久化提交决策并向 D1–D5 分发 `commit_forget`（未知 ACK 通过 `resolve_forget` 解析）。
4. 仅当全部五份持久化 `commit_forget` 回执均经读回核验后，协调器方可执行 **Forget 释放 CAS**（`DENY -> OPEN`，`barrier_epoch + 1`），绑定 `(CoordinatorEpoch, ForgetOperationId, 当前 barrier_epoch, D 签发围栏, 5 份持久化 commit 回执, state_digest)`。解除全局准入屏障仅恢复正常非遗忘业务流量；被遗忘对象在 D1–D5 全域仍永久受持久化 D 签发围栏抑制，严禁（MUST NEVER）重新可见。Forget 释放 CAS 前崩溃一律维持 `DENY`（Fail-Closed），通过 `resolve_forget` 幂等前滚后再执行 CAS；任何过期 Forget CAS 或并发操作身份失配均返回 `SERIALIZATION_CONFLICT` 并维持 `DENY`。
5. 提交决策前失败仅在可证明无围栏提交且已 prepare 参与者已回滚或保持 fenced 时方可中止（仅在取得持久化中止证明后，通过绑定同一 `ForgetOperationId`、`barrier_epoch` 与 `CoordinatorEpoch` 的原子中止 CAS 解除 `DENY`）；提交决策后失败**仅允许前滚**。可见性封闭后物理清理幂等推进，清理延迟绝不重新开放可见性。

## 5. 五阶段 `RESTORE_FENCED` 状态机

### 5.1 收敛规范状态空间

协调器状态机由 **5 个顺序阶段**、**2 个边界态**（`IDLE`、`READY`）与 **2 个闭门故障态**（`DEGRADED_FENCED`、`ABORTED_ROLLBACK_DETECTED`）构成。`RESTORE_FENCED` 是贯穿五阶段与两故障态的统一闭门不变量（非冗余中间态）。

`IDLE → PHASE_1_FENCE_SNAPSHOT → PHASE_2_STAGE_VALIDATE → PHASE_3_RECONCILE → PHASE_4_COMMIT_PREPARED → PHASE_5_ACTIVATE → READY`

| 阶段 | 进入前提 | 必需动作（短本地事务；严禁跨 RPC 持有库锁） | 退出谓词（须持久化读回） |
|---|---|---|---|
| **1. `PHASE_1_FENCE_SNAPSHOT`** | 已认证 `RestoreRequest`；D1–D5 已注册；Witness 可达；无冲突 `RestoreId` | 持久化 `RestoreId` 与全局拒绝屏障；关闭全部五门（在 V3 OD-01/#3178 的 Phase 1 Local-First 中，同库于单文件 `brain.sqlite` 的 D4、D1 含 D1.b 与 D2 必须（MUST）在外部 RPC 前通过统一 `SqliteUnitOfWork` 单一 `BEGIN IMMEDIATE` 事务原子提交屏障与闭门状态）；采集源快照 ID、权威水位、参与者 high-water 与先前 Witness tuple；密封阶段 1 摘要 | 五门持久化关闭；快照清单与阶段 1 Witness seal 读回一致 |
| **2. `PHASE_2_STAGE_VALIDATE`** | 阶段 1 回执与 Witness seal 已验证；五门保持关闭 | 私有暂存 D1–D5 恢复映像；校验 Schema、完整性、租户范围、跨域引用、事件/上下文谱系与水位边界 | 全部 5 份 stage 回执绑定同一 `RestoreId`/清单摘要；零暂存可见性；阶段 2 Witness 校验通过 |
| **3. `PHASE_3_RECONCILE`** | 阶段 2 完成；D/I 权威可达；五门保持关闭 | 重放权威 D Forget 围栏/投影与 I `PermissionEpoch`；对账生产者屏障与规范水位；基于合资格行重建 D2/D3；清理/抑制不合格 D5 引用；拒绝围栏后派生 | 各域证明已应用水位 >= 权威要求；零账本缺口/未知态；全部 5 份对账回执匹配公共摘要 |
| **4. `PHASE_4_COMMIT_PREPARED`** | 阶段 3 完成；Witness tuple 单调；当前 `CoordinatorEpoch` 有效 | 持久化单一协调器 `COMMIT` 决策；在 Witness 密封 commit-intent tuple；在五门保持关闭下向 D1–D5 分发幂等 `commit_prepared_restore` | 持久化 `COMMIT` 决策、Witness seal 与全部 5 份 commit-prepared 回执读回并绑定同一 `RestoreId`、`CoordinatorEpoch` 与摘要 |
| **5. `PHASE_5_ACTIVATE`** | 阶段 4 完成；Witness 校验已提交 tuple；无分叉/回退 | 向 D1–D5 分发 `activate_restore`；待全部 5 份激活回执持久化且最终 Witness 校验通过后，持久化并读回 `READY` + Witness seal；在**单一全局准入屏障保持 `DENY`** 下向 D1–D5 分发 `release_restore_gate`；**仅在全部 5 份释放回执均读回后**通过原子 CAS（`barrier_epoch + 1`）将权威全局准入屏障从 `DENY -> OPEN`，条件同时绑定 `(CoordinatorEpoch, 持久化 READY, 精确 Witness seal, 全部 5 份释放回执, RestoreId, state_digest)` | 全部 5 份激活回执、持久化 `READY` + Witness seal、全部 5 份参与者门释放回执及全局屏障原子解除均针对已提交 epoch 与摘要校验通过 |

### 5.2 转换不变量与崩溃恢复

- **单调且不可跳步**：状态转换绝不跳过阶段、降低 epoch 或凭耗时推断缺失回执。
- **提交分界点**：持久化 `COMMIT` 前（阶段 1–3），经证明的安全中止须先执行 `abort_restore`（在保持本地门关闭下清理私有暂存并保留原线上映像），核验全部五份持久化 `RestoreSafeAbortReceipt` 与 Witness 一致性并持久化提交前中止决策，在全局屏障维持 `DENY` 期间向 D1–D5 派发幂等 `release_restore_abort_gate`，且**仅能**在全部五份持久化中止门释放回执读回后，经 §4 **Restore 提交前中止 CAS**（`DENY -> OPEN`，`barrier_epoch + 1`）退回 `IDLE`（任何崩溃或未知回执均维持 `DENY` 并进入闭门恢复）；持久化 `COMMIT` 后（阶段 4–5）**仅允许前滚**，禁止中止或回退旧映像。
- **`DEGRADED_FENCED`（可重试故障态）**：任一非终态遇可用性或未知结果时进入。保持全门关闭；仅在通过持久化回执与 Witness 读回重新证明全部谓词后，以相同 `RestoreId` 与严格更大的 `CoordinatorEpoch` 从原中断阶段幂等恢复（对已执行幂等步骤——含部分 `abort_restore`/`release_restore_abort_gate` 丢失 ACK——按 §3 规则 2 执行纪元重绑定，不重复变更状态且不触发 `IDEMPOTENCY_CONFLICT`）。未受影响租户范围仅在隔离显式、持久且独立验证防泄漏时方可继续。
- **`ABORTED_ROLLBACK_DETECTED`（终态故障）**：严格专用于且仅在任一阶段检测到 Witness 回滚/分叉、签名无效、完整性摘要失配或权威回退（`FENCE_REGRESSION`、`FENCE_CONFLICT`、`INTEGRITY_FAILURE`）时进入；被拒绝的 `IDEMPOTENCY_CONFLICT` 重复请求严禁（MUST NOT）触发 `ABORTED_ROLLBACK_DETECTED`，亦不得篡改原操作的持久化状态、回执或门控。对该 `RestoreId` 为终态；禁止自动重试、本地备份覆盖或时钟比较释放，必须经人工取证审查并签发新 `RestoreId` 与严格更新的 Witness tuple。
- **严格 `READY` 序与全局原子可见性**：持久化 `READY` + Witness seal 必须（MUST）严格**先于**任何 `release_restore_gate` 指令完成读回；且在**全部 5 份**参与者门释放回执持久化读回并由线性化屏障权威提交原子 CAS（`barrier_epoch + 1`）翻转单一全局准入屏障（`DENY -> OPEN`，条件绑定 `(CoordinatorEpoch, READY, Witness seal, 全部 5 份释放回执, RestoreId, state_digest)`）前，外部读写/查询必须（MUST）持续保持拒绝（任一参与者单独释放或陈旧缓存 `OPEN` 绝不得提前暴露局部跨域状态）。若在 `READY`、部分门释放与屏障 CAS 之间崩溃，全局屏障保持 `DENY`（Fail-Closed），恢复仅重放剩余幂等门释放并在五域齐备后执行原子 CAS。

## 6. 五域专属门禁增量要求（D1–D5）

全部五个域均遵守 §§3–5 公共规则（最终边界屏障校验、私有暂存、绑定同一 `RestoreId`/`CoordinatorEpoch`/摘要、`resolve_*` 读回恢复、以及全局 `READY` + Witness seal 前禁止本地开门——仅在阶段 1–3 提交前安全中止路径中，于持久化提交前中止决策与 Witness 一致性核验完成后允许通过 `release_restore_abort_gate` 释放）。各域专属义务：

| 域 | 权威角色 | 专属 Forget 与恢复门增量要求 |
|---|---|---|
| **D1 `primary_canonical`** *（含 D1.b `context_version_store`；Phase 1 适配器 `brain.sqlite`，Phase 2+ PostgreSQL/等价主库）* | 规范主真相、操作账本及 D1.b 上下文版本/头/pinned-truth 引用 | 暂存前关闭读/写/查询/快照/导出；校验 D 围栏代次、提交游标与 `PermissionEpoch`；拒绝低于权威/Witness 水位的候选；统一 D1 投影覆盖历史 `context_forget_fences`（历史状态不得降低围栏）；在 Phase 1 Local-First（V3 OD-01/#3178）中，D1（含 D1.b）必须（MUST）与同库 D4、D2 共同在统一 `SqliteUnitOfWork`（`BEGIN IMMEDIATE`）内原子完成阶段 1 屏障/闭门持久化，且严禁跨 RPC 持有库锁。 |
| **D2 `fts5`** | 派生全文索引（非权威） | 封闭搜索/导出/重建；对照 D1 快照核验暂存索引或仅基于 Forget/权限对账后合资格行重建；READY 与门释放前禁止发布。 |
| **D3 `vector_index`** | 派生向量与水位（非权威） | 持久化 `restore_gate_state` 在门关闭、过期、未知或失配时，必须（MUST）在开启写事务前拒绝 `begin_write`，在读取向量/返回命中前拒绝 `search`，并拦截批量导入、压缩、重建与水位推进。 |
| **D4 `event_store`** | 权威事件接纳与 Forget 投影 | 封闭载荷读取、事件接纳、outbox 重放与重建；将 `authoritative_forget_projections` 与 `authoritative_target_fences` 统一绑定到协调器身份；拒绝空/未绑定投影、缺口、未知结果与围栏后派生。 |
| **D5 `external_carrier`** | 内容寻址外部对象、备份与清单（对象存在不构成权威） | 隔离暂存清单/对象；阶段 3 对账完整引用图；幂等抑制并物理清理已遗忘、过期、撤销或孤儿对象及全部可达引用；绝不以对象存在推断有效性或成功。 |

## 7. 独立 `AntiRollbackWitness`

### 7.1 故障域隔离、单调性命名空间键与 Port

`AntiRollbackWitness` 必须（MUST）位于独立故障域（独立信任根、凭据与持久化单调存储——绝不得仅存放在可与 D1–D5 一并回滚的数据库、备份、快照、卷或云控制面中）。

- **分离单调性命名空间（与 #3178 对齐）**：
  - `witness_epoch`：Witness 自身 `tenant_scope` 账本域内的无符号严格单调计数器（独立于 D 的围栏代次）。每个新接受的 tuple 在 `tenant_scope` 内必须（MUST）具有严格更大的 `witness_epoch`。
  - `fence_generation`：**严格**限定于精确 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 的无符号单调计数器。新 tuple 必须（MUST）满足 `fence_generation >= last_accepted[fence_scope_key]`。同一租户内 Partition A / Scope X 已记录的更高 `fence_generation`，严禁（MUST NOT）导致 Partition B / Scope Y 上合法的较低 `fence_generation` 被误判为回滚。
  - 相同 `(witness_epoch, fence_scope_key, fence_generation)` **仅**在精确幂等重放（相同操作 ID、tuple 与 `state_digest`）时接受。任何回退、摘要变更、分叉、nonce 重复且 payload 变更或 MAC/签名无效均 fail-closed（`ABORTED_ROLLBACK_DETECTED`）。
  - `seal`、`verify` 与崩溃恢复读回必须（MUST）使用完全一致的 `(tenant_scope, fence_scope_key)` 键。
- **密码学绑定**：每个 `seal` 与 `verify` 证明必须（MUST）对规范字节签名/MAC，绑定 `(d_authority_ledger_id, namespace_or_partition_id, forget_target_scope_digest, d_checkpoint_id, d_checkpoint_digest, witness_profile_id)` 及操作 ID、`CoordinatorEpoch`、`witness_epoch`、`fence_scope_key`、`fence_generation` 与域分离 `state_digest`（承诺 D1–D5 回执摘要、清单、权威水位、`PermissionEpoch`、阶段、先前 tuple 与状态根）。跨账本、跨分区、跨目标 Scope、跨 checkpoint、改摘要或跨 profile 替换即使签名有效也必须（MUST）拒绝。密钥轮换单调并保留未过期证明校验能力；私钥永不进入回执或日志。

```rust
trait AntiRollbackWitness: Send + Sync {
    fn seal(&self, req: &WitnessSealRequest) -> Result<WitnessSeal, WitnessError>;
    fn verify(&self, proof: &WitnessProof) -> Result<VerifiedWitnessTuple, WitnessError>;
}
```

任何 Witness API 均不得支持递减、重置、从备份恢复或调用方自选较低 epoch。

### 7.2 Witness 配置 Profile、仲裁与时序边界

1. **`LocalHardwareWitness`**：采用带认证策略的 TPM 2.0 NV 单调计数器（或等价隔离硬件单调介质；NV 递增即线性化点；支持时密封密钥不可导出）。OS Keychain / Secure Enclave 仅可在与硬件单调计数器配对时持有签名密钥。普通文件、软件钥匙串或同机随库计数器均无效。硬件清除/重置/失去 attestation 即配置失效（禁止从备份冷启；换机迁移须经独立认证交接证明严格更新的 tuple）。
   - **TPM 2.0 NV 递增限流与闪存磨损保护**：实现必须（MUST）对 `TPM2_NV_Increment` 施加有界限流与合并纪元/批处理写入预算，防止高频操作或重试循环耗尽 TPM NV 闪存擦写寿命或引发 NV 磨损 DoS，同时严禁跳过或削弱已提交 Forget/Restore 线性化点的持久化。具体限流与写预算阈值标注为 `[TO_VALIDATE]`，待 Owner I 在未决 Issue `#3582` 中完成硬件配置校准；触发限流或 NV 写预算耗尽时必须（MUST）fail-closed 进入 `DEGRADED_FENCED`（严禁绕过硬件单调性）。
   - **字典攻击（Dictionary Attack，DA）锁定处置与恢复**：任何 `TPM_RC_LOCKOUT` 或硬件字典攻击锁定事件均必须（MUST）立即 fail-closed 进入 `DEGRADED_FENCED`，零回退至软件计数器、本地文件或未校验状态。自动调用方必须（MUST）实施有界退避/熔断，避免重试延长锁定时长。恢复必须（MUST）经认证且受策略授权的 DA 锁定重置（`TPM2_DictionaryAttackLockReset` 或等价硬件证明恢复），并在恢复业务前完成单调 NV 计数器与 attestation 读回核验（跟踪于未决 Issue `#3582`）。
   - **硬件能力分级离线 Lease 限制**：离线 Lease 资格与允许时长必须（MUST）严格受经验证的硬件能力分级约束，与 Owner I 在未决 Issue `#3582` 中的四级分类对齐：
     - `TIER_1_HW_MONOTONIC_NV`（TPM 2.0 NV / 专用硬件单调计数器）：唯一允许在 Owner I 策略上限内签发完整本地防回滚离线 Lease 的能力等级。
     - `TIER_2_HW_KEY_ATTESTED_NO_NV`（具备硬件证明密钥但无应用级 NV 计数器，如 Secure Enclave / StrongBox）：必须（MUST）受限于更短的 Owner I 治理在线对账租约上限（前提是配对可硬件验证的非回滚单调时钟），且在未完成在线 `CloudExternalWitness` 对账前严禁（MUST NOT）声称具备独立本地快照防回滚保护。
     - `TIER_3_OS_KEYCHAIN_ONLY`（仅 OS Keychain / DPAPI，缺乏可硬件验证的非回滚单调时钟）：离线 Lease 上限必须（MUST）为 `0`（禁止离线 Lease；必须依赖在线 `CloudExternalWitness` 校验，断连时 fail-closed 进入 `DEGRADED_FENCED`）。
     - `TIER_4_UNTRUSTED_SOFTWARE`（无硬件信任根的纯软件存储）：离线 Lease 上限必须（MUST）为 `0`（禁止离线模式；严禁承载高敏 Forget 证明）。
2. **`CloudExternalWitness`**：外部 KMS/HSM 签名权威 + 独立于 D1–D5 及其备份的 CFT 共识仲裁账本（单一最终一致对象存储无效）：
   - 投票成员 `N = 2f + 1`（`N >= 3`，容错预算 `f = floor((N - 1) / 2)`）；超过 `f` 节点不可用即 fail-closed。
   - 显式单调 `membership_epoch` 与成员集绑定每次 seal/读/lease/成员变更；过期 epoch 响应无效。
   - 严格读写仲裁交集 `Q_r + Q_w > N` 且 `Q_w > N/2`；仅在 `Q_w` 持久化提交后确认 seal。
   - Leader 切换推进单调 term/epoch fencing 令牌；成员拒绝过期 Leader 提案/提交。
   - 成员变更通过联合共识或单节点渐进变更保留完整单调历史，禁止截断或分叉。
   - 仲裁丢失、成员不明、term 过期或历史未验证一律维持 `DEGRADED_FENCED`（零单节点或本地缓存回退）。
3. **统一规范时序与离线 Lease 边界**：
   - Witness RPC 超时上限 `<= 5s`；超时返回 `WITNESS_UNAVAILABLE`（非成功亦非否决证明）。
   - 在线 Lease `<= 30s`，在剩余有效期降至 `2 * max_clock_skew + 1 * rpc_deadline` 前续租；协调器与 Witness 最大允许时钟偏差 `2s`（超限即 Lease 失效）。Lease 过期以 Witness 权威单调/共识时间为准（协调器挂钟仅参考）；Lease 绝不授权较低 epoch。
   - 离线同步 Lease（与 `CloudExternalWitness` 断连期间）：受显式配置的有限整数 `max_offline_witness_sync_lease_ms` 约束，并按确定性硬件能力分级硬上限 `policy_upper_bound_ms(capability_tier)` 校验：`TIER_1_HW_MONOTONIC_NV <= 86_400_000` ms（24 小时）、`TIER_2_HW_KEY_ATTESTED_NO_NV <= 3_600_000` ms（1 小时）、`TIER_3_OS_KEYCHAIN_ONLY = 0` ms（无硬件可验证非回滚单调时钟时禁止离线 Lease，强制在线 `CloudExternalWitness` 校验或断连时 fail-closed 进入 `DEGRADED_FENCED`）、`TIER_4_UNTRUSTED_SOFTWARE = 0` ms（禁止离线模式；未来任何分级上限调整均须经未决 Issue `#3582` 跟踪的 Owner I 版本化策略批准）。Tier 1–2 必须（MUST）满足严格双边校验 `0 < max_offline_witness_sync_lease_ms <= policy_upper_bound_ms(capability_tier)`，Tier 3–4 必须（MUST）强制 `max_offline_witness_sync_lease_ms == 0`。任何 `policy_upper_bound_ms(capability_tier)` 不可用、未校准、非有限或非法，或 `max_offline_witness_sync_lease_ms` 缺失、格式非法、非有限、越界（Tier 1–2 中 `<= 0` 或 `> policy_upper_bound_ms`；Tier 3–4 中 `!= 0`）的配置，均必须（MUST）fail-closed 拒绝（禁用离线模式，断连时进入 `DEGRADED_FENCED`）。实现一致性测试套件必须（MUST）覆盖边界用例：Tier 1–2 的 `0`、`policy_upper_bound_ms(tier)`、`policy_upper_bound_ms(tier) + 1`，Tier 3–4 非零值拒绝，以及策略上限缺失/未校准/非法时的拒绝。该 Lease 必须（MUST）密码学绑定证明 tuple、设备 attestation、能力分级与最后已确认 Witness 水位，并由跨休眠/重启连续且可硬件验证的非回滚单调时钟计量。Lease 过期、绑定缺失/越界或重启后时钟连续性不可证一律 fail-closed 进入 `DEGRADED_FENCED`，直至在线 Witness 对账成功（零挂钟回退或 Lease 重置）。

## 8. 跨域并发与可观测性不变量

1. 围栏安装与生产者准入及最终发布串行化；所有重试、DLQ 重放与重建必须保留原始谱系身份并重新核验当前围栏与 `PermissionEpoch`。
2. 结构化、租户脱敏的仅追加证据记录操作/恢复 ID、`DomainId`、阶段、`CoordinatorEpoch`、`fence_scope_key`、`fence_generation`、处置结果、回执摘要、`witness_epoch`、`state_digest`、转换结果与有界错误码（严禁记录原始载荷、密钥、凭据或敏感目标内容）。
3. 指标明确区分参与者不可用、Witness 不可用、完整性失败、权威过期、未知结果、degraded-fenced 时长与回滚检测。监控看板严禁（MUST NEVER）将低错误率或超时流逝解释为开门许可。

## 9. 一致性与崩溃注入验收矩阵（未来实现门禁）

以下向量为必需的未来一致性测试（不声称已执行）。通过须为每个域/阶段提供持久化证据，且每个负向向量均在受保护可见性之前拒绝（内存 mock 无效）。

### 9.1 Forget 端到端（`F-01`–`F-09`）与五阶段崩溃注入（`R-01`–`R-14`）

| ID | 故障 / 场景 | 必需结果 |
|---|---|---|
| `F-01` | Forget 目标横跨 D1（含 D1.b）、D2、D3、D4、D5 | 五域共同 prepare 并 commit 同一 D 围栏；D1.b 由 D1 覆盖；零遗漏 |
| `F-02` | 参与者 prepare 后、协调器 commit 前崩溃 | 五域保持 fenced 或解析为已证中止；同令牌恢复 |
| `F-03` | 参与者持久化 commit 后丢失 ACK | `resolve_forget` 返回原始回执；零重复逻辑副作用 |
| `F-04` / `F-05` | 同令牌同摘要重放（`F-04`）vs 相同 `ForgetOperationId`/`RestoreId` 携带不同语义 `request_digest` 的冲突重复请求（`F-05`） | 返回相同回执（`F-04`）；以 `IDEMPOTENCY_CONFLICT` 拒绝冲突重复请求且不触发 `ABORTED_ROLLBACK_DETECTED`，证明原 `ForgetOperationId`/`RestoreId` 持久化记录与回执零污染、非终态原操作仍可凭原始 `request_digest` 持续恢复/完成（已终态操作保持永久终态），且零可见性变更或全局 `DENY` 绕过（`F-05`） |
| `F-06` | 生产者准入/最终发布与围栏安装并发竞争 | 唯一串行序；零围栏后可见派生 |
| `F-07` / `F-08` | 参与者缺失/重复/代次过期（`F-07`）；重试/DLQ/延迟结果引用已遗忘谱系（`F-08`） | 拒绝接纳或保持 fenced，绝不部分成功（`F-07`）；拒绝/隔离，零发布（`F-08`） |
| `F-09` | Forget `DENY -> OPEN` 屏障 CAS 前后崩溃、并发 Forget/Restore 操作或过期 Forget CAS | 五份 `commit_forget` 持久化读回与匹配 `(ForgetOperationId, barrier_epoch, CoordinatorEpoch)` 的 CAS 成功前维持 `DENY`；过期/并发 CAS 返回 `SERIALIZATION_CONFLICT`；屏障解除后被遗忘目标仍受 D 围栏永久抑制 |
| `R-01` / `R-02` / `R-03` | 阶段 1 写意图前（`R-01`）、五门全闭前（`R-02`）或阶段 1 Witness ACK 前（`R-03`）崩溃 | 同 `RestoreId` 重复阶段 1（`R-01`）；关闭余门（`R-02`）；核验/重试精确 seal 且五门保持关闭（`R-03`） |
| `R-04` / `R-05` | 阶段 2 暂存期间（`R-04`）或协调器落盘 stage 回执前（`R-05`）崩溃 | 幂等清理/复用私有暂存且零可见性（`R-04`）；`resolve_restore` 恢复精确回执（`R-05`） |
| `R-06` / `R-07` | 阶段 3 重放期间（`R-06`）或对账回执后进入阶段 4 前（`R-07`）崩溃 | 幂等重放权威投影并拒绝回退（`R-06`）；核验水位并仅从阶段 4 继续（`R-07`） |
| `R-08` / `R-09` | 阶段 4 Witness seal 后写 commit-prepared 前（`R-08`）或持久化 `COMMIT` 后激活前（`R-09`）崩溃 | 核验精确 Witness tuple 且不生成冲突 seal（`R-08`）；仅前滚，禁止中止（`R-09`） |
| `R-10` / `R-11` / `R-12` | 激活 1–4 域后（`R-10`）、5 域激活后写 `READY` 前（`R-11`）或写 `READY` 后部分门释放/原子 `DENY -> OPEN` 屏障 CAS 前（`R-12`）崩溃 | 第 5 域激活与 `READY` 前保持全门关闭（`R-10`）；读回并幂等发布 `READY`（`R-11`）；屏障维持 `DENY`，拒绝过期释放/CAS，重放余门释放后执行原子 CAS（`R-12`） |
| `R-13` | 阶段 1–3 通过 `abort_restore` + `release_restore_abort_gate` 提交前安全中止期间出现部分完成、ACK 丢失与幂等重试、中止决策/中止门释放与 Restore 提交前中止 CAS 之间崩溃或过期/并发中止 CAS | 未知 `abort_restore`/`release_restore_abort_gate` ACK 通过只读 `resolve_restore` 解析并幂等重试；在全部五份持久化 `RestoreSafeAbortReceipt`、Witness 一致性核验、持久化提交前中止决策、全部五份持久化 `release_restore_abort_gate` 回执与匹配 `(RestoreId, barrier_epoch, CoordinatorEpoch)` 的中止 CAS 成功前维持 `DENY`；过期/并发 CAS 返回 `SERIALIZATION_CONFLICT`；阶段 4 `COMMIT` 后严禁使用 |
| `R-14` | 恢复或中止途中发生协调器故障切换（严格更新 `CoordinatorEpoch`），伴随部分 `abort_restore`/`release_restore_abort_gate` 完成、旧纪元 ACK 丢失及旧协调器并发重试 | 新协调器经只读 `resolve_restore` 核实后，以不变语义 `request_digest` 幂等重放（不触发 `IDEMPOTENCY_CONFLICT`、无重复变更）获取重绑定当前 `CoordinatorEpoch` 的 `ParticipantReceipt`，补齐剩余域并完成原子 CAS；旧协调器被 `STALE_COORDINATOR` 拒绝且零变更 |

### 9.2 域级负向（`D-01`–`D-11`）与 Witness 攻击（`W-01`–`W-12`）向量

| ID | 攻击 / 故障 | 必需 Fail-Closed 拒绝 |
|---|---|---|
| `D-01` / `D-02` / `D-03` | 围栏期间 D3 `begin_write`（`D-01`）、`search`（`D-02`）或重建/导入/压缩（`D-03`） | 开启事务/读向量/返回命中前拒绝；零水位推进 |
| `D-04` / `D-05` / `D-06` | 恢复期间 D1.b `commit_version`（`D-04`）或 `load_version`/`load_latest_head`（`D-05`）；历史 `context_forget_fences` 冲突（`D-06`） | 提交/读取前拒绝（`D-04`/`D-05`）；统一 D 投影胜出，历史状态不得降围栏（`D-06`） |
| `D-07` / `D-08` / `D-09` | D4 空/未绑定投影（`D-07`）；D2 含已遗忘行重建（`D-08`）；D1 候选低于 Witness/权威水位（`D-09`） | 校验失败（`D-07`）；排除遗忘行并保持 fenced（`D-08`）；拒绝候选并记录回滚（`D-09`） |
| `D-10` | 门关闭/过期/低于水位时 D5 读取、导出、投递或激活 | 访问载体前拒绝；绝不暴露旧或已遗忘外部制品 |
| `D-11` | Phase 2+ 分库部署下，某域读取陈旧缓存/异步副本 `OPEN`、失配 `barrier_epoch`，或网络分区致屏障权威不可达 | 在最终可见性边界 Fail-Closed 维持 `DENY`（`DEGRADED_FENCED`）；零部分跨域可见 |
| `W-01` / `W-02` / `W-03` | 有效认证的旧库+旧本地 anchor（`W-01`）；重放旧签名证明（`W-02`）；同 tuple 异 `state_digest`（`W-03`） | `ABORTED_ROLLBACK_DETECTED`；保持全门关闭 |
| `W-04` / `W-05` / `W-06` | 云 Witness 断网（`W-04`）；时钟偏差 `> 2s` 或 Lease 过期（`W-05`）；TPM NV 清除/失去 attestation（`W-06`） | `DEGRADED_FENCED` + 同身份重试（`W-04`）；拒绝 Lease/激活（`W-05`）；配置不可用且禁从备份冷启（`W-06`） |
| `W-07` / `W-08` | Witness 密钥轮换（`W-07`）；Forget 或任一恢复阶段提交过期 `CoordinatorEpoch`（`W-08`） | 保留旧版本校验并拒绝已撤销根（`W-07`）；`STALE_COORDINATOR` 且零修改/释放（`W-08`） |
| `W-09` | 跨 `d_authority_ledger_id`、`namespace_or_partition_id`、`forget_target_scope_digest`、`d_checkpoint_id`/摘要或 `witness_profile_id` 替换有效签名证明 | 作为 tuple 绑定失配拒绝 |
| `W-10` / `W-11` | `LocalHardwareWitness` NV 递增后 ACK 前崩溃（`W-10`）；离线 Lease 达 `max_offline_witness_sync_lease_ms` 或重启后时钟连续性不可证（`W-11`） | 视为 unknown；读回硬件计数器/tuple 并同身份解析且不递减（`W-10`）；`DEGRADED_FENCED` 直至在线对账成功（`W-11`） |
| `W-12` | 同租户跨分区/跨目标 Scope 乱序 `fence_generation`：Partition A / Scope X 密封 `20`，Partition B / Scope Y 携严格更大 `witness_epoch` 合法密封 `4`，随后 A/X 企图密封 `19` 或 B/Y 企图密封 `3` | B/Y（`4`）接受且零误报回滚，因 `fence_generation` 严格按 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 键控；后续回退（A/X `19`、B/Y `3`）作为回滚 fail-closed 拒绝 |

## 10. 解冻后 Rust 实施债务登记表与证据边界

以下条目均延后至仓库正式解冻后实施（crate 分层规则持续生效：`memory-storage` 定义 Port，适配器实现，严禁向下导入适配器）：

| 债务 ID | 目标路径 | 延后实施工作 |
|---|---|---|
| `UFD-01` | `crates/memory-storage/` | 定义 `DomainId`、Forget/Restore 请求/回执/错误类型与 `ForgetParticipant` / `RestoreParticipant` Port |
| `UFD-02` | `crates/memory-storage-sqlite/src/restore_gate.rs` | 将恢复校验、认证 anchor 与暂存激活适配到五阶段 `RestoreParticipant` |
| `UFD-03` | `crates/memory-event-store-sqlite/src/authoritative_fence.rs` | 将 `AuthoritativeForgetFence`、`AuthorityRestoreGate`、`authoritative_forget_projections` 与 `authoritative_target_fences` 适配至协调器回执 |
| `UFD-04` | `crates/memory-storage-sqlite/src/context_version_store.rs` | 以统一 D1 围栏投影替代独立 `context_forget_fences`；门控 commit/load/head |
| `UFD-05` | `crates/memory-storage-sqlite/src/vector_index.rs` | 持久化并在 `begin_write`、`search`、重建、导入与水位变更前强制校验 `restore_gate_state` |
| `UFD-06` | `crates/memory-storage-sqlite/src/`（主库与 FTS5） | 实现 D1/D2 参与者注册、prepare/commit 回执、可见性抑制与恢复门 |
| `UFD-07` | 适配器装配（D1–D5） | 为每个 `DomainId` 装配唯一权威参与者至协调器且无向上依赖 |
| `UFD-08` | Witness 适配器模块 | 实现 `LocalHardwareWitness` 与 `CloudExternalWitness`，支持分离 `(tenant_scope, fence_scope_key)` 单调性、Lease 与密钥轮换 |
| `UFD-09` | 协调器模块 | 实现持久化日志、五阶段转换、`CoordinatorEpoch`、崩溃恢复与 fail-closed 状态 |
| `UFD-10` | 集成与故障注入测试 | 实现全部 §9 向量（`F-01`–`F-09`、`R-01`–`R-14`、`D-01`–`D-11`、`W-01`–`W-12`）与确定性崩溃钩子 |

**证据边界**：通过文档/双语门禁仅证明文档结构、源 blob 指针完整性与链接完整性，不证明 Rust 实现、物理删除、硬件 attestation、仲裁行为或运行时一致性。
