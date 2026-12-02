---
document_metadata:
  domain: memory-context
  role: normative-standard
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-02"
      approved_version:
        scheme: content-hash
        value: "11e908a314962ac9514606cd525b1b7f302166f858df0f9f53801fef0fb7cec1"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
- **记忆激活器协作（Memory Activator collaboration）：** G 消费激活候选项/理由；F 负责检索、激活排序、完整性和不确定性。G 重新验证候选项，并可以延后处理或请求更多内容。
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
Prepared → Delivered → Applied；其他终止状态：Rejected、Expired、Superseded。这是针对每个 Delivery ID 的生命周期，不决定 Context 生命周期。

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
| CanonicalCommitCursor | D | 规范提交排序和协调水位 |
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
