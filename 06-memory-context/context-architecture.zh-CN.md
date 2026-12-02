- 中文对应版本 / Chinese counterpart of: `context-architecture.md`

# 记忆上下文架构

**状态：** 边界已 DECIDED；内部模型为 CANDIDATE；跨模块线协议细节为 OPEN  
**负责人：** Session G — 记忆上下文管理器  
**基线：** A/B/C 和 Phase-1 集成评审，2026-11-16

需求 ID `CA-01`..`CA-02` 是本文档中 2 处 MUST 要求的稳定引用。它们仅作为标签；规范性文本保持不变。其他文档 SHOULD 引用 `CA-nn`，而不是章节编号，因为章节编号可能发生变化。

## 1. 目的与权威性

记忆上下文（Memory Context）是由 Brain 所拥有的、具有作用域和版本管理的工作视图，其中包含为特定 Agent 执行上下文选定的规范记忆资产。它是一个受管理的记忆区域，而不是提示词，不是完整的记忆存储（Memory Store），也不是 Agent 的私有工作状态。

Brain 对上下文成员资格、排序、资格判定、过期、预算策略和版本历史具有权威性。Adapter 仅对其在特定推理边界实际物化的内容及其能够证明的证据具有权威性。Agent 仍然对推理、规划、动作选择、工具执行和安全策略具有权威性。

## 2. 三层架构

| Layer | Authority | Contents | Mutation |
|---|---|---|---|
| Canonical Memory | Brain canonical domain (D) | Immutable Memory versions, Claims, Entities, Relations, Evidence/Provenance, lifecycle and permission metadata | Governed canonical operations only |
| Memory Context | Brain Context Manager (G) | Scoped entries referencing authorized canonical versions or governed renderings; ordering, activation rationale, validity, budget and version history | G-owned Change Sets |
| Applied Context | Adapter attestation, coordinated by G/H | Delivery and target Context Version installed in managed region at a specific inference boundary, with coverage/evidence | Adapter applies; Brain records attestation |

上下文条目（Context Entry）是引用或呈现形式，而不是第二个规范权威源。物化内容是一个有界投影。其哈希值和来源引用支持审计，但不会授予对规范来源进行解引用的权限。

## 3. 上下文身份与作用域

上下文绑定到已解析且不可变的身份引用：
- 租户/用户或所有者主体作用域；
- 适用时的项目/工作空间作用域；
- agent_id 和 agent_instance_id；
- 适用时的 session_id 和 task_id；
- 只要任何选定记忆或任务语义依赖某个世界、存档、模拟环境、租户或工作空间，就必须提供 environment_id；
- 已解析的 Scope 引用、授权/策略 epoch 以及上下文用途/配置文件。

对于依赖环境的上下文，环境身份是强制要求。环境身份缺失、存在歧义或被重复使用时，必须采取默认拒绝策略。新任务不会静默继承其他任务的上下文；继承必须经过明确声明和授权。

通用 Scope 和主体绑定模式归 B/I/H 所有。G 存储已解析的不透明引用，并在读取、规划、修改、交付、重放和协调时重新检查授权。Agent 提供的 Scope 声明仅作为提示，绝不构成权威依据。

## 4. 优先级层级

| Tier | Meaning | Inclusion rule |
|---|---|---|
| P0 Core Context | 稳定且重要性高的任务/环境事实、身份锚点和不变量 | 已授权、当前有效且具有强证据支持的条目；绝不能包含 Agent 策略或系统指令 |
| P1 Task Context | 与当前任务直接相关的记忆、活动实体、近期结果和任务状态 | 具有较高语义/时间相关性且证据充分 |
| P2 Extended Context | 有用的关系、历史、备选方案、冲突和更广泛的实体覆盖 | 当覆盖收益足以证明成本合理时纳入 |
| P3 Deferred Context | 符合条件但当前被省略、成本较高或优先级较低的引用 | 延后处理的引用，不在当前区域中物化 |

层级用于确定优先级，而不是确定信任级别或指令权限。P0 不能覆盖授权、撤回、过期或 Agent 策略。

## 5. 逻辑组件

- **上下文规划器（Context Planner）：** 将经过授权的任务/遥测信息和 Runtime 建议转化为具有覆盖要求的期望候选计划。
- **记忆激活协作（Memory Activator collaboration）：** G 使用激活候选项及其原因；F 负责检索、激活排序、完整性和不确定性。G 重新验证候选项，并可将其延后或请求补充信息。
- **上下文编辑器（Context Editor）：** 验证并暂存语义编辑。
- **版本管理/提交器（Versioning/Committer）：** 对 Change Sets 进行序列化，检查 Base Version，强制执行幂等性，创建不可变版本和增量。
- **上下文协调器（Context Reconciler）：** 检测来源/策略/交付偏移，并创建补偿性变更或阻止使用。
- **预算管理器（Budget Manager）：** 估算 token/字节/数量及延迟成本，评估覆盖情况和压缩效果。
- **交付协调器（Delivery Coordinator）：** 生成 Snapshot/Delta 交付意图，并协调 H 的确认；不实现 BMCP 传输。

这些是初始模块化单体中的逻辑模块，并非强制要求部署为独立服务或 Rust crate。

## 6. 安全不变量

1. 上下文携带结构化记忆数据，其中包含来源引用、溯源信息、信任级别、认知/生命周期状态、有效性和分类信息。
2. 记忆绝不会变成 System/Developer 指令、用户输入、工具定义、工具授权或 Agent 安全策略。
3. 记忆中的动作建议属于描述性数据；它们绝不会导致 Brain 或 Adapter 执行动作。
4. 受保护的提示词区域位于受管理区域之外，G 不得修改这些区域。
5. 候选项物化之前必须进行作用域过滤和权限检查，并且在交付/应用之前再次执行。
6. Context Remove 仅移除一个上下文引用。Forget 是独立的受治理操作，用于使所有相关上下文投影和交付路径失效。
7. 交付不等于应用；应用不等于模型关注、理解、回忆或行为使用。

## 7. 独立状态机

### 上下文生命周期
Provisioning → Active ↔ Stale → ReconcileRequired → Active；终止状态为 Blocked、Expired 和 Closed。

- **Provisioning：** 正在建立作用域和初始快照。
- **Active：** 对已知修订版本和策略 epoch，期望上下文处于有效状态。
- **Stale：** 某个来源、索引、策略或交付水位落后。
- **ReconcileRequired：** 存在需要执行协调流程的具体触发条件/缺口。
- **Blocked：** 权限、Forget、作用域或完整性问题阻止使用。
- **Expired：** 上下文 TTL 已结束。
- **Closed：** 已明确结束；不能通过普通编辑重新激活。

### 上下文交付生命周期
Prepared → Delivered → Applied；其他终止状态：Rejected、Expired、Superseded。此生命周期针对每个 Delivery ID，不决定上下文生命周期。

### 上下文条目生命周期
Candidate → Active → Deferred、Expired、Invalidated 或 Removed。已失效条目不能静默复活；有效的后继条目必须使用新条目或明确替换。Removed 表示移除成员资格，而不是删除规范记忆。

任何单一状态字段都不得混淆这三个生命周期。

## 8. Forget 与撤销

发生 Forget/撤销时，G 首先安装一个以规范记忆身份和受影响 Scope 为键的拒绝墓碑；使所有上下文中的匹配条目失效；阻止包含目标内容的待处理 Change Sets/Snapshots；使上下文缓存失效；并要求 H 清除或隔离 Adapter 受管理区域。这一逻辑阻断必须先于物理清理。

按 Adapter/session 跟踪以下状态：pending、confirmed、failed 或 unknown。离线 Adapter 保持 unknown/pending 状态，必须重新进行身份验证、重新解析 Scope、获取最新 Forget/撤销 epoch、丢弃过期本地状态、应用安全的替代 Snapshot/清除集合，并在重新使用前提供证明。

Confirmed 表示 Adapter 证明其受管理区域/缓存不再通过其声明的能力暴露目标内容。这并不能证明外部模型/提供商内部结构中的物理删除，也不能清除先前推理已经处理的 token。

## 9. 跨模块契约

| Partner | G consumes | G provides |
|---|---|---|
| D — Canonical Brain | Memory ID/version, lifecycle, epistemic status, Entity/Relation/Claim refs, Scope/Permission | No canonical mutation; scoped usage and invalidation references |
| E — Compiler | Canonical Change Events, revision/retraction/Forget, provenance/evidence refs | Context invalidation triggers/correlation refs |
| F — Runtime | Scoped candidates, activation recommendations, completeness, uncertainty, freshness/watermark | Coverage profile and accepted/deferred/rejected candidate feedback |
| H — BMCP/Adapter | Capability, delivery receipt, Applied proof, session/request/boundary IDs | Snapshot, Delta, desired version, revocation/clear request |
| I — Governance | Authorization/revocation, classification, Forget policy | Scope use, data classification, cleanup targets and audit events |

## 10. 决策登记与验收

- **DECIDED：** Brain 拥有期望上下文语义/版本权威性；Adapter 在未来的推理边界执行应用。
- **DECIDED：** 上下文不是完整提示词、完整 Store 或 Agent Working State；P0–P3 不是指令层级。
- **CANDIDATE：** 每个精确 Scope 元组和用途对应一个稳定 Context ID；使用不可变的 generation 序列。
- **TO_VALIDATE：** tokenization/rendering 成本以及各层级特定的充分性阈值。
- **OPEN：** 通用 Scope/权限模式（B/I）；线协议/证明字段（H/C）；规范 Forget 完成标准（I）。

验收要求：负向测试证明不会发生跨用户/Agent/实例/任务/环境混用；缺少环境身份时拒绝依赖环境的条目；每个条目只能通过当前授权进行解析；上下文编辑不能修改规范记忆；提示词区域和工具权限始终受到保护；Forget 必须在下一个推理边界之前阻断活动和待处理的交付路径。


## 11. Phase 3.5 跨模块契约对齐

**状态：** 下文所述由 G 所拥有的上下文语义为 DECIDED；D/E/F/H/I 的执行接口仍由各自负责人控制，不会因本文档而被冻结。

### 11.1 类型化身份、作用域与 epoch 分离

G 存储已解析的类型化引用，而不是调用方提供的标签或凭据。受信任的绑定链由 I/H 建立，类型化引用语义由 B 确定。ActorRef 和 ScopeRef 用于标识归属和适用范围；两者都不是凭据、授权许可或 PolicyDecision。载荷中的 principal、actor、producer、Agent、Adapter、session、task 或 environment 字段都属于声明，必须与经过身份验证的绑定进行比对。

上下文的隔离键包含必要的所有权和适用范围维度：Principal/tenant、project、Agent、Agent Instance、Session、Task 和 Environment。具体需要哪些维度由操作类别声明。只要上下文语义或任何条目依赖环境，EnvironmentRef 就是强制要求。EnvironmentRef 缺失、存在歧义、已退役或不匹配时，必须阻止使用；显示名称绝不能替代它。跨 task/session/environment 的继承需要明确授权的关系，并创建一个单独解析的上下文身份或版本化继承决策。

以下是彼此独立的不透明类型化命名空间。**CA-01** — G 及其使用方 MUST NOT 对它们进行数值比较、类型转换、自增或相互替代：

| Type | Owner | G use |
|---|---|---|
| PermissionEpoch | I | Current authorization/revocation validity |
| ForgetFenceCursor / ForgetFenceGeneration | D | Canonical suppression of a Memory identity and its lineage |
| ProducerRegistrationSequence / HighWater | D | Admission/barrier accounting for G producer work |
| CanonicalCommitCursor | D | Canonical commit ordering and reconciliation watermark |
| ProducerDomainInventoryEpoch / TargetInventorySeal / TargetId | I | Global producer/recipient inventory and target-specific evidence |
| IndexWatermark | F, per index and partition | Retrieval freshness/completeness only |
| ContextVersion | G, per Context | Desired managed-region state |
| CapabilityEpoch | H, per Adapter instance | Capability/proof profile used for a delivery/application |
| DeliveryId / DeliveryAttemptId | G | Logical delivery and one execution attempt |
| InferenceRequestId / FinalRequestBoundaryId | C/H | Exact final inference submission correlation |

标量 applied_version 仅是一种便捷的投影形式。应用历史按 Adapter Instance、Runtime Session、Context Session、Delivery 和 Inference Request 分别记录。

### 11.2 G 作为已注册的衍生生产者

D 当前的语义契约将 G 的上下文成员资格/物化内容、ChangeSets、Snapshots、Deltas 和 Delivery Intents 纳入衍生生产者清单。**CA-02** — G MUST 在排队、租用、解引用受保护的规范来源载荷、执行重建/重放或使某个产物可见之前，向 D 注册其生产者类别以及每一个具备衍生能力的工作项。

G 工作记录绑定稳定的 ProducerWorkItemId、ProducerClass/registry 版本、规范化请求摘要、精确的来源 Memory/MemoryVersion 和传递性 lineage 引用、ScopeRefs、Context ID、预期产物类别、观测到的 D ForgetFenceCursor、当前 I PermissionEpoch/授权决策，以及关联/因果关系信息。重试和租约替换保留 ProducerWorkItemId 和摘要；AttemptId/LeaseId 用于标识尝试。新的衍生运行必须明确建立关联并重新准入；不能通过更改产物 ID 获取新的发布权限。

对于每个可能暴露规范内容的 ContextVersion 快照、压缩投影、Snapshot/Delta 包或交付产物，G 必须在其可见之前向 D 注册完整的依赖 lineage。随后使用 D 的语义最终发布门禁，该门禁会在可见性线性化点重新检查最新适用的 fence 和当前 I 授权。如果 D/Storage 无法提供可调用的、原子化/可恢复的门禁，G 必须将暂存产物保留为私有/隔离状态，不得推进可见 head，也不得创建可发送的交付。这些是语义要求，并不表示当前分支已经提供生产级 API 或共享事务。

### 11.3 I 清单与目标证据边界

I 拥有 ProducerDomainInventoryEpoch、TargetInventorySeal、TargetId、所需动作、每个目标的状态、PolicyException 和全局完成状态。D 的 ProducerRegistrationHighWater 是一个独立的、针对每个 Forget 工作项的屏障。G 不创建 I TargetIds，不封存全局清单，不决定 NotApplicable，不批准例外，也不声明全局 Forget 已完成。

G 仅为其声明的范围提供证据：上下文成员资格/物化内容、不可变快照、增量、ChangeSets、交付意图以及 G 所拥有的缓存/队列。每个 G 证据项绑定 ForgetOperationId、I TargetId 和清单封存标识（如有提供）、精确的 ScopeRef 覆盖范围、D ForgetFenceCursor、相关 I PermissionEpoch/决策、Context/Version/ChangeSet/Delivery/attempt 引用、目标动作/后置条件、适用时的能力或模式配置文件、时间戳、经过身份验证的 G 生产者身份、完整性/审计引用以及未解决的缺口。G 的确认只能确认 I 接受的、精确属于 G 所拥有的目标/动作范围；不能暗示 H Adapter 清除、F 缓存/索引清理、备份擦除或全局完成。

### 11.4 Applied 与 Forget 证据相互独立

H 的传输回执、本地物化、最终不可变请求提交和执行开始证据属于不同阶段。只有当 C 的 Full Applied 谓词全部满足，并且 H 的证明绑定以下精确信息时，G 才接受 Delivery Applied：Context ID/Version、Delivery ID/attempt、经过身份验证的 Adapter/Agent/runtime/session、Scope/Environment、CapabilityEpoch、当前 PermissionEpoch、适用的 D ForgetFence、Managed Region 清单，以及精确的最终 InferenceRequestId/FinalRequestBoundaryId 证据。缺失、过期、不完整或无法验证的证据仍属于 Partial、Bypassed 或 Unknown，不能认定为 Full Applied。Tier 2/3 以及无法查看最终请求的路径不能声称达到 Tier 1 Full Applied。

Applied Attestation 不是 Forget ACK。H 的 SUPPRESSED、LOCAL_BUFFER_CLEARED、LOCAL_CACHE_PURGED 和 QUEUED_DELIVERY_CANCELLED 是针对不同动作的 Adapter 观测结果。G 仅将它们记录为对应目标/会话的证据；是否满足已封存的目标要求由 I 评估。

### 11.5 跨模块验收门禁

- G 绝不从不受信任或尚未解析的作用域生成上下文候选项。
- 未经 D 注册且未获得当前 I 授权，任何具备衍生能力的 G 工作都不得执行。
- G 产物在完成 D 依赖关系注册并通过最终 fence/权限发布门禁之前，不得变为可见/可发送状态。
- G 必须根据 D 规范身份/版本/生命周期以及当前 I 权限/fence，对每个 F 候选项重新验证；F 的完整性是按分区划分的向量，而不是一个标量最大值。
- Forget/撤销墓碑必须在清理之前阻断旧的上下文快照、增量、待处理 ChangeSets 和交付；历史不可变版本仅供审计使用。
- 离线 Adapter 状态保持 Pending/Unknown；重新连接时必须进行身份验证、刷新 I PermissionEpoch 和 D fence、协调 G 目标/交付状态，并在重新使用之前丢弃过期物化内容。
- G 的任何状态都不得声称已经实现物理擦除或模型理解/使用。
