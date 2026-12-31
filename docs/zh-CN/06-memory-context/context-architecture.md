---
document_metadata:
  domain: memory-context
  role: normative-standard
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: USER-PRINCIPAL-DELEGATED
      decision_date: "2026-12-03"
      approved_version:
        scheme: content-hash
        value: "02c47470f4073da93302b0b5d39d039a21afa4219d82e669e48ea0e9708ac9d2"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - 14-ai-development/governance-register/GOV-REAPPROVAL-2026-12-03-memory-compiler-context-reapproval.md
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/context-architecture.md"
    en: "docs/en/06-memory-context/context-architecture.md"
    zh-CN: null
---

# 记忆上下文架构

**状态：** DECIDED 边界；CANDIDATE 内部模型；OPEN 跨模块线协议细节  
**负责人：** Session G — 记忆上下文管理器  
**基线：** A/B/C 与 Phase-1 集成评审，2026-11-16

需求 ID `CA-01`..`CA-02` 是本文档中 2 处 MUST 出现位置的稳定引用。它们仅作为标签；规范性文本保持不变。其他文档 SHOULD 引用 `CA-nn`，而不是章节编号，因为章节编号会发生变化。

## 1. 目的与权威性

记忆上下文（Memory Context）是由 Brain 所拥有、具有作用域和版本控制的工作视图，其中包含为特定 Agent 执行上下文选定的规范记忆（Canonical Memory）资产。它是一个受管理的记忆区域，不是提示词，不是完整的记忆存储（Memory Store），也不是 Agent 的私有工作状态。

Brain 对上下文成员关系、排序、资格判定、过期、预算策略和版本历史拥有权威性。Adapter 仅对其在特定推理边界实际物化的内容及其能够证明的证据拥有权威性。Agent 对推理、规划、动作选择、工具执行和安全策略仍拥有权威性。

## 2. 三层架构

| 层 | 权威主体 | 内容 | 变更方式 |
|---|---|---|---|
| 规范记忆 | Brain 规范域（D） | 不可变的 Memory 版本、Claims、Entities、Relations、Evidence/Provenance、生命周期和权限元数据 | 仅允许受治理的规范操作 |
| 记忆上下文 | Brain 上下文管理器（G） | 引用已授权规范版本或受治理呈现形式的作用域条目；排序、激活理由、有效性、预算和版本历史 | 由 G 所有的 Change Sets |
| 已应用上下文 | 由 G/H 协调的 Adapter 证明 | 在特定推理边界安装到受管理区域中的交付内容及目标 Context Version，并附带覆盖范围/证据 | Adapter 执行应用；Brain 记录证明 |

上下文条目（Context Entry）是引用/呈现形式，而不是第二个规范权威来源。物化内容是一个有界投影。其哈希和来源引用用于支持审计；它们不会授予解引用规范来源的权限。

## 3. 上下文身份与作用域

上下文绑定到已解析的、不可变的身份引用：
- 租户/用户或所属主体作用域；
- 适用时的项目/工作区作用域；
- agent_id 和 agent_instance_id；
- 适用时的 session_id 和 task_id；
- 只要任何选定记忆或任务语义依赖某个世界、存档、模拟环境、租户或工作区，就必须提供 environment_id；
- 已解析的 Scope 引用、授权/策略 epoch，以及 Context 用途/配置档案。

对于依赖环境的上下文，环境身份是强制要求。环境身份缺失、存在歧义或被重复使用时，必须采取失败关闭策略。新任务不会静默继承其他任务的 Context；继承必须经过明确授权。

通用 Scope 和主体绑定模式归 B/I/H 所有。G 存储已解析的不透明引用，并在读取、规划、变更、交付、重放和协调时重新检查授权。Agent 提供的 Scope 声明只是提示，绝不是权威依据。

## 4. 优先级层级

| 层级 | 含义 | 纳入规则 |
|---|---|---|
| P0 Core Context | 稳定、高重要性的任务/环境事实、身份锚点和不变量 | 已授权、当前有效且有强证据支持的条目；绝不包含 Agent 策略或系统指令 |
| P1 Task Context | 与任务直接相关的记忆、活动实体、近期结果和任务状态 | 具有较高语义/时间相关性且证据充分 |
| P2 Extended Context | 有用的关系、历史、备选方案、冲突和更广泛的实体覆盖 | 当覆盖收益足以证明成本合理时纳入 |
| P3 Deferred Context | 符合条件但当前被省略/成本过高/优先级较低的引用 | 延后处理的引用，不在当前区域中物化 |

层级表示优先级，而不是信任等级或指令权威。P0 不能凌驾于授权、撤回、过期或 Agent 策略之上。

## 5. 逻辑组件

- **上下文规划器（Context Planner）：** 将已授权的任务/遥测信息和 Runtime 建议转化为具有覆盖要求的目标候选计划。
- **记忆激活器协作（Memory Activator collaboration）：** G 消费激活候选项/理由；F 负责运行时观察（通过其命名子组件 `Memory Observer`，D-9 / `#1181`）、检索、激活排序、完整性和不确定性。瞬时交互期观察信号留在 F/G 内，绝不铸造规范 ID、提交 Canonical Memory 或修改 `ContextVersion`（`observer_emits_no_canonical_write`）。G 重新验证候选项，并可以延后处理或请求更多内容。
- **上下文编辑器（Context Editor）：** 验证并暂存语义变更。
- **版本管理器/提交器（Versioning/Committer）：** 序列化 Change Sets，检查 Base Version，强制执行幂等性，并创建不可变版本和增量。
- **上下文协调器（Context Reconciler）：** 检测来源/策略/交付漂移，并创建补偿性变更或阻止使用。
- **预算管理器（Budget Manager）：** 估算 token/字节/数量和延迟成本，并评估覆盖范围与压缩效果。
- **交付协调器（Delivery Coordinator）：** 生成 Snapshot/Delta 交付意图并协调 H 的确认；它不实现 BMCP 传输。

这些是初始模块化单体中的逻辑模块，并非强制要求的服务或 Rust crate。

## 6. 安全不变量

1. Context 携带结构化记忆数据，并包含来源引用、溯源信息、信任度、认知/生命周期状态、有效性和分类。
2. 记忆绝不会变成 System/Developer 指令、用户输入、工具定义、工具授权或 Agent 安全策略。
3. 记忆中的动作建议属于描述性数据；它们绝不会导致 Brain 或 Adapter 执行动作。
4. 受保护的提示词区域位于受管理区域之外，且 G 不得修改。
5. 作用域过滤和权限检查必须先于候选项物化，并且在交付/应用之前再次执行。
6. Context Remove 只移除 Context 引用。Forget 是一项独立的受治理操作，用于使所有相关 Context 投影和交付路径失效。
7. 交付不等于应用；应用也不等于模型注意、理解、回忆或行为使用。

## 7. 独立状态机

### 上下文生命周期
Provisioning → Active ↔ Stale → ReconcileRequired → Active；终止状态为 Blocked、Expired 和 Closed。

- **Provisioning：** 正在建立作用域和初始快照。
- **Active：** 目标 Context 对已知修订和策略 epoch 有效。
- **Stale：** 某个来源、索引、策略或交付水位落后。
- **ReconcileRequired：** 存在具体触发条件/缺口，需要执行协调流程。
- **Blocked：** 权限、Forget、作用域或完整性问题阻止使用。
- **Expired：** Context TTL 已结束。
- **Closed：** 已明确结束；不能通过普通编辑重新激活。

### 上下文交付生命周期
`Prepared → Dispatched → Received → Accepted → Applied`（按 `context-versioning.md` §14.2 废止历史术语 `Delivered`）；其他终止/非终态：`Rejected`、`Expired`、`Superseded`、`Unknown`、`TerminalConflict`。这是针对每个 Delivery ID / Attempt ID 的生命周期，不决定 Context 生命周期。

### 上下文条目生命周期
Candidate → Active → Deferred、Expired、Invalidated 或 Removed。Invalidated 条目不能静默复活；有效的后继项必须使用新条目或明确替换。Removed 表示成员关系移除，而不是规范记忆删除。

任何单一状态字段都不得混淆这三个生命周期。

## 8. Forget 与撤销

发生 Forget/撤销时，G 首先安装一个以规范记忆身份和受影响 Scope 为键的拒绝墓碑；使所有 Context 中匹配的条目失效；阻止包含目标内容的待处理 Change Sets/Snapshots；使 Context 缓存失效；并要求 H 清除/隔离 Adapter 受管理区域。这个逻辑阻断必须先于物理清理。

按 Adapter/session 跟踪以下状态：pending、confirmed、failed 或 unknown。离线 Adapter 保持 unknown/pending 状态，并且在重新使用之前必须重新认证、重新解析 Scope、获取当前 Forget/撤销 epochs、丢弃过期本地状态、应用安全的替换 Snapshot/clear set，并提交证明。

confirmed 表示 Adapter 证明其受管理区域/缓存根据其声明的能力已不再暴露目标内容。它不能证明外部模型/提供方内部结构中的物理删除，也不能擦除先前推理已经处理过的 token。

## 9. 跨模块契约

| 合作方 | G 消费 | G 提供 |
|---|---|---|
| D — 规范 Brain | Memory ID/version、生命周期、认知状态、Entity/Relation/Claim 引用、Scope/Permission | 不执行规范变更；提供作用域化使用和失效引用 |
| E — 编译器 | 规范 Change Events、修订/撤回/Forget、溯源/证据引用 | Context 失效触发器/关联引用 |
| F — Runtime | 作用域化候选项、激活建议、完整性、不确定性、新鲜度/水位 | 覆盖配置档案以及已接受/延后/拒绝候选项的反馈 |
| H — BMCP/Adapter | 能力、交付回执、Applied 证明、session/request/boundary IDs | Snapshot、Delta、目标版本、撤销/清除请求 |
| I — 治理 | 授权/撤销、分类、Forget 策略 | Scope 使用情况、数据分类、清理目标和审计事件 |

## 10. 决策登记与验收

- **DECIDED：** Brain 拥有目标 Context 语义/版本权威性；Adapter 在未来的推理边界执行应用。
- **DECIDED：** Context 不是完整提示词、完整 Store 或 Agent Working State；P0–P3 不是指令层级。
- **CANDIDATE：** 每个精确 Scope 元组和用途对应稳定的 Context ID；采用不可变的生成序列。
- **TO_VALIDATE：** tokenization/rendering 成本以及各层级特定的充分性阈值。
- **OPEN：** 通用 Scope/权限模式（B/I）；线协议/证明字段（H/C）；规范 Forget 完成标准（I）。

验收要求：负向测试证明不会发生跨用户/Agent/实例/任务/环境混用；缺失环境身份时拒绝依赖环境的条目；每个条目只能通过当前授权解析；Context 编辑不能修改规范记忆；提示词区域和工具权限始终受到保护；Forget 必须在下一个推理边界之前阻断活动和待处理的交付路径。


## 11. Phase 3.5 跨模块契约对齐

**状态：** 以下明确说明的 G 所有 Context 语义为 DECIDED；D/E/F/H/I 执行接口仍由各自所有者控制，且不因本文档而被冻结。

### 11.1 类型化身份、作用域与 epoch 分离

G 存储已解析的类型化引用，而不是调用方提供的标签或凭据。可信绑定链由 I/H 建立，类型化引用语义由 B 建立。ActorRef 和 ScopeRef 用于标识归属/适用性；二者都不是凭据、授权许可或 PolicyDecision。载荷中的主体、actor、producer、Agent、Adapter、session、task 或 environment 字段都属于声明，必须与经过认证的绑定进行比对。

Context 的隔离键包含必要的所有权和适用性维度：Principal/tenant、project、Agent、Agent Instance、Session、Task 和 Environment。具体所需子集由操作类别声明。只要 Context 语义或任何条目依赖环境，就必须提供 EnvironmentRef。EnvironmentRef 缺失、存在歧义、已退役或不匹配时，必须阻止使用；显示名称绝不能替代它。跨 task/session/environment 的继承需要明确授权的关系，并创建单独解析的 Context 身份或带版本的继承决策。

以下是不相同且不透明的类型化命名空间。**CA-01** —— G 与消费方 MUST NOT 对它们进行数值比较、强制转换、自增或替换：

| 类型 | Owner | G 的用途 |
|---|---|---|
| PermissionEpoch | I | 当前授权/撤销有效性 |
| ForgetFenceCursor / ForgetFenceGeneration | D | 对 Memory 身份及其谱系进行规范抑制 |
| ProducerRegistrationSequence / HighWater | D | G 生产者工作项的准入/屏障记账 |
| CanonicalCommitCursor | D | 同一 tenant/shard 分区内的提交排序位置；不是跨分区协调水位 |
| ProducerDomainInventoryEpoch / TargetInventorySeal / TargetId | I | 全局生产者/接收方清单及目标专属证据 |
| IndexWatermark | F，按索引和分区 | 仅用于检索新鲜度/完整性 |
| ContextVersion | G，按 Context | 目标受管理区域状态 |
| CapabilityEpoch | H，按 Adapter 实例 | 交付/应用所使用的能力/证明配置档案 |
| DeliveryId / DeliveryAttemptId | G | 逻辑交付和一次执行尝试 |
| InferenceRequestId / FinalRequestBoundaryId | C/H | 精确的最终推理提交关联 |

标量 applied_version 仅是一个便利性投影。应用历史按 Adapter Instance、Runtime Session、Context Session、Delivery 和 Inference Request 分别记录。

### 11.2 G 作为已注册的衍生生产者

D 当前的语义契约将 G 的 Context 成员关系/物化结果、ChangeSets、Snapshots、Deltas 和 Delivery Intents 纳入衍生生产者清单。**CA-02** —— G MUST 在排队、租赁、解引用受保护的规范源载荷、执行重建/重放或使工件可见之前，向 D 注册其生产者类别以及每一个具备衍生能力的工作项。

G 工作记录绑定稳定的 ProducerWorkItemId、ProducerClass/registry version、规范化请求摘要、精确的源 Memory/MemoryVersion 和传递性谱系引用、ScopeRefs、Context ID、预期工件类别、已观察到的 D ForgetFenceCursor、当前 I PermissionEpoch/授权决策，以及 correlation/causation。重试和租约替换必须保留 ProducerWorkItemId 和摘要；AttemptId/LeaseId 用于标识尝试。新的衍生运行必须明确关联并重新准入；不能通过更改工件 ID 获得新的发布权限。

对于每个可能暴露规范内容的 ContextVersion 快照、压缩投影、Snapshot/Delta 包或交付工件，G 都必须在其可见之前向 D 注册完整依赖谱系。随后，G 使用 D 的语义最终发布门，该门会在可见性线性化点重新检查最新适用的 fence 和当前 I 授权。此前读取过 fence 或在本地执行先检查后发布都不充分。如果 D/Storage 无法提供可调用的原子/可恢复门控机制，G 必须将暂存工件保留为私有/隔离状态，不得推进可见 head，也不得创建可发送的交付。这些是语义要求，并不表示当前分支已经提供生产级 API 或共享事务。

### 11.3 I 清单与目标证据边界

I 拥有 ProducerDomainInventoryEpoch、TargetInventorySeal、TargetId、所需动作、每个目标的状态、PolicyException 和全局完成状态。D 的 ProducerRegistrationHighWater 是独立的、按每次 Forget 计算的工作屏障。G 不创建 I TargetIds，不封存全局清单，不决定 NotApplicable，不批准例外，也不声明全局 Forget 已完成。

G 仅针对其声明的范围提供证据：Context 成员关系/物化结果、不可变快照、增量、ChangeSets、交付意图以及 G 所有的缓存/队列。每个 G 证据项绑定 ForgetOperationId、I TargetId（以及在提供时的清单封存标识）、精确的 ScopeRef 覆盖范围、D ForgetFenceCursor、相关的 I PermissionEpoch/决策、Context/Version/ChangeSet/Delivery/attempt 引用、目标动作/后置条件、适用时的能力或模式配置档案、时间戳、经过认证的 G 生产者身份、完整性/审计引用以及未解决的缺口。G 确认只能确认 I 接受的精确 G 所有目标/动作切片；不能据此推断 H Adapter 清除、F 缓存/索引清理、备份擦除或全局完成。

### 11.4 Applied 与 Forget 证据相互独立

H 的传输回执、本地物化、最终不可变请求提交和执行开始证据属于不同阶段。只有在满足 C 的 Full Applied 谓词，且 H 的证明绑定了精确的 Context ID/Version、Delivery ID/attempt、经过认证的 Adapter/Agent/runtime/session、Scope/Environment、CapabilityEpoch、当前 PermissionEpoch、适用的 D ForgetFence、Managed Region 清单，以及精确的最终 InferenceRequestId/FinalRequestBoundaryId 证据时，G 才接受 Delivery Applied。缺失、过期、不完整或无法验证的证据仍属于 Partial、Bypassed 或 Unknown；不能视为 Full Applied。Tier 2/3 以及无法查看最终请求的路径不能声明 Tier 1 Full Applied。

Applied Attestation 不是 Forget ACK。H 的 SUPPRESSED、LOCAL_BUFFER_CLEARED、LOCAL_CACHE_PURGED 和 QUEUED_DELIVERY_CANCELLED 是不同的、针对具体动作的 Adapter 观察结果。G 仅将它们记录为与匹配目标/session 对应的证据；由 I 评估这些证据是否满足已封存的目标要求。

### 11.5 跨模块验收门禁

- G 绝不从不可信或尚未解析的作用域发出 Context 候选项。
- 没有 D 注册和当前 I 授权，任何具备衍生能力的 G 工作都不得执行。
- 没有完整的 D 依赖注册和最终 fence/权限发布门控，任何 G 工件都不得变为可见/可发送。
- G 必须根据 D 的规范身份/版本/生命周期以及当前 I 权限/fence 重新验证每个 F 候选项；F 的完整性是按分区划分的向量，而不是标量最大值。
- Forget/撤销墓碑必须在清理之前阻断旧 Context 快照、增量、待处理 ChangeSets 和交付；历史不可变版本仅用于审计。
- 离线 Adapter 状态保持 Pending/Unknown；重新连接后必须先认证、刷新 I PermissionEpoch 和 D fence、协调 G 目标/交付状态并丢弃过期物化内容，之后才能重新使用。
- 任何 G 状态都不得声称已经实现物理擦除或模型理解/使用。

## 12. 实现映射

本节实测数据源为 `context-implementation-coverage.md` 中对应的 `Implementation mapping` 小节，该文档是实现覆盖与偏差的权威记录。本文档仍是唯一入口架构文档；coverage 文档是其从属的实现覆盖与偏差记录。本文仅进行架构级映射和指向。

下表将架构要求映射到实测实现入口点。状态保留 coverage 文档中的定义，不表示生产环境已经完成。

| 架构领域 | 规范关注点 | Crate | 入口点 | 状态 |
|---|---|---|---|---|
| §2 三层架构 | 身份与上下文身份 | memory-context | `ContextIdentity`、`ContextBudget`、`ContextTier`、`ContextSnapshot`、`validate_snapshot` | IMPLEMENTED（仅参考行为） |
| §2 三层架构 | 交付生命周期 | memory-context | `src/delivery_lifecycle.rs`：`DeliveryLifecycle`、ACK 消费、`DeliveryLifecycleReport` | IMPLEMENTED（生命周期参考行为） |
| §2 三层架构 | 交付尝试账本与重试链 | memory-context | `src/delivery_ledger.rs`：`DeliveryId`、`DeliveryAttemptId`、重试链 | PARTIAL（没有持久化 T2 状态） |
| §2 三层架构 | Applied 账本与应用证据 | UNMAPPED | `06-memory-context/reference-model/g_applied_ledger.py` | UNMAPPED |
| §3 身份与作用域 | 身份与上下文身份 | memory-context | `ContextIdentity`、`ContextBudget`、`ContextTier`、`ContextSnapshot`、`validate_snapshot` | IMPLEMENTED（仅参考行为） |
| §4 优先级层级 | 候选选择与预算约束 | memory-context | `ContextCandidate`、`select_within_budget`、`SelectionCoverage`、`SelectionBudgetUsage`、`SelectionOutcome`、`build_context` | IMPLEMENTED（仅参考行为） |
| §4 优先级层级 | 预算向量与独立维度 | memory-context | `src/budget.rs`：`BudgetVector`、`BudgetUsage`、`BudgetVectorError` | IMPLEMENTED（六个附加维度） |
| §4 优先级层级 | 充分性评估与报告 | memory-context | `assess_sufficiency`、`SufficiencyAssessment`、`src/sufficiency_report.rs`：`SufficiencyReport`、`DimensionCoverage` | IMPLEMENTED（仅参考行为） |
| §6 安全不变量 | 身份与上下文身份 | memory-context | `ContextIdentity`、`ContextBudget`、`ContextTier`、`ContextSnapshot`、`validate_snapshot` | IMPLEMENTED（仅参考行为） |
| §6 安全不变量 | Applied 账本与应用证据 | UNMAPPED | `06-memory-context/reference-model/g_applied_ledger.py` | UNMAPPED |
| §7 独立状态机 | 交付生命周期 | memory-context | `src/delivery_lifecycle.rs`：`DeliveryLifecycle`、ACK 消费、`DeliveryLifecycleReport` | IMPLEMENTED（生命周期参考行为） |
| §7 独立状态机 | 交付尝试账本与重试链 | memory-context | `src/delivery_ledger.rs`：`DeliveryId`、`DeliveryAttemptId`、重试链 | PARTIAL（没有持久化 T2 状态） |
| §7 独立状态机 | 版本管理、提交与回滚规划 | memory-context | `ContextVersion`、`ContextHead`、`CanonicalWatermark`、`commit_change_set`、`snapshot_hash`、`plan_rollback`、`supersede_version` | PARTIAL（没有持久化原子提交或恢复对账） |
| §7 独立状态机 | 对账与权威状态恢复 | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| §8 Forget 与撤销 | 墓碑与移除语义 | memory-context | `TombstoneKind`、`ContextTombstone`、`EntryExpiry`、`ExpiryPolicy` | IMPLEMENTED（仅参考行为） |
| §8 Forget 与撤销 | Applied 账本与应用证据 | UNMAPPED | `06-memory-context/reference-model/g_applied_ledger.py` | UNMAPPED |
| §8 Forget 与撤销 | 对账与权威状态恢复 | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| §9 跨模块契约 | Change-set 编辑与验证 | memory-context | `ChangeSet`、`ChangeSetOperation`、`apply_change_set`、`ChangeSetId` | IMPLEMENTED（内存行为） |
| §9 跨模块契约 | 版本管理、提交与回滚规划 | memory-context | `ContextVersion`、`ContextHead`、`CanonicalWatermark`、`commit_change_set`、`snapshot_hash`、`plan_rollback`、`supersede_version` | PARTIAL（没有持久化原子提交或恢复对账） |
| §9 跨模块契约 | 交付生命周期 | memory-context | `src/delivery_lifecycle.rs`：`DeliveryLifecycle`、ACK 消费、`DeliveryLifecycleReport` | IMPLEMENTED（生命周期参考行为） |
| §9 跨模块契约 | Applied 账本与应用证据 | UNMAPPED | `06-memory-context/reference-model/g_applied_ledger.py` | UNMAPPED |
| §11.2/11.3 Producer 与证据 | Producer 准入与发布顺序 | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| §11.2/11.3 Producer 与证据 | 交付尝试账本与重试链 | memory-context | `src/delivery_ledger.rs`：`DeliveryId`、`DeliveryAttemptId`、重试链 | PARTIAL（没有持久化 T2 状态） |
| §11.2/11.3 Producer 与证据 | Applied 账本与应用证据 | UNMAPPED | `06-memory-context/reference-model/g_applied_ledger.py` | UNMAPPED |
| §11.2/11.3 Producer 与证据 | 可观测性与预算充分性 | memory-context | `src/observability.rs`：`BudgetSufficiencyReport`、`build_budget_sufficiency_report`、`summarize_delivery_lifecycle` | IMPLEMENTED（仅报告行为） |

`UNMAPPED` 和 `NOT IMPLEMENTED` 均保留为实测结果。存在参考模型入口点，不代表已经具备 Rust 实现、Adapter 应用保证、持久化证据或权威对账机制。

## 13. 偏差

本节实测数据源为 `context-implementation-coverage.md` 中对应的 `Deviations` 小节，该文档是实现覆盖与偏差的权威记录。本文档仍是唯一入口架构文档；coverage 文档是其从属的实现覆盖与偏差记录。本节仅归纳实测偏差，不将未经验证的证据提升为已验证。

实测偏差分类如下：

| 偏差类别 | 数量 |
|---|---:|
| NONE | 3 |
| PARTIAL | 6 |
| DIVERGENT | 0 |
| **合计** | **9** |

六项 PARTIAL 偏差如下：

| 规范陈述 | 观察到的实现 | 缺失维度或证据边界 | 依据 |
|---|---|---|---|
| 当环境身份依赖不可用时，依赖身份的操作必须 fail-closed。 | 上下文身份类型已经存在，但尚未确立环境身份 fail-closed 强制机制。 | 环境身份依赖的强制执行机制。 | NOT VERIFIED |
| Memory 内容不得成为指令或工具授权。 | 已存在上下文构建和交付准备，但尚未确立所要求的指令与授权边界。 | 指令隔离与工具授权强制机制。 | NOT VERIFIED |
| 交付生命周期与重试尝试必须分别表示。 | 五种生命周期状态、ACK 消费和重试链账本已经存在。 | 持久化 T2 交付尝试状态。 | `crates/memory-context/tests/delivery_lifecycle.rs`；`crates/memory-context/tests/delivery_attempt_ledger.rs` |
| Applied 证据必须代表实际适配器应用，并且能够恢复。 | Python `GAppliedLedger` 提供了八项 Applied 参考用例。 | Rust T3 Adapter 应用与 T4 可恢复 saga。 | `06-memory-context/reference-model/g_applied_ledger.py`；`06-memory-context/reference-model/test_g_applied_ledger.py` |
| 版本管理与提交必须保留规范状态并支持恢复。 | 版本管理、提交、回滚规划和过期基线拒绝已经存在。 | 持久化 T1 提交与恢复对账。 | `crates/memory-context/tests/e2e_negative_paths.rs`：`stale_base_is_rejected_without_changing_snapshot` |
| Producer 与发布必须遵循权威准入和顺序门禁。 | 类型化准入以及 Producer/依赖注册尚未确立。 | 类型化准入、Producer/依赖注册和权威发布顺序。 | NOT VERIFIED |

三项 NONE 偏差仅限于以下已经验证的参考行为：

| 规范陈述 | 观察到的实现 | 依据 |
|---|---|---|
| 候选选择期间必须独立执行各预算维度的约束。 | 独立预算维度和硬约束排除已有参考测试。 | `crates/memory-context/tests/budget_vector.rs`：`dimensions_are_independent_so_satisfying_one_does_not_mask_another_overflow`；`hard_constraint_violation_excludes_candidate_before_ranking` |
| 充分性与覆盖率报告必须保留独立维度和省略信息。 | 结构化充分性报告和预算可观测性已经实现并经过测试。 | `crates/memory-context/tests/sufficiency_report.rs`：`the_report_carries_all_four_section_9_4_field_groups` |
| Change-set 编辑必须保留验证与墓碑可见性。 | Change-set 应用和墓碑对账行为已有参考测试。 | `crates/memory-context/tests/e2e_negative_paths.rs`：`remove_tombstone_is_visible_to_later_reconcile` |

`NOT VERIFIED` 表示相应证据边界尚未确立，不得解释为已经验证通过。NONE 仅适用于上述明确列出的参考行为和测试证据，不代表端到端生产合规。

## 14. 未实现项

本节实测数据源为 `context-implementation-coverage.md` 中对应的 `Unimplemented items` 小节，该文档是实现覆盖与偏差的权威记录。本文档仍是唯一入口架构文档；coverage 文档是其从属的实现覆盖与偏差记录。以下十项直接对应实测未实现项登记表，不增加或删除任何条目。

Round 7 实测口径为：

**77-row map = 25 NOT IMPLEMENTED / 43 PARTIAL / 9 IMPLEMENTED。**

Requirement Graph、候选优化器、Compact、Fidelity Validator 和 Overflow Planner 仍未实现（NOT IMPLEMENTED）。

| 项目（Item） | 缺口 Owner（Owner of the gap） | 阻塞里程碑（Blocking milestone） |
|---|---|---|
| 环境身份 fail-closed 强制机制 | CRATES/Context | MO-1 |
| Memory 内容与指令及工具授权隔离 | CRATES/AgentIntegration | MO-1 |
| Compaction、fidelity validator、Requirement Graph 和 Overflow Planner | CRATES/Compiler | MO-2 |
| 持久化 T1 提交与持久化存储 | CRATES/Storage | MO-1 |
| T2 交付尝试持久化与 T3 适配器应用 | CRATES/Runtime | MO-2 |
| T4 可恢复 saga 与权威对账触发器 | CRATES/Runtime | MO-2 |
| 类型化 cursor、Producer 准入与依赖注册 | CRATES/BMCP | MO-3 |
| 受保护的发布顺序、current-use 守卫与 COC JF-10 bridge | Architecture Owner | MO-4 |
| PreparedParticipant/GID join 与恢复对账 | CRATES/Context | MO-4 |
| 持久化审计与机器可读 Applied 记录 | CRATES/Context | MO-4 |

这些条目标识实测责任边界和阻塞里程碑。除非实现映射或偏差登记明确标记为 PARTIAL，否则不得仅凭条目存在就推断相应行为已有部分实现。

## 15. 责任 Owner

本节实测数据源为 `context-implementation-coverage.md` 中对应的 `Responsible Owner` 小节，该文档是实现覆盖与偏差的权威记录。本文档仍是唯一入口架构文档；coverage 文档是其从属的实现覆盖与偏差记录。所有权按照已记录的 Owner Ruling 原样归纳。

| 领域 | 责任 Owner | 所有权证据 |
|---|---|---|
| 上下文实现与上下文专属参考行为 | CRATES/Context | Owner Ruling 2026-12-01；`crates/memory-context/` |
| Runtime 交付、适配器应用与 Applied 证据 | CRATES/Runtime | Owner Ruling 2026-12-01；`crates/agent-integration/` |
| 存储与持久化实现 | CRATES/Storage | Owner Ruling 2026-12-01；`crates/memory-store/` |
| 架构层面的跨 Owner 决策与门禁 | Architecture Owner | Owner Ruling 2026-12-01；`crates/agent-integration/`；`crates/memory-store/` |
| 参考模型所有权与实现边界责任 | CRATES/Context | Owner Ruling 2026-12-01；`06-memory-context/reference-model/` |
| 入口文档治理与双语文档门禁 | ARCH_DOC；META_GOV | Owner Ruling 2026-12-01；`scripts/check_bilingual_docs.py` |

本文件的入口文档治理与双语文档门禁由 ARCH_DOC / META_GOV 负责。coverage 文档已经明确记录该责任，不另行增加 Owner 类别。
