---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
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
      last_verification_note: "规范性架构契约；尚未证明实现、崩溃注入或生产环境一致性。"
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
    canonical_scope: "后端无关的多域 Forget、五阶段 RESTORE_FENCED 协调及独立防回滚 Witness 契约"
    canonical_scope_id: "consistency-recovery/unified-forget-restore-fenced-witness"
    canonical_scope_keywords:
      - unified-forget
      - restore-fenced
      - five-domain-coordination
      - anti-rollback-witness
      - crash-recovery
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/unified-forget-restore-fenced-witness-contract.md"
    en: "docs/en/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md"
    zh-CN: null
---

# 统一 Forget、RESTORE_FENCED 与独立防回滚 Witness 契约

- 源规范：[规范性英文源文件](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md)
- 源版本：ffca2c069a4b92773289d9665eb197c6b792bce6
- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 适用范围：纯架构收敛；不声明任何运行时实现符合性。

## 1. 目的、权威边界与非声明

本契约定义统一的后端无关 Forget/Restore 参与者协议、覆盖五个强制存储域的协调器、五阶段 `RESTORE_FENCED` 状态机，以及位于被恢复存储集合之外的独立故障域防回滚 Witness。

本契约对未来实现具有规范约束力，但不表示相关 Port、协调器、五域接线、Witness 适配器或一致性测试已经存在。仓库当前处于纯架构阶段：所有 Rust 变更均登记在第 12 节，必须等正式解冻后实施。不得将文档存在解释为实现已完成。

逻辑 Forget 发行方仍是负责签发 `ForgetOperationId`、`ForgetFenceCursor`、目标集合摘要和单调围栏代次的领域权威。授权策略仍由其权威方持有，并提供当前权限决策/epoch。Storage 负责持久化和执行这些事实，不得自行创建、降低、重新解释或推进这些事实。参与者回执只是物理事实，不等于逻辑 Forget 完成或全局策略完成。

物理一致性规则继续适用：独立资源不会因为共享操作 ID 就变成一个原子事务；已准备内容必须保持隐藏；未知结果必须保持未知；只有在所有必需参与者均有证据且决策持久化后才能激活。

## 2. 术语与身份

- **DomainId**：一个存储参与者域的封闭、稳定身份。
- **ForgetOperationId**：发行方为一次 Forget 请求创建的稳定身份。
- **IdempotencyToken**：限定于租户、操作类型和 DomainId 的不透明稳定令牌；其请求摘要不可变。
- **FenceEpoch**：发行方严格限定在精确 D 权威命名空间 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 内分配的单调围栏代次（遵循 #3178）。不同分区或不同目标 Scope 的代次彼此独立，不得互相比较；不等同于提交游标或权限 epoch。
- **RestoreId**：一次恢复尝试谱系的稳定身份；重试必须复用。
- **CoordinatorEpoch**：单调递增的协调器 fencing 代次；新 Leader 必须证明其代次高于已持久化代次。
- **ParticipantReceipt**：持久化回执，绑定 DomainId、操作身份、请求摘要、围栏/协调器 epoch、参与者本地持久化位置、处置结果和证据摘要。
- **Witness tuple**：`(tenant_scope, witness_epoch, fence_scope_key, fence_generation, state_digest)`，其中 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`。`witness_epoch` 在 Witness 自身的 `tenant_scope` 账本域内严格单调递增（独立于 D 的围栏代次）；`fence_generation` 严格在精确 `fence_scope_key` 内单调，不得跨无关分区或跨目标 Scope 比较；摘要承诺该 tuple 对应的完整规范状态。
- **隐藏（Hidden）**：所有普通读取、搜索、导出、缓存、快照、投递和派生发布路径均不可访问。

`DomainId` 是封闭枚举，且恰好包含五个必需值：`primary_sqlite`（D1）、`fts5`（D2）、`vector_index`（D3）、`event_store`（D4）和 `external_carrier`（D5）。这五个注册项均为 `required = 1`；部署在接受 Forget 或 Restore 前，必须为每个域注册且仅注册一个权威参与者。`context_version_store` 是 D1 `primary_sqlite` 内的逻辑子表面 **D1.b**，不是第六个/顶层 DomainId，也不是独立必需注册。其记录、head 和 pinned-truth 引用由 D1 的参与者回执、围栏、持久化和恢复门统一覆盖。缺少注册、同一域存在多个权威注册或出现未知 DomainId，均禁止接纳请求。可存在可选观察者，但不能代替必需注册。

## 3. memory-storage 中的后端无关参与者 Port

### 3.1 放置位置与依赖方向

本节的抽象契约 `ForgetParticipant` 和 `RestoreParticipant` 是**规范性目标契约抽象**，并不声称仓库中已存在同名 Rust trait。其预期放置位置是后端无关的 `memory-storage` 边界；实施前必须依据仓库当前 crate 分层规范再次核实。它们只能依赖更低层领域类型和后端无关契约类型，不得导入 `memory-storage-sqlite`、`memory-event-store-sqlite`、rusqlite、SQLite schema 或适配器专属错误类型。

预期实现方向是具体适配器向下依赖后端无关存储边界；精确的 L1/L2/L3 标签和依赖规则标识必须以实施时仓库当前分层规范为准。早期草案中的 `DEP-UP-02`、`DEP-UP-03`、`DEP-PORT-01` 和 `DEP-PORT-02` 在此不再被宣称为已核实的仓库规则标识。架构约束本身仍具规范性：禁止抽象到适配器的依赖边，允许适配器到抽象的依赖边。尤其是 `memory-storage` 不得依赖 `memory-storage-sqlite`；`memory-event-store` 不得依赖 `memory-event-store-sqlite`；适配器 crate 不得依赖应用 crate。

名称 `ForgetStorageParticipant` 和 `RestoreReconciliationParticipant` 是本契约引用的历史/示意标签，并非在已检查源码树中核实存在的 Rust 符号，也不是新的公共架构权威。其预期语义应提升到两个后端无关 Port，不得保留向下依赖；本文件不声称相关实现已经存在。

### 3.2 ForgetParticipant 契约

概念接口：

```rust
trait ForgetParticipant: Send + Sync {
    fn domain_id(&self) -> DomainId;
    fn prepare_forget(&self, request: &ForgetRequest)
        -> Result<ForgetPreparedReceipt, ParticipantError>;
    fn commit_forget(&self, prepared: &ForgetPreparedReceipt)
        -> Result<ParticipantReceipt, ParticipantError>;
    fn resolve_forget(&self, identity: &ForgetIdentity)
        -> Result<ForgetResolution, ParticipantError>;
}
```

具体 Rust 签名属于后续实现债务；以下语义为强制要求：

1. `prepare_forget` 验证租户/域绑定、发行方真实性、请求摘要、目标集合摘要和围栏代次单调性。它持久化意图，并立即对受影响内容实施读写可见性围栏。只有本地持久化屏障完成后才返回稳定准备回执。
2. `commit_forget` 幂等应用发行方的精确抑制/清除投影，并提交参与者终态 Forget 记录。不得自行创建目标、游标、代次或授权决策。
3. `resolve_forget` 是只读操作，在超时、ACK 丢失、进程重启或协调器切换后，按原操作/令牌/摘要解析结果。不得创建操作或推进围栏。
4. 相同租户、DomainId、操作身份、令牌和摘要必须返回原语义结果。同一身份配不同摘要返回 `IDEMPOTENCY_CONFLICT`。较低围栏 epoch 返回 `FENCE_REGRESSION`；相同 epoch 但目标绑定/摘要不同返回 `FENCE_CONFLICT`。
5. 参与者只有在回执和围栏投影持久化并读回后才可报告成功。超时或 ACK 缺失属于 `UNKNOWN`，既非成功也非中止。

### 3.3 RestoreParticipant 契约

概念接口：

```rust
trait RestoreParticipant: Send + Sync {
    fn domain_id(&self) -> DomainId;
    fn close_restore_gate(&self, request: &RestoreRequest)
        -> Result<ParticipantReceipt, ParticipantError>;
    fn stage_restore(&self, request: &RestoreRequest)
        -> Result<RestoreStageReceipt, ParticipantError>;
    fn reconcile_restore(&self, request: &RestoreRequest)
        -> Result<RestoreReconcileReceipt, ParticipantError>;
    fn commit_prepared_restore(&self, request: &RestoreRequest)
        -> Result<RestoreCommitPreparedReceipt, ParticipantError>;
    fn activate_restore(&self, request: &RestoreRequest)
        -> Result<ParticipantReceipt, ParticipantError>;
    fn release_restore_gate(&self, request: &RestoreRequest)
        -> Result<ParticipantReceipt, ParticipantError>;
    fn resolve_restore(&self, identity: &RestoreIdentity)
        -> Result<RestoreResolution, ParticipantError>;
}
```

恢复门必须覆盖所有读取和写入表面，包括直接 API、二级索引、缓存读取方、批处理任务、快照和后台重建器。暂存与协调结果必须保持私有。`commit_prepared_restore` 必须幂等地持久化并返回阶段 4 的 commit-prepared 回执，且须完成持久化读回。只有对精确的 `RestoreId`、协调器 epoch、Witness tuple 和状态摘要，才允许激活。`activate_restore` 本身绝不得释放参与者门控。`release_restore_gate` 是独立的幂等操作，只有在五份 `activate_restore` 回执均已持久化、最终 Witness 验证成功且协调器持久化的 `READY` 记录已验证后才允许执行。参与者也可采用严格定义的持久化 `READY` 观察协议实现释放，但必须在最终可见性边界验证相同条件。过期协调器不得激活或释放更新的围栏。

### 3.4 共享请求、令牌与回执规则

每条命令携带：租户范围；DomainId；ForgetOperationId 或 RestoreId；幂等令牌；规范请求摘要；发行方身份及认证证明；围栏代次；协调器 epoch；适用时的预期参与者回执/版本；以及追踪关联身份。摘要采用带版本、字段顺序明确、标识符规范化且具有域分离的规范编码。令牌不得跨租户或操作类型复用。

回执绑定所有命令身份字段，以及参与者本地持久化位置、结果处置、schema/profile 版本、状态摘要和回执完整性认证。同一命令重放返回同一回执。令牌被用于不同请求、参与者身份或租户时必须确定性冲突。本地墙上时钟时间戳仅用于诊断，不得作为排序依据。

### 3.5 确定性错误分类

| 错误 | 含义 | 协调器动作 |
|---|---|---|
| `INVALID_REQUEST` | 身份、scope、摘要或 schema 不合法 | 副作用前拒绝 |
| `UNAUTHENTICATED_ISSUER` | 发行方证明无效或无权 | 拒绝并保持围栏 |
| `UNKNOWN_DOMAIN` | DomainId 不在封闭集合内 | 拒绝接纳 |
| `MISSING_REQUIRED_PARTICIPANT` | 必需注册缺失 | 拒绝接纳，不允许部分成功 |
| `DUPLICATE_REQUIRED_PARTICIPANT` | 某 DomainId 有多个权威注册 | 拒绝接纳 |
| `IDEMPOTENCY_CONFLICT` | 同一身份/令牌对应不同摘要 | 隔离并 fail-closed |
| `FENCE_REGRESSION` | 输入代次低于持久化代次 | 进入 `ABORTED_ROLLBACK_DETECTED` |
| `FENCE_CONFLICT` | 相同代次的目标/状态摘要不一致 | 进入 `ABORTED_ROLLBACK_DETECTED` |
| `STALE_COORDINATOR` | 协调器 epoch 低于持久化代次 | 拒绝旧协调器并保持围栏 |
| `PARTICIPANT_UNAVAILABLE` | 必需参与者不可达 | 保持围栏，复用原身份重试 |
| `WITNESS_UNAVAILABLE` | 独立 Witness 无法认证/访问 | 保持围栏，禁止激活 |
| `INTEGRITY_FAILURE` | 摘要、schema、MAC/签名或持久化读回失败 | 隔离；仅在安全状态已证明时回滚 |
| `PARTICIPANT_STATE_UNKNOWN` | ACK/结果无法解析 | 保持 fenced 并继续协调 |
| `RESTORE_VALIDATION_FAILED` | 暂存映像或权威投影验证失败 | 丢弃暂存；安全决策前保持在线门控 |
| `SERIALIZATION_CONFLICT` | 并发操作未赢得规定的 CAS 顺序 | 解析原操作，不创建新令牌 |
| `DURABILITY_FAILURE` | 持久化屏障或读回失败 | 不生成回执，保持 fenced |

错误必须是稳定机器可读代码，并携带结构化、无秘密的上下文。后端错误文本只用于诊断，不得改变协调器决策。

## 4. 五域统一 Forget

### 4.1 强制参与者清单

| DomainId | 必需职责 | Forget 执行与恢复门控 |
|---|---|---|
| `primary_sqlite`（D1，包含 D1.b） | 主记录、版本、指针、持久化操作账本，以及 Context Version Store 逻辑子表面 | 受保护读写前安装权威围栏；应用精确抑制/清除投影；D1.b 的 Context 版本、head 和 pinned-truth 引用由同一 D1 参与者及回执覆盖 |
| `fts5`（D2） | 全文派生索引及行/文档映射 | 删除或抑制受影响行；阻止重建/重放重新引入被围栏来源 |
| `vector_index`（D3） | embedding、向量文档和 watermark/投影状态 | 抑制/删除受影响向量；`restore_gate_state` 必须同时门控 `begin_write` 和 `search` |
| `event_store`（D4） | 已接收事件 payload 和权威 Forget 投影 | 将现有 `authoritative_forget_projections`、`authoritative_target_fences` 与协调器操作/围栏身份统一 |
| `external_carrier`（D5） | 外部 artifact、备份和 carrier 引用/对象 | 在任何 carrier 读取/导出/恢复前应用相同 Forget 可见性围栏；阻止孤儿或陈旧 carrier 内容变为可见；幂等协调和清扫物理 artifact，且不得将 carrier 存在视为权威 |

五个必需参与者分别是 D1 `primary_sqlite`、D2 `fts5`、D3 `vector_index`、D4 `event_store` 和 D5 `external_carrier`。D1.b `context_version_store` 是 D1 内的逻辑子表面，由 D1 的单一参与者注册/回执覆盖，不得计作独立顶层域。即使多个域由同一物理 SQLite 文件承载，也不免除每个必需 DomainId 的回执、验证和协调器成员资格。如果一个物理事务覆盖多个域，每个必需域仍须生成绑定同一事务身份和摘要的回执。所有多域操作必须严格按冻结的全局锁顺序 `D4 -> D1 -> D2 -> D3 -> D5` 获取锁；不得反向获取或改变顺序。

### 4.2 Forget 顺序与完成条件

1. 认证发行方并验证规范 Forget 请求。接纳前解析 D1–D5 五个必需注册（D1.b 包含在 D1 内）。
2. 逻辑权威将 Forget 围栏安装与 producer/dependency 接纳、最终发布串行化。它签发单调围栏代次、目标集合摘要和适用游标。Storage 不签发这些事实。
3. 协调器持久化操作意图和幂等身份，然后向五域分发 `prepare_forget`。
4. 每个参与者持久化受影响读写围栏并返回准备回执。五份回执必须绑定同一租户、操作、目标摘要和围栏代次，协调器才可提交 Forget 投影。
5. 协调器持久化提交决策，再对每个参与者调用 `commit_forget`，并使用原令牌解析不确定结果。
6. 仅当五个终态回执均持久化并读回时，Forget 才在物理层完成。逻辑/全局 Forget 完成仍由拥有完整策略/屏障契约的权威负责。

操作线性化点是权威围栏安装决策，而非第一次本地删除。在该逻辑操作线性化之前，协调器必须先建立持久化、权威的全局接纳拒绝状态。`primary_sqlite`（包括 D1.b）、`fts5`、`vector_index`、`event_store` 和 `external_carrier` 中每一条受保护读取、写入、搜索和发布路径，都必须在返回结果或提交/发布副作用之前，于最终可见性边界检查同一个权威屏障；仅在接纳时检查是不充分的。所有五个参与者本地可见性/恢复门安装期间，全局屏障必须持续有效。只有五份持久化参与者回执及所需的独立 Witness 证据均已验证后，才可释放屏障或在恢复后重新开放接纳。若任一参与者未确认门控关闭，协调器必须进入 `DEGRADED_FENCED`，使用同一操作身份进行有界重试，随后要求操作员介入；超时、部分确认或结果未知时绝不得释放全局屏障。该决策生效后，所有受影响域立即拒绝受保护读取和发布，包括陈旧缓存/索引结果。物理清除可以在可见性已封锁后继续幂等执行；清除延迟绝不能重新开放可见性。

持久化协调器决策之前，只有在能证明权威围栏决策未提交，且每个已准备参与者均已持久化回滚或仍被围栏保护等待解析时，才可中止。提交决策之后只能向前完成。参与者不得自行选择提交或中止。

## 5. 五阶段 RESTORE_FENCED 协议

### 5.1 状态与阶段含义

协调器状态必须持久化且单调：

`IDLE → RESTORE_FENCED → PHASE_1_FENCE_SNAPSHOT → PHASE_2_STAGE_VALIDATE → PHASE_3_RECONCILE → PHASE_4_COMMIT_PREPARED → PHASE_5_ACTIVATE → READY`

任何不可恢复的完整性错误、权威回退或 Witness 回滚信号都会进入 `ABORTED_ROLLBACK_DETECTED`。参与者不确定或可用性故障进入 `DEGRADED_FENCED`。两种状态都拒绝受保护访问。Forget 与 `RESTORE_FENCED` 共用一个权威全局接纳屏障：两种逻辑操作线性化前，拒绝状态必须先持久化；五域所有受保护读取、写入、搜索和发布路径必须在最终可见性/提交边界检查该状态；五个参与者本地门均持久化安装前，该屏障必须持续关闭。只有五份持久化参与者回执、所需独立 Witness 证据和适用的持久化完成决策均已读回验证后，才可释放全局屏障。若任一参与者未确认门控关闭，协调器必须进入 `DEGRADED_FENCED`，以相同身份进行有界重试，随后要求操作员介入；超时、部分确认或结果未知绝不得释放或弱化全局屏障。`DEGRADED_FENCED` 只能依据同一 RestoreId 的持久化证据，并在严格更新的协调器 epoch 下恢复；不得重置参与者或 Witness epoch。`ABORTED_ROLLBACK_DETECTED` 对该 RestoreId 是终态，只有经独立权威/Witness 审查后建立新的操作授权谱系才能恢复。

| 阶段 | 进入前提 | 必须执行的动作 | 退出条件 |
|---|---|---|---|
| 1. 围栏与快照 | 已认证 RestoreRequest；五个注册有效；Witness 可达且验证成功；不存在冲突的活动 RestoreId | 持久化 `RESTORE_FENCED`；关闭五域读写门；捕获精确源快照 ID、权威 watermark、参与者 high-water 和先前 Witness tuple；密封阶段 1 摘要 | 五个门均持久化关闭；完整快照清单及匹配 Witness seal 已读回 |
| 2. 暂存与验证 | 阶段 1 回执完整；所有门保持关闭；快照清单摘要匹配 Witness | 私有暂存各域恢复映像；验证 schema/完整性、参与者身份、租户范围、跨域引用、事件权威投影、Context lineage、FTS/Vector 派生来源和 watermark 上界 | 五个暂存回执绑定相同 RestoreId/快照摘要；无暂存内容可见；Witness 验证阶段 2 状态摘要 |
| 3. 权威协调 | 阶段 2 完成；当前权威源可达；所有门保持关闭 | 重放权威 Forget fence 和 target projection；协调 producer/dependency barrier、当前 permission/revocation epoch 与 canonical watermark；从合格来源重建 FTS/Vector 投影；验证 Context head/pinned truth；拒绝任何 fence 后派生物 | 每域证明 applied high-water 不低于所需权威值，无账本缺口/未知结果，五份协调回执摘要一致 |
| 4. 提交准备 | 阶段 3 完成；五组回执已验证；Witness tuple 单调；协调器未过期 | 持久化唯一协调器 COMMIT 决策；在独立 Witness 密封 commit-intent tuple；门仍关闭时向参与者发出幂等 commit-prepared 命令 | 持久化协调器决策、Witness seal 和五份 commit-prepared 回执均读回，并绑定相同 RestoreId、协调器 epoch 和状态摘要 |
| 5. 激活与释放 | 阶段 4 完成；Witness 验证已提交 tuple；无回退/fork；五域均可激活 | 激活每个参与者的精确暂存映像；持久化激活回执；只有五域激活均持久化后才发布 READY 并释放围栏 | 五份激活回执和最终 READY 记录均持久化且通过 Witness 验证；门只接受已提交 epoch 和摘要 |

上述编号是规范性的五阶段协议。`RESTORE_FENCED` 是关闭门控的总状态，不是额外阶段。Forget、Restore、协调、激活和 carrier 清理中的所有多域锁获取都必须遵守唯一冻结顺序 `D4 -> D1 -> D2 -> D3 -> D5`；D1.b 仅作为 D1 的一部分获取。实现不得反向获取这些锁，也不得为 D1.b 引入独立锁级别。

### 5.2 状态转换矩阵

| 当前状态 | 事件/条件 | 下一状态 | 必需行为 |
|---|---|---|---|
| IDLE | 有效恢复请求接纳 | RESTORE_FENCED | 持久化 RestoreId，关闭冲突恢复的接纳 |
| RESTORE_FENCED | 五门关闭且快照捕获 | PHASE_1_FENCE_SNAPSHOT | 密封阶段 1 清单 |
| PHASE_1_FENCE_SNAPSHOT | 五域私有暂存验证通过 | PHASE_2_STAGE_VALIDATE | 保持围栏，记录阶段 2 回执 |
| PHASE_2_STAGE_VALIDATE | 权威协调完成 | PHASE_3_RECONCILE | 记录精确 applied watermark |
| PHASE_3_RECONCILE | 五份协调回执均已验证；权威 high-water 满足要求；协调器与 Witness 前提有效 | PHASE_4_COMMIT_PREPARED | 持久化 COMMIT 决策；禁止回滚决策 |
| PHASE_4_COMMIT_PREPARED | 持久化 `COMMIT` 决策已写入；Witness commit-intent seal 已验证；五份 `commit_prepared_restore` 回执均已读回 | PHASE_5_ACTIVATE | 仅向前完成；保留全部门控 |
| PHASE_5_ACTIVATE | 五份 `activate_restore` 回执均已持久化；最终 Witness 验证成功；持久化 `READY` 转换记录及其 Witness seal 已持久化并读回；仅在此之后才通过 `release_restore_gate` 或经验证的持久化 `READY` 观察协议释放五个恢复门 | READY | 仅在上述持久化顺序点之后暴露已提交的 RestoreId、协调器 epoch 和状态摘要 |
| 任一非终态阶段 | 瞬时参与者/Witness 故障或 ACK 未解析 | DEGRADED_FENCED | 保留全部门控并复用同一 RestoreId 恢复 |
| 任一阶段 | Witness 回滚、fork、签名无效、摘要不匹配或权威回退 | ABORTED_ROLLBACK_DETECTED | 隔离、拒绝读写、保留取证证据 |
| DEGRADED_FENCED | 在新协调器 epoch 下重新证明同一 RestoreId 的全部条件 | 精确中断阶段 | 幂等恢复，不得跳阶段 |
| 持久化 COMMIT 前的任一阶段 | 已证明安全中止且所有参与者确认隐藏/回滚 | IDLE 或保持 fenced 的恢复态 | 仅在有证明后清理暂存，保留原映像 |
| 阶段 4 或 5 且 COMMIT 已持久化 | 重启或 ACK 丢失 | 同阶段或 PHASE_5_ACTIVATE | 只能向前完成，绝不撤销已提交恢复 |
| READY | 接纳后续恢复 | RESTORE_FENCED | 替换活动映像前先关闭门 |

持久化 `READY` 转换记录及绑定该精确 READY 状态的 Witness seal，必须先完整持久化并成功读回，严格早于协调器释放任何接纳门、发送任何门释放命令，或向读者/写者暴露终态 `READY`。门释放是之后单独确认的动作；仅尝试写入 `READY` 记录或尚未确认的 Witness seal 均不充分。若在 READY 持久化与门释放之间崩溃，门必须保持关闭；恢复时仅在验证持久化记录和 seal 后幂等重试释放。

任何转换都不得跳阶段、降低 epoch、推断缺失回执或根据时间推断成功。超时只会改变认知为 unknown，不改变持久化决策。

### 5.3 崩溃边界与幂等恢复

在每个阶段进入/退出、参与者命令、Witness 命令、协调器决策写入和门释放处发生崩溃，都必须能够通过读取协调器记录、参与者回执和 Witness seal 恢复：

- 阶段首条持久化记录之前：使用同一 RestoreId 和令牌重做该阶段。
- 参与者已产生副作用但回执尚未到达协调器：使用原身份调用 `resolve_restore` 或 `resolve_forget`，不得创建新令牌。
- 协调器只收到部分回执：保持全部门关闭，协调缺失域并验证已收到回执。
- Witness seal 已写入但协调器未确认：验证精确 tuple；相同重试返回同一 seal。
- COMMIT 已持久化但部分参与者尚未激活：向前完成剩余参与者。不得恢复旧映像或记录 ABORT。
- 五域已激活但 READY 尚未发布：验证所有回执并幂等发布 READY；READY 持久化前门仍关闭。
- READY 已写入但部分门进程尚未观察到释放：门验证已提交协调器 epoch/摘要并收敛；拒绝过期释放消息。

协调器必须使用短本地事务和持久化 intent/receipt 记录。不得在远程参与者或 Witness 调用期间持有 SQLite 写事务/写锁。参与者必须在自己的持久化边界内原子地持久化本地 intent/projection/receipt，或使用等价的可恢复 prepare/commit 协议。

### 5.4 Fail-closed 语义

`DEGRADED_FENCED` 是可用性状态，不是弱化一致性的模式。权威全局接纳屏障必须持续持久化关闭，并拒绝受影响租户范围内的受保护读取、写入、搜索、重建、导出和发布。五域每条受保护路径都必须在返回、提交或发布前，于最终可见性边界检查该权威屏障。只有协调器读回持久化参与者回执后，才可确认门控已关闭。缺少确认时，协调器必须使用相同操作身份进行有界重试，随后要求操作员介入；绝不得因超时推断门控已关闭或释放全局屏障。只有五份持久化参与者回执和所需 Witness 证据均验证后，才可释放/恢复；对于恢复操作，还必须先持久化 `READY` 并取得五个门释放确认（或等价且已验证的持久化 `READY` 观察）。只有在隔离明确、持久化、独立验证且阻止跨范围泄漏时，不受影响的范围才可继续服务。

`ABORTED_ROLLBACK_DETECTED` 表示候选状态比独立密封的 Witness/权威 high-water 更旧、发生 fork、未认证或不一致。不得自动重试、选择本地备份、比较时钟或由操作员绕过释放。恢复要求新的授权 RestoreId、经过验证的更新 Witness tuple 和书面取证处置。

## 6. 五域恢复门控要求

五个恢复参与者分别为 D1 `primary_sqlite`、D2 `fts5`、D3 `vector_index`、D4 `event_store` 和 D5 `external_carrier`。每个参与者都必须在最终可见性边界执行相同租户范围的 `RESTORE_FENCED` 屏障。门关闭、过期、状态未知或绑定不匹配时，必须拒绝受保护读取、写入、搜索、导出、快照、投递、重建和发布；仅在请求接纳时检查并不充分。阶段 5 激活条件和持久化门释放协议完成前，所有暂存内容必须保持私有，普通 API 不得寻址访问。每份暂存、协调、激活和释放回执都必须绑定相同的 `RestoreId`、协调器 epoch 和规范状态摘要。

### 6.1 D1 `primary_sqlite`，包括 D1.b `context_version_store`

D1 必须在暂存前关闭普通读写、查询、快照和导出可见路径。它必须验证候选 schema/完整性、租户身份、绑定发行方的权威记录、D fence generation 和 commit cursor、当前 permission/revocation epoch，以及精确源快照清单。主记录以及 D1.b context versions、heads、parent chains、canonical/forget cursors 和 pinned-truth references 必须私有暂存，并针对相同租户、权威 high-water 和状态摘要完成验证。低于任何独立验证的权威或 Witness high-water 的候选都必须拒绝。`context_version_store` 属于 D1.b：它是 D1 `primary_sqlite` 参与者内的逻辑子表面，不是第六个 DomainId、独立参与者、独立回执或锁等级。其读取、写入、恢复可见性、持久性和回执恢复均由 D1 覆盖。激活不得暴露部分复制、过期或未经验证的主库/context 映像。

### 6.2 D2 `fts5`

FTS5 是派生投影，不是权威。恢复期间，其搜索、读取、导出、快照和重建路径必须保持 fenced。候选索引必须私有暂存，并针对精确 D1 源快照、投影摘要和源行身份验证；或者只能从当前 Forget 与 permission reconciliation 已证明合格的行重建。被 Forget、过期、未授权或其他不合格的源行必须从导入和重建索引中排除。D2 激活回执匹配已提交的 `RestoreId`、协调器 epoch 和摘要，且全局 READY/释放条件满足之前，重建、重放和延迟任务不得发布或使任何行可见。

### 6.3 D3 `vector_index`

持久化的 `restore_gate_state` 必须门控 `begin_write`、`search`、直接向量读取、导出、快照、批量导入、watermark 推进、compaction、重建、删除和维护写入。只要门关闭、过期、状态未知，或绑定到其他 `RestoreId`、协调器 epoch 或摘要，`begin_write` 就必须在打开写事务前拒绝，`search` 必须在读取向量或返回命中前拒绝。候选映像必须私有暂存，并针对精确 D1 快照、embedding/document 身份、Forget 与 permission high-water，以及投影/watermark 边界完成校验。重建/导入只能包含合格源身份，不得复活已 Forget 或过期内容。D3 激活仅记录就绪状态，不得自行释放门；只有经过验证的全局 READY/释放协议才能启用可见性。

### 6.4 D4 `event_store`

事件 payload 读取、事件接纳、导出、快照、outbox 重放、投递和投影重建必须保持在关闭的门之后。候选事件/投影必须私有暂存，并验证租户/发行方绑定、事件身份/顺序、权威 Forget 投影与 target fences、D fence generation/cursor、permission epoch、reason digest 和跨域引用。`authoritative_forget_projections` 与 `authoritative_target_fences` 仍是统一参与者生命周期中必须验证的输入；旧记录不得覆盖或降低绑定发行方的投影。协调必须重放精确的当前权威投影，并拒绝缺口、结果未知和围栏后派生物。D4 激活及其持久化回执必须绑定共同的 `RestoreId`、协调器 epoch 和摘要；全局 READY 与门释放验证前，事件可见性/重放必须继续拒绝。

### 6.5 D5 `external_carrier`

D5 是外部 artifact、backup、snapshot、manifest、carrier reference 和存储对象的必需恢复参与者。阶段 1 继续前，它必须为受影响租户范围内所有 carrier read/fetch/download、export、restore/import、delivery 和 publication 路径持久化围栏。围栏必须在对象/引用的最终可见性边界检查，而不只是任务接纳时检查。现有 carrier 对象/引用不是权威，不能绕过全局屏障。候选 manifest、引用和对象必须在私有、不可寻址的隔离区暂存，并针对租户范围、精确源快照/manifest 摘要、对象/引用身份、当前权威/permission high-water、Forget 状态、expiry/retention 状态和共同恢复摘要完成验证。门关闭期间，任何暂存或既有 carrier artifact 都不得被读取、导出、投递或用作恢复来源。

阶段 3 期间，D5 必须将完整 carrier inventory 和 reference graph 与当前绑定发行方的 Forget fences、tombstones、权威状态及 expiry/retention 规则进行协调。已 Forget、过期、撤销、成为孤儿、陈旧或不一致的 artifact/reference 必须持续不可见，并以幂等方式抑制和执行物理清理，包括外部对象及所有可能使其重新可达的引用/manifest。清理必须可在崩溃后重试；不得将对象存在视为恢复有效性的证明，也不得从 backup、retry、replay 或延迟投递中重新创建已 Forget/过期 artifact。清理超时或结果不确定时，必须保持 unknown 和 fenced，直到持久化读回完成解析。

D5 必须持久化暂存、协调和激活回执，并绑定精确的 `RestoreId`、协调器 epoch、请求身份和规范摘要。超时、确认丢失或重启后，`resolve_restore`/回执读回应针对同一身份恢复原回执；不得根据对象存在推断成功、创建新身份或暴露 artifact。D5 激活仅记录精确已提交映像的就绪状态。只有在相同 `RestoreId`、协调器 epoch 和摘要下，持久化 COMMIT、五份激活回执、最终 Witness 验证，以及持久化 READY 记录和其 Witness seal 全部完成持久化并成功读回后，才能通过独立且幂等的 `release_restore_gate`（或等价且已验证的持久化 READY 观察）释放 carrier 读取/导出/恢复可见性。任何不匹配、回执缺失、artifact 过期或结果未知都必须使 D5 保持 fenced；任何本地激活或 carrier 侧确认都不得独立释放门控。
## 7. 独立 AntiRollbackWitness

### 7.1 故障域隔离与 tuple 规则

`AntiRollbackWitness` 是独立的恢复/围栏证据单调性权威。它不得仅存放于五个参与者域可一并回滚的数据库、备份、文件系统快照、卷、账户或云控制面中。Witness 信任根、凭据、持久化单调状态必须分别管理并可独立恢复。

对于每个租户范围及精确 D 权威围栏命名空间，Witness 存储经过认证的单调 tuple：

`(tenant_scope, witness_epoch, fence_scope_key, fence_generation, state_digest)`，其中 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`。

两个无符号数值计数器具有明确分离、不得混用的单调性范围：`witness_epoch` 是 Witness 自身 `tenant_scope` 账本域内的严格单调计数器（独立于 D 的围栏代次）；`fence_generation` 则是严格限定于精确 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 的单调计数器（与 `five-domain-physical-consistency-and-lock-order.md` / #3178 对齐）。新接受的 tuple 在 `tenant_scope` 内必须具有严格更大的 `witness_epoch`，且其 `fence_generation` 必须大于或等于 Witness 针对同一精确 `fence_scope_key` 最后接受的 `fence_generation`。同一租户内其他分区或无关 `ForgetTargetScopeDigest` 已记录的更高 `fence_generation`，绝不得导致当前 `fence_scope_key` 上合法的较低 `fence_generation` 被误判为回滚而拒绝。相同 `(witness_epoch, fence_scope_key, fence_generation)` 只有在摘要和操作身份完全相同、属于精确幂等重放时才接受。`tenant_scope` 内较低 `witness_epoch`、同一 `fence_scope_key` 内较低 `fence_generation`、相同 tuple 但摘要改变、分叉、nonce 重复但 payload 改变或认证无效，均属于回滚/重放/fork 证据，必须 fail-closed。`seal`、`verify` 与崩溃恢复读回必须使用完全一致的 `(tenant_scope, fence_scope_key)` 命名空间分离键。

摘要是具有域分离的哈希，覆盖规范租户范围、操作类型和 ID、RestoreId、协调器 epoch、D1–D5 五个必需 DomainId 及其回执摘要、源快照清单、权威 high-water、围栏代次、权限 epoch、阶段、先前 Witness tuple 和规范状态根。每个 Witness `seal` 与 `verify` proof 除上述字段外，还必须以密码学方式绑定精确 tuple：`(d_authority_ledger_id, namespace_or_partition_id, forget_target_scope_digest, d_checkpoint_id, d_checkpoint_digest, witness_profile_id)` 及 `fence_scope_key`。其中 `d_authority_ledger_id` 标识 D 权威账本；`namespace_or_partition_id` 标识精确命名空间/分区；`forget_target_scope_digest` 标识绑定到 `fence_scope_key` 的规范目标 Scope；`d_checkpoint_id` 与 `d_checkpoint_digest` 标识精确且经过认证的 D checkpoint；`witness_profile_id` 标识 LocalHardwareWitness 或 CloudExternalWitness 信任配置。该 tuple 的规范编码必须纳入 proof 签名/MAC，并针对独立获取的 `tenant_scope`（`witness_epoch`）与精确 `fence_scope_key`（`fence_generation`）当前 Witness high-water 分别验证。即使替代 proof 的签名/MAC 本身有效，跨账本、跨分区、跨目标 Scope、跨 checkpoint、摘要变更或跨 profile 替换仍必须拒绝。不得从参与者数据库复制 tuple 并冒充 Witness 响应。

### 7.2 抽象 Port

概念接口：

```rust
trait AntiRollbackWitness: Send + Sync {
    fn seal(&self, request: &WitnessSealRequest)
        -> Result<WitnessSeal, WitnessError>;
    fn verify(&self, proof: &WitnessProof)
        -> Result<VerifiedWitnessTuple, WitnessError>;
}
```

`seal` 认证调用者身份，在 `tenant_scope` 内强制 `witness_epoch` 严格单调，并严格在精确 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 内强制 `fence_generation` 单调（绝不跨无关分区或跨目标 Scope 比较 `fence_generation`），持久化推进 `witness_epoch` 与按 `fence_scope_key` 索引的 high-water，并返回绑定精确 tuple `(d_authority_ledger_id, namespace_or_partition_id, forget_target_scope_digest, d_checkpoint_id, d_checkpoint_digest, witness_profile_id)` 和摘要的认证证明。`verify` 与崩溃恢复读回必须使用完全一致的 `(tenant_scope, fence_scope_key)` 命名空间键，针对 Witness 独立获取的当前 high-water 验证签名/MAC、信任根身份、`tenant_scope`、`fence_scope_key`、nonce、`witness_epoch`、`fence_generation`、摘要及 tuple 的每个成员。只有完整请求身份和 tuple/摘要均相同才允许幂等；任何不匹配都是硬性验证失败。Witness API 不得支持递减、重置、从备份恢复或由调用方选择较低 epoch。

Witness proof 必须使用规范字节进行签名或 MAC，并包含算法/密钥 ID 和密钥版本。密钥轮换必须单调，且对所有未过期证明保留验证能力。秘密密钥不得进入参与者回执、日志或诊断信息。

### 7.3 LocalHardwareWitness 配置

本地配置使用具有单调计数器语义和认证策略的 TPM 2.0 NV index，或等价的隔离硬件保护单调介质。NV counter 增量是持久化线性化点。TPM endorsement/attestation 身份及策略将 Witness 绑定到指定机器/租户范围；在支持时，密封密钥不可导出。

OS Keychain 或 Secure Enclave 只有在与硬件保护单调计数器或等价防回滚原语配合时，才可保存 Witness 签名密钥。普通文件、软件 Keychain 数据库、软件加密磁盘映像或与恢复数据库并置的计数器都不是独立 Witness。若硬件单调状态不可用、被重置、清除、替换或无法证明 attestation，则该配置不可用，所有相关范围保持 fenced。迁移到替代设备必须通过独立认证的交接证明严格更新的 tuple；复制密钥文件不构成迁移。

任何无法实时连接 CloudExternalWitness 的时段，都必须签发明确且经过认证的离线同步 lease，并受已配置的正有限值 `max_offline_witness_sync_lease_ms` 限制。Lease 绑定精确账本/命名空间/checkpoint/profile tuple、设备 attestation 身份及最后一次持久化确认的 Witness high-water；不得使用协调器墙上时钟续租或延长。用于测量 lease 时长的本地单调时钟必须不可回滚，并在挂起/恢复及重启后保持连续，且连续性可由硬件保护的单调来源验证。若 lease 过期、其上限缺失/无效，或重启后无法验证单调时钟连续性，离线协调必须 fail-closed：受影响范围保持 `DEGRADED_FENCED`/`QUARANTINED`，拒绝受保护读取、写入、发布、恢复激活和 carrier 投递，并要求先在线完成 Witness reconciliation 才能释放。禁止回退到墙上时钟或重置 lease。

### 7.4 CloudExternalWitness 配置

云端配置使用外部 KMS/HSM 签名权威，并配合具备崩溃故障容错能力的共识 quorum ledger 或等价的共识型 append-only 单调记录。其控制面、凭据、密钥材料和 quorum 持久化必须独立于五个恢复参与者及其备份。单一最终一致对象存储不满足要求。

Quorum 契约为规范性要求：

- 共识成员由 `N = 2f + 1` 个投票成员组成，且最少 `N >= 3`；允许不可用成员预算为 `f = floor((N - 1) / 2)`。超过 `f` 个成员不可用或无法建立 quorum 时，账本必须 Fail-Closed。
- 每个配置都必须具有显式、单调递增的 `membership_epoch` 和显式 quorum 成员集合。每次 seal、验证读取、lease 和配置变更记录都必须绑定该 epoch 与集合；来自其他或过期成员 epoch 的响应无效。
- 读 quorum 和写 quorum 必须满足严格交集 `Q_r + Q_w > N`，且写 quorum 必须是严格多数 `Q_w > N/2`。成功读取必须与每个已完成写 quorum 相交；只有写 quorum 已持久化提交后，seal 才可确认。
- Leader 替换必须推进单调 term/epoch fencing token。每个 proposal、seal 和 commit 都必须携带该 token；成员必须拒绝过期 leader token。更高 token 被接受后，被替换 leader 不得再提交或确认 seal。
- 成员变更必须保留完整单调历史并防止 split-brain 配置。重配置必须使用旧/新成员及 quorum 的 joint consensus，或逐个单服务器重配置协议；该协议须保持 quorum 交集，并在新配置成为权威前转移和验证完整已提交历史。`membership_epoch` 必须单调递增；任何重配置不得重置、截断或分叉 Witness 历史。
- 读/写 quorum 丢失、成员关系不确定、term/epoch token 过期或历史未验证时，必须拒绝 seal/activation，并使所有受影响范围保持 `DEGRADED_FENCED`；不得使用本地缓存或单成员回退授权激活。

规范时间边界：

- `max_offline_witness_sync_lease_ms` 必须是显式配置的正有限整数离线 Witness 同步租期上限；缺失、零、负数、格式错误或无界值都会禁用离线操作并 fail-closed。每个签发的 lease 从其经过认证的单调起点算起，不得晚于该配置上限到期。
- 用于计算 lease 时长的单调时钟必须不可回滚，并在重启后保持连续；若重启后无法 attestation 证明连续性，则 lease 不可验证，任何受保护操作或激活前都必须在线完成 Witness reconciliation。
- Witness RPC deadline 最长 5 秒；超时属于 `WITNESS_UNAVAILABLE`，不是 seal 成功或拒绝。
- Lease 最长 30 秒，并须在剩余有效期降至“最大时钟偏差上限的 2 倍加一个 RPC deadline”之前续租。
- 协调器与 Witness 之间允许的最大时钟偏差为 2 秒。若测量或 attestation 偏差超过此上限，Lease 失效，相关范围保持 fenced。
- Lease 过期由 Witness 权威单调/共识时间判定，不由协调器墙上时钟判定。协调器时间仅供参考。
- 网络分区、quorum 丢失、Lease 过期、seal 响应不明确或读后写验证失败，均禁止激活。网络恢复后协调器使用同一 seal 身份和摘要重试。

Lease 仅授予在当前 Witness epoch 提交操作的临时权力。它不能授权较低 epoch、绕过更新 seal，或使已提交决策超出其 Witness proof 有效范围。

### 7.5 Witness 攻击处理

- **备份回滚攻击**：恢复一份内部数据库和本地 anchor 彼此一致、但较旧且有效认证的主库快照。独立 Witness 报告针对 `tenant_scope` 更高的 `witness_epoch` 或针对同一 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 更高的 `fence_generation`；阶段 1/2 拒绝候选并进入 `ABORTED_ROLLBACK_DETECTED`。
- **Witness 重放/fork 攻击**：重放旧签名 tuple，或为同一 `tenant_scope`/`witness_epoch`/`fence_scope_key`/`fence_generation` 提供两个不同摘要。仅签名有效并不足够；当前 high-water 和精确摘要比较必须拒绝过期/分叉证明。
- **Witness 不可达**：阶段 4/5 期间断开云 Witness 网络。协调器进入 `DEGRADED_FENCED`，保持五门关闭，并在 Witness 验证恢复后使用同一 RestoreId 继续。
- **本地 Witness 重置**：TPM NV 清除或硬件身份丢失会使配置失效；协调器不得从恢复数据库初始化替代计数器。

## 8. 跨域并发与权威不变量

1. 围栏安装必须与 producer registration 和最终发布串行化。只能有一个顺序获胜：工作被纳入围栏前 barrier，或在围栏后被拒绝/隔离。
2. 五个参与者消费相同的发行方围栏代次和目标摘要。参与者本地 cursor、commit sequence、watermark 或 permission epoch 不得替代其他命名空间的值。
3. 读取、写入、搜索、重建、快照和发布都必须在最终受保护边界检查门控，而不只是接纳时检查。
4. 恢复快照是数据，不是权威。当前发行方投影和 Witness high-water 优先于快照内容。
5. 每次 retry、replay、DLQ requeue 和 rebuild 均保留原操作/lineage 身份，并重新检查当前 fence 和 permission。
6. 任何必需参与者缺失、未知、过期或未验证时，不得报告跨域操作成功。
7. 物理清除、FTS/Vector 重建和 Context 压缩都是逻辑 fence 的幂等投影，不得反转它。
8. 协调器 failover 必须使用严格更新的 CoordinatorEpoch，并在发出命令前解析既有持久化决策。
9. 未知提交结果保持隐藏。超时、回执缺失、ACK 缺失或时钟推断均不得将 unknown 转换为 abort 或 commit。
10. 所有参与者和 Witness 记录均限定租户范围；租户身份不匹配属于完整性错误。

## 9. E2E 一致性与五阶段崩溃注入矩阵

以下均为未来必须执行的测试，不是已执行证据。每项测试记录请求摘要、RestoreId/ForgetOperationId、租户范围、协调器 epoch、五个参与者回执、Witness proof、门控观察和持久化读回结果。

### 9.1 Forget E2E 向量

| ID | 注入/动作 | 必需结果 |
|---|---|---|
| F-01 | Forget 目标覆盖五个顶层域：Primary SQLite（D1，包含 D1.b Context Version Store）、FTS5（D2）、VectorIndex（D3）、Event Store（D4）和 External Carrier（D5） | 五个顶层域均准备并提交同一发行方 fence；D1.b 由 D1 参与者覆盖，不得遗漏 D5 或其他域 |
| F-02 | 每个参与者 prepare 后、协调器 commit 前分别崩溃 | 五域保持 fenced 或解析为已证明的 abort；同一令牌恢复 |
| F-03 | 参与者 commit 已持久化但 ACK 丢失 | 解析同一身份并返回原回执；无重复逻辑副作用 |
| F-04 | 同一令牌和摘要提交两次 | 回执及终态相同 |
| F-05 | 同一令牌配不同目标摘要 | `IDEMPOTENCY_CONFLICT`；不改变可见性 |
| F-06 | producer registration/最终发布与 fence 安装竞争 | 只有一个串行顺序获胜；不得出现 fence 后可见派生物 |
| F-07 | 参与者缺失、重复或报告过期代次 | 拒绝接纳或保持 fenced；绝不部分成功 |
| F-08 | retry、DLQ replay 或迟到结果引用已 Forget lineage | 拒绝/隔离；禁止派生物发布 |

### 9.2 五阶段崩溃注入向量

| ID | 崩溃切点 | 恢复断言 |
|---|---|---|
| R-01 | 阶段 1 intent 写入前 | 使用相同 RestoreId 重做阶段 1 |
| R-02 | 阶段 1 intent 后、五门全部关闭前 | 关闭剩余门；不得受保护访问 |
| R-03 | 阶段 1 回执后、Witness 确认前 | 验证精确 seal 或重试同一 seal；门保持关闭 |
| R-04 | 阶段 2 暂存期间，一个域未完成 | 幂等丢弃/复用私有暂存；暂存不可见 |
| R-05 | 阶段 2 暂存回执后、协调器记录前 | 解析同一参与者身份和摘要 |
| R-06 | 阶段 3 权威重放期间，部分投影已应用 | 幂等重放精确发行方投影；拒绝回退 |
| R-07 | 阶段 3 协调回执后、阶段 4 前 | 验证全部 high-water，仅恢复阶段 4 |
| R-08 | 阶段 4 Witness seal 后、协调器 commit-prepared 记录前 | 验证精确 Witness tuple；禁止更低或冲突 seal |
| R-09 | 持久化 COMMIT 后、任何激活前 | 向前完成；禁止 abort |
| R-10 | 一至四个域已激活后崩溃 | 第五域激活及 READY 记录前，所有门保持关闭 |
| R-11 | 五域激活后、READY 写入前 | 读回回执/Witness 并幂等发布 READY |
| R-12 | READY 写入后、所有门进程观察释放前 | 拒绝过期 release；门仅收敛到已提交摘要 |

### 9.3 域级负向向量

| ID | 域/操作 | 必需拒绝行为 |
|---|---|---|
| D-01 | `restore_gate_state` 关闭时 VectorIndex `begin_write` | 在开启写事务前拒绝 |
| D-02 | `restore_gate_state` 关闭时 VectorIndex `search` | 在读取向量或输出命中前拒绝 |
| D-03 | fenced 状态下 VectorIndex rebuild/import/compaction | 拒绝或保持私有；不得推进 watermark |
| D-04 | 恢复期间 Context Version Store `commit_version` | 提交前拒绝 |
| D-05 | 恢复期间 Context Version Store `load_version` 和 `load_latest_head` | 拒绝受保护读取 |
| D-06 | Context Version Store 旧 `context_forget_fences` 与统一投影冲突 | 统一发行方投影获胜；旧状态不得降低 fence |
| D-07 | Event Store 恢复缺少必需 projection 或 issuer 未绑定 | 验证失败；不得推断空状态安全 |
| D-08 | FTS5 从含被 Forget 源行的快照重建 | 排除被 Forget 行；READY 前保持搜索 fenced |
| D-09 | 主 SQLite 候选低于 Witness fence/permission high-water | 拒绝候选并记录回滚检测 |
| D-10 | `restore_gate_state` 关闭、过期或低于 Witness/Forget high-water 时读取、导出、交付或激活 External Carrier（D5）暂存工件 | 在载体读取、导出、交付或激活前拒绝；绝不暴露旧的或已 Forget 的外部载体工件 |

### 9.4 Witness 负向向量

| ID | 攻击 | 必需结果 |
|---|---|---|
| W-01 | 用较旧但有效认证的数据库及本地 anchor 替换当前备份 | 外部/硬件 Witness high-water 检测回退；进入 `ABORTED_ROLLBACK_DETECTED` |
| W-02 | 新 tuple seal 后重放旧签名 Witness proof | verify 对比当前 high-water；拒绝重放 |
| W-03 | 同一租户/epoch/代次出现不同状态摘要 fork | 拒绝并检测回滚/fork；保持门关闭 |
| W-04 | seal 时中断云 Witness 网络 | 进入 `DEGRADED_FENCED`；重试同一 seal 身份 |
| W-05 | 超过 2 秒时钟偏差上限或 Lease 过期 | 拒绝 Lease；禁止激活 |
| W-06 | 清除/重置 TPM NV index 或失去硬件 attestation 身份 | Witness 不可用；不得从备份初始化 |
| W-07 | 旧 proof 使用期间轮换 Witness key | 使用保留的 key version 验证；拒绝未知或已撤销信任根 |
| W-08 | 在 Forget 或任一 `RESTORE_FENCED` 阶段中，新 epoch 已持久化接受后仍提交旧 `CoordinatorEpoch` | 以 `STALE_COORDINATOR` 拒绝；不得修改参与者、发布 READY 或释放门；所有受影响门保持关闭 |
| W-09 | 替换为来自其他 `d_authority_ledger_id`、`namespace_or_partition_id`、`forget_target_scope_digest`、`d_checkpoint_id`/digest 或 `witness_profile_id` 的有效签名 Witness proof | 作为 tuple 绑定不匹配拒绝；不得接受跨账本、跨分区、跨目标 Scope、跨 checkpoint 或跨 profile 替换 |
| W-10 | `LocalHardwareWitness` 在 NV 单调计数器递增后、持久化 ACK 返回前崩溃 | 将结果视为 unknown；读回硬件计数器和精确 seal tuple，并用同一幂等身份解析；绝不递减/重新初始化计数器，也不得从写入尝试推断 ACK；验证前保持 fenced |
| W-11 | 离线同步 lease 达到 `max_offline_witness_sync_lease_ms`，或重启后无法验证单调时钟连续性 | 拒绝离线协调及所有受影响的受保护操作/激活；保持 `DEGRADED_FENCED`/`QUARANTINED`，直到在线 Witness reconciliation 成功 |
| W-12 | 同一租户内跨分区/跨目标 Scope 乱序 `fence_generation`：Partition A / Scope X 密封 `fence_generation = 20`，随后 Partition B / Scope Y 携带严格更大的 `witness_epoch` 合法密封 `fence_generation = 4`；接着尝试在 Partition A / Scope X 密封 `19` 或在 Partition B / Scope Y 密封 `3` | Partition B / Scope Y（`fence_generation = 4`）必须被接受且零误报回滚，因为 `fence_generation` 单调性严格按精确 `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` 键控；随后的代次回退（A/X 的 `19` 或 B/Y 的 `3`）必须作为回滚 fail-closed 拒绝 |

只有当每个必需域和阶段均有持久化证据，且每个负向向量都证明在受保护可见性之前被拒绝时，一致性执行才通过。测试计划或模拟内存回执不属于生产一致性证据。

## 10. 可观测性与证据

协调器生成结构化、租户脱敏记录，包含操作/恢复身份、DomainId、阶段、协调器 epoch、围栏代次、参与者处置、回执摘要、Witness epoch、状态摘要、转换结果和有界错误代码。日志不得包含原始 payload、密钥、Witness 凭据、私有签名材料或敏感目标内容。

每条操作谱系的证据只追加。回执仅能被引用先前回执摘要且保留历史的后续回执取代。指标应区分参与者不可用、Witness 不可用、完整性失败、权威过期、未知结果、degraded-fenced 持续时间和回滚检测。运维面板不得将低错误率或超时经过解释为开放门控的许可。

## 11. 与相邻架构工作的关系

本契约为补充关系，不替代相邻权威：

- **#3064** 提供独立 Witness 差距映射与恢复验收矩阵背景；本契约定义 Witness Port、配置及集成五域协议。
- **#3094** 负责更广泛的 Forget barrier/状态机收敛；本契约规定其消费的存储参与者和恢复协调边界。
- **#3096** 负责 SQLiteDurabilityProfile-V1 与跨分区快照约束；本契约将这些物理持久化约束应用于五域暂存和激活。
- **#3114** 负责跨层并发 Forget/Read/Replay 竞争规则；本契约明确存储侧门控与参与者回执。
- **#3118** 负责 SQLiteDurabilityProfile-V1 规范细节；本契约不重新定义事务或 WAL 保证。
- **#3132** 是相关协调/一致性依赖；本契约提供存储侧参与者和崩溃注入向量，不声称拥有其领域语义。

若相邻 Owner 契约定义更严格的权威或生命周期规则，该规则仍是其领域的权威。本文件不将逻辑 Forget、权限、producer barrier、事件接纳或 Context 语义所有权转移给 Storage。

## 12. 解冻后实施的 Rust 债务登记表

以下所有事项明确延迟至架构收敛获批且仓库正式解冻之后。它们是设计目标，不构成本阶段修改源代码的授权。

| 债务 ID | 解冻后目标 | 必需实施工作 |
|---|---|---|
| UFD-01 | `crates/memory-storage/` | 定义后端无关 `DomainId`、Forget/Restore request、receipt、resolution 和 error 类型；公开两个参与者 Port |
| UFD-02 | `crates/memory-storage-sqlite/src/restore_gate.rs` | 将现有恢复候选验证、认证 anchor 和暂存激活适配到后端无关 RestoreParticipant 及五阶段协议 |
| UFD-03 | `crates/memory-event-store-sqlite/src/authoritative_fence.rs` | 将 `AuthoritativeForgetFence`、`AuthorityRestoreGate`、`authoritative_forget_projections` 和 `authoritative_target_fences` 适配到协调器回执及统一阶段门控 |
| UFD-04 | `crates/memory-storage-sqlite/src/context_version_store.rs` | 用统一发行方绑定围栏投影取代独立 `context_forget_fences` 权威；门控 commit、load 和 head 解析 |
| UFD-05 | `crates/memory-storage-sqlite/src/vector_index.rs` | 持久化并在 `begin_write`、`search`、rebuild、import 和 watermark 修改前执行 `restore_gate_state` |
| UFD-06 | `crates/memory-storage-sqlite/src/` 下的主 SQLite/FTS5 适配模块 | 实现主库/FTS5 必需参与者注册、prepare/commit 回执、可见性抑制和恢复门 |
| UFD-07 | Event Store 与 Context Version Store 适配器组合层 | 为每个 DomainId 注册一个权威参与者，并接入单一协调器且不产生向上依赖 |
| UFD-08 | Storage 架构下的 Witness 适配模块 | 实现 LocalHardwareWitness 与 CloudExternalWitness 的单调 seal/verify、密钥轮换、Lease 和 attestation |
| UFD-09 | 后端无关 Storage 协调边界下的协调器模块 | 实现持久化协调器日志、五阶段转换验证、协调器 epoch、恢复及 fail-closed 状态 |
| UFD-10 | 五存储域 Rust 集成与故障测试模块 | 实现第 9 节全部向量、确定性崩溃钩子、重启/重放测试及持久化回执断言 |

依赖图必须持续满足仓库 crate layering 规则：基础层 `memory-storage` 定义 Port；具体适配器实现 Port；基础 crate 不得导入适配器；应用 crate 仅依赖其消费的后端无关能力。任何所需分层例外都必须在实现前单独评审并获准。

## 13. 验收标准与证据边界

架构验收要求：

1. 五个 DomainId 均注册且各自恰好一个 `required = 1` 参与者；
2. 两个参与者 Port 均定义在 `memory-storage` 抽象边界；
3. 五个恢复门及五阶段转换/退出条件均有规范定义；
4. 幂等、错误、崩溃恢复和 fail-closed 规则确定；
5. 独立 LocalHardwareWitness 与 CloudExternalWitness 配置具备有界故障策略；
6. Forget、五阶段崩溃注入、域级负向和 Witness 攻击向量完整；
7. 双语镜像的源 blob 指针与规范根文件匹配；
8. 所有实现工作登记于第 12 节，并延迟至正式解冻。

文档检查通过仅证明文档结构、双语配对、源指针完整性和 Markdown 链接完整性。它不证明 Rust 实现、物理删除、硬件 attestation、云 quorum 行为、崩溃安全或生产环境一致性。
