---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "5af28c4f35d15ff17d4abf43a578062e934528e46c19e4c65eac515d58c8fff6"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "为原本无 front-matter 的镜像补 GOV-DOC-002 分类：仅记录 domain、role、状态与规范源路径（依据正文自述：Status: Separation and isolation DECIDED）；不主张规范权威，也不证明与源语义对等。补元数据前正文 blob：dff51599324a0edbca2bee52d4d9f9b6ffa117c2。"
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
    source: "02-domain-model/scope-and-permission-model.md"
    en: "docs/en/02-domain-model/scope-and-permission-model.md"
    zh-CN: null
---
# Scope 与 Permission 模型

- 文档 ID：DOMAIN-SCOPE-PERMISSION-001
- 版本：1.0
- 源规范：[规范性原文](../../../02-domain-model/scope-and-permission-model.md)
- 源版本：4d3d8d9fded101e4458e859a8280a1e5ab12bef5
- 对应英文：[Scope and Permission Model](../../en/02-domain-model/scope-and-permission-model.md)
- Owner：Domain Model 定义语义；Scope、Permission & Governance Engine 负责执行

## 1. 目的

Scope 定义资产所属的命名空间和适用范围边界。Permission 定义哪个 Actor 可以对该资源执行什么操作。两者相互独立：知道对象属于哪个 Scope 不代表获得访问权，角色成员身份也不会改变 Scope。

该模型防止 User、Project、Agent、Agent Instance、Task、Session，以及不同游戏世界或存档等 Environment 之间的数据混用。

## 2. 职责

Domain Model 定义 Scope 类型、对象绑定、组合语义和引用约束。Governance 拥有策略评估、授权、撤销、审计和保留。每个子系统都必须在自己的边界执行授权。

本文不定义身份提供方、ACL 存储引擎、密码学协议或部署拓扑。Agent 无权定义 Brain Policy。

## 3. Scope 维度

| Scope 类型 | 含义 | 典型生命周期 |
|---|---|---|
| User Scope | 属于某个用户主体或由其控制的数据 | 长期 |
| Project Scope | 共享项目/工作区命名空间 | 项目生命周期 |
| Agent Scope | 逻辑 Agent 身份及允许使用的记忆命名空间 | 长期 |
| Agent Instance Scope | 一个运行中/已部署实例 | 实例生命周期 |
| Task Scope | 有边界的任务或目标 | 任务生命周期 |
| Session Scope | 一次交互/运行时会话 | 会话生命周期 |
| Environment Scope | 世界、租户、模拟、存档、设备群或外部状态域 | 环境生命周期 |
| System Scope | Brain 拥有的运维元数据 | 系统生命周期 |

1. **ScopeKind 是封闭枚举：** `ScopeKind` 仅包含以下八种类型：`User`、`Project`、`Agent`、`Agent Instance`、`Task`、`Session`、`Environment`、`System`。实现 MUST NOT 引入本规范之外的种类，包括 `Tenant`。任何种类扩充都 MUST 遵循 schema/版本兼容流程。

2. **Tenant 不是 Scope 类型：** `Tenant` 不是独立的 Scope 类型。Tenant 身份 MUST 由 Environment Scope 的 tenant 字段（`tenant_or_project_scope_id`）承载。因此，Tenant 隔离 MUST 通过 Environment Scope 表达，不得通过新增 Scope 类型表达。

3. **必需 Scope 维度：** 每个对象 MUST 绑定足以消歧其所有权与含义的全部维度。与环境相关的 Claim 和 Event MUST 显式包含 Environment Scope。如果无法确定必需维度，操作 MUST 被拒绝；缺失或存在歧义的维度不得被视为可选维度，也不得作为通配条件放行。

## 4. Scope 对象模型

类型化 Scope 引用包含：
- scope_id：稳定不透明标识符；
- scope_kind：已注册的 Scope 类型；
- owner_ref：指向所有者 PrincipalRef 或父 ScopeRef 的结构化引用；该引用本身不认证 Principal、不授予 Permission，也不建立继承权威；
- parent_scope_id：可选父级；
- namespace_key：稳定不透明区分符；
- status：active、suspended、closed、revoked；
- created_at 和可选 closed_at；
- policy_ref：Governance 策略选择器。

Agent Scope 在此基础上增加 agent_id、可选 agent_instance_id、Owner Scope 和 Policy。Environment Scope 绑定 environment_kind、environment_identity、Tenant/Project Parent、可选 Environment Version 和 Status。

Display Name、Task Title、Agent Label 和 World Name 永远不能作为安全的唯一 Namespace Key。

## 5. Scope 组合

**DECIDED：** 一个对象可以携带多个 Scope 引用。组合不是可以自由联合并自动授予访问权。每个 Scope 都必须解析和校验；Effective Scope 必须根据声明策略解释。

**SUPERSEDED —— 原 CANDIDATE 默认规则：** 以下原候选列表仅为历史追溯而保留。其中允许共享所有权及未经限定的所有权假设，均已由 §5.1 取代。
1. 所有权 Scope 必须唯一，或通过明确的共享所有权表达。
2. 附加 Scope 用于收窄适用范围或限定上下文（Agent、Task、Session、Environment）。
3. 读取需要获得所有权 Scope 的授权，并满足强制适用条件。
4. 添加 Scope 不得扩大可见性，除非存在明确 Share/Grant。
5. 当事实可能因 World、Tenant、Simulation、Save 或 Environment Version 而不同时，Environment Scope 必须存在。
6. 子 Task/Session 不得超出其父级生命周期或范围。
7. Scope 关闭后阻止新的普通写入，授权归档/协调除外。

### 5.1 Principal、Scope 与 Memory 所有权

**DECIDED 领域契约：** 本节仅定义 Owner B 所负责的领域侧 Scope 绑定、Memory 所有权和适用性语义。本节不定义 Principal 安全身份、调用方认证、授权评估或认证失败拒绝执行机制。

**信息性交叉引用（Owner 域委派）：**
- Principal 安全身份、与 ActorRef 相关的授权语义、Issuer 信任、委托及授权决策归属 Owner I 的治理域（信息性指针：`09-security-governance/principal-actor-and-authorization-contract.md`；其批准、规范与效力状态仅由其自身元数据决定）。
- 基于传输认证的调用方身份及未认证调用方拒绝机制归属 Owner H 的协议域（信息性指针：`08-bmcp-protocol/mcp-transport-and-memory-read-contract.md`；其批准、规范与效力状态仅由其自身元数据决定）。
- 上述指针仅为信息性引用；本文档不主张或提升被引用文档的批准、规范或效力状态，也不独立重新定义、扩展或批准其要求。

1. **Principal 引用边界。** Principal 身份以及安全主体的确立条件完全归属 Owner I 的身份与授权域。本节不将 Principal 定义为安全主体，不规定其认证要求，也不确立其 Issuer、凭证或委托语义。Scope 引用、所有权指定、Actor Label 或 Payload 值本身均不构成领域层面的所有权绑定或授权 Grant。

2. **Actor 与 Workload 归属。** 在领域模型层面，Actor 表示被归属为执行某项操作的 Agent、Workload、组件或进程。Actor 归属与 Principal 身份属于不同概念。`ActorRef` 及其稳定类型化引用语义遵循 Owner B 的领域引用契约，而安全主体与授权断言归属 Owner I 域。本节不通过 Actor 归属确立安全身份，也不定义认证、acting-for 或委托权威。

3. **Scope 身份。** Scope 是稳定的命名空间/适用性身份，由不透明 `scope_id`、已注册的 `scope_kind` 和命名空间区分符确定。Scope 身份不等同于 Principal 身份。`owner_ref` 和 `parent_scope_id` 是结构化领域引用；它们本身不确立 Principal 身份、所有权权威、Grant 或 Permission 继承。

4. **单一 Memory 所有权边界。** 每个规范 Memory 在其已声明的 Scope 引用中必须（MUST）具有且仅具有一个明确指定的所有权 Scope。所有权角色必须（MUST）由适用的领域/资源契约显式解析。缺失或存在歧义的所有权指定必须（MUST）保持未解决，不得（MUST NOT）通过推断补齐。其他 Scope 引用表达适用性或上下文约束，不得（MUST NOT）静默成为额外所有者。这是一项领域语义绑定规则，不代表批准新增物理存储字段或 DDL。

5. **Scope 类型解释。**
   - User Scope 标识用户命名空间；本节不定义或确立其与已认证 Principal 的绑定关系。
   - Project Scope 标识项目命名空间；项目所有权和管理权归属适用的治理域。
   - Agent 和 Agent Instance Scope 标识 Workload 命名空间。仅凭其存在或活动状态，不会将 Agent 或 Workload 指定为规范 Memory 的所有者。
   - Task、Session 和 Environment Scope 限定适用性与上下文；不会仅因出现在 `scope_refs` 中就将其视为 Memory 所有者。
   - System Scope 标识由 Brain 治理的操作元数据；仅凭命名空间成员资格，不得将 Agent 指定为其所有者。

6. **禁止隐式继承。** 父子 Scope 引用不会自动转移所有权、成员资格、Grant 或 Permission。子 Scope 不能扩大其父级所确立的领域适用性或所有权边界。跨 Scope 引用和共享必须（MUST）保留适用的来源侧所有权及目标侧领域绑定。此类操作的授权归属 Owner I 域管理。

7. **共享不转移所有权。** 共享需要具有明确指定的来源所有权 Scope、接收方 Scope、声明的目的/操作，以及适用的 Grant 和生命周期引用。共享不得改变规范 Memory 的所有权 Scope。Grant 的签发、授权、过期、撤销和审计执行仍归属其对应的治理与安全域负责。

8. **领域绑定完整性。** 每个规范 Memory 必须（MUST）具有可显式解析的所有权 Scope。每个 action/resource class 必须（MUST）显式声明其必需的领域 Scope 维度。不得（MUST NOT）从 required Scope 集合推断必需维度。每个 Scope 绑定必须（MUST）携带适用的来源和有效性信息。缺失、存在歧义、不兼容或其他无法解析的必需领域 Scope 绑定必须（MUST）保持未解决，不得（MUST NOT）视为有效领域绑定。本规则仅涉及领域模型验证；认证状态、Principal 确立及未认证调用方拒绝机制完全归属 Owner I 和 Owner H 域管理。

**Phase 1 / Phase 2 边界：** Phase 1 定义 §17 中的最小领域 Scope 和 DAG 继承契约，以及上述单一所有权 Scope 和显式必需维度规则。完整多所有者 Scope 语义和 Issuer 联邦仍属于 Phase 2 演进事项。Principal 安全身份、传输认证、授权执行和委托语义不由本节重新定义或推迟；其定义权分别归属 Owner I 和 Owner H。

**DECIDED（领域 Scope 绑定）：** 每个 action/resource class 必须（MUST）显式声明必需的领域 Scope 维度，不得（MUST NOT）从 required Scope 集合推断。每个领域 Scope 绑定必须（MUST）携带来源和有效性信息。缺失或存在歧义的必需领域 Scope 绑定必须（MUST）保持未解决，不得（MUST NOT）作为有效领域绑定接受。本决策不确立认证失败拒绝规则，也不替代 Owner I 的安全规范或 Owner H 的传输规范。

### 示例：同一个 Agent，不同世界

Agent builder-agent 在 world-alpha 和 world-beta 中运行。“基地坐标是 (10, 20)”必须带有对应 Environment Scope。即使 Agent 身份相同，在 world-beta 中的查询也不能检索 world-alpha 的 Claim。

### 共享 Memory

跨 Agent/User 共享必须显式执行，并需要来源 Owner 授权、接收方 Scope、声明操作/目的、可选过期/撤销、审计，以及独立的 Evidence/来源访问检查。共享摘要不自动意味着共享原始 Evidence Payload。

## 6. Permission 模型

Permission 是针对 Actor、Action、Resource、Scope、Context 和 Policy Version 的授权决策。

规范 Action 词汇应包括：
- event.ingest / event.read
- memory.propose / memory.read / memory.update / memory.consolidate / memory.activate / memory.archive / memory.retract_claim / memory.forget
- entity.resolve / relation.manage
- evidence.read / provenance.read
- context.read / context.edit / context.sync
- scope.share / scope.manage
- audit.read

**Phase 1 规则：** 将显式 Grant 与祖先 Deny 天花板结合（§17.2）；未获授权的操作默认拒绝（`SCOPE_DENIED`）。完整策略 DSL 语法留待 Phase 2。

必须在以下时点检查 Permission：
1. Ingress 接收有 Scope 的数据之前。
2. 返回内容之前的 Canonical Read。
3. 每次 Evidence/Source 解引用。
4. 修改和 Lifecycle Transition 之前。
5. Activation/Context Delivery 之前。
6. Export、Share、Forget 和 Audit 期间。
7. 异步 Worker 执行时，重新检查当前授权。

排队任务先前获得授权，不代表它执行时仍然有权限。

## 7. Scope 与 Permission 示例

| 情况 | Scope | Permission |
|---|---|---|
| Agent 查询自己的 Memory | 属于其 Scope | 仍需要 memory.read |
| User 可读 Project，但不能读受限来源 | Memory 可能属于 Project | Evidence 解引用被拒绝 |
| Agent 在 world A 中具有读取权限 | 仅限 world A | 不代表可访问 world B |
| User 撤销共享 | Scope 链接仍保留历史 | 未来访问被拒绝 |
| Adapter 收到 Context ChangeSet | Context 属于 Agent/Task Scope | 仍需要 Delivery 能力/权限 |
| Forget 指向另一 User 的资产 | 目标 Scope 已解析 | 缺少 Governance 权限时拒绝 |

## 8. 输入与输出

授权输入：已认证 Actor、Action、类型化 Resource、Effective Scopes、Purpose/Context、Policy Version、Grants/Denies。

输出：Allow/Deny、Decision ID、Reason Code、义务（脱敏、只读、过期时间）和决策时间。拒绝不得超出策略允许范围泄露受保护对象是否存在或其内容。

Domain Validation 另行返回 Scope 未解析、父级不兼容、缺少 Environment Scope、禁止跨 Scope 引用或 Scope 状态无效等结果。语义合法的对象仍可能被授权系统拒绝。

## 9. Scope 解析工作流

```mermaid
flowchart TD
 A[Ingress、读取、修改] --> B[认证 Actor]
 B --> C[解析类型化 Scope 引用]
 C --> D{Scope 是否有效且兼容？}
 D -->|否| E[拒绝并返回 Scope 错误]
 D -->|是| F[加载当前 Permission Policy]
 F --> G{是否允许该 Action？}
 G -->|否| H[拒绝且不泄露受保护信息]
 G -->|是| I[执行前授权决策审计 MUST 成功写入]
 I -->|审计写入失败| H2[拒绝 AUDIT_UNAVAILABLE；零下游执行]
 I -->|审计写入成功| J[进入 VALIDATED；执行并应用 Scope 过滤]
 J --> K[执行后结果审计]
```

执行前授权决策审计 MUST 在请求进入 `VALIDATED` 或任何下游执行开始之前成功持久写入。若该审计写入失败，请求 MUST 以 `AUDIT_UNAVAILABLE` fail-closed 拒绝；不得发生受保护操作、应用 Scope 过滤的执行或任何下游副作用。只有审计成功后，请求才可进入 `VALIDATED` 并执行 Scope 过滤。独立的执行后结果审计负责记录执行结果。每个异步操作在实际执行时都必须重新授权。Scope 解析和 Permission 评估不得简化为隐式 Tenant ID 检查。

## 10. 数据所有权与一致性

Memory 的所有权必须归属于一个明确指定的所有权 Scope，不得直接根据创建或修改它的 Actor 身份推断。用户来源信息可以关联到 User Scope，但只有通过 I/H 建立的已认证 Principal-to-Scope 绑定才具有权威性。Project 资产由适用的项目权威策略治理。Agent 和 Agent Instance Scope 标识 Workload 命名空间，不会自动拥有规范 Memory。Task、Session 和 Environment Scope 用于限定适用性，除非权威资源契约明确指定其所有权角色。Brain 继续负责其规范身份/版本和受管 Context 权威。Environment Adapter 提供观察，不提供保留策略权威。Evidence 来源的策略可以比派生 Memory 更严格。

规范资产必须分别保留指定的所有权 Scope 和适用性引用。Grant 由 Governance 独立治理并带有版本；撤销影响未来操作，并触发非授权数据/上下文/索引缓存（non-authorization data/context/index caches）的协调，但不得改写历史所有权。此处的缓存 MUST NOT 被理解为 Phase 1 允许跨请求授权决策缓存。共享不得静默转移所有权。父 Scope 引用不建立隐式成员资格、Permission 继承或所有者权威。

## 11. 并发、幂等与故障

Scope/Grant 修改必须带版本。操作的决策上下文包含 Policy/Grant Version。长时间运行任务在不可逆阶段前重新检查。如果操作期间策略变化，Worker 必须暂停或 Fail-closed，并记录可恢复状态。

Idempotency Key 的范围由 Actor、Operation、Resource 和相关 Scope 确定。Permission Service 故障时，受保护读写必须 Fail-closed。**Phase 1 缓存规则：** Phase 1 不得启用任何跨请求授权缓存，无论是否具有显式撤销绑定。所有授权缓存语义（包括显式撤销绑定与撤销 SLA）统一延后至 Phase 2；不得进行隐式缓存、回退或静默降级（见 §16）。

## 12. 安全与隔离约束

- 默认拒绝。
- 永远不要从 Display String 或模型生成文本推断 Scope。
- 不允许隐式跨 User/Environment Join。
- 在排序、聚合和可能泄露数据的结果计数之前应用 Scope 过滤。
- 独立授权 Evidence 和 Provenance 引用。
- Agent 提供的 Scope 声明在 Adapter/Gateway 认证并解析之前均不可信。
- Memory 内容不能修改 Policy 或自行授予访问权。
- 日志/指标不得包含受保护内容和标识符。
- 撤销/Forget 必须使相关 Context、Working Set、非授权数据/上下文/索引缓存及投影失效。此处的缓存 MUST NOT 被理解为 Phase 1 允许跨请求授权决策缓存。

## 13. 性能与验收

Phase 1 测量授权 p50/p95/p99 延迟、Scope 解析成本和对抗性泄漏测试。Policy Cache 命中/未命中与撤销传播延迟指标仅适用于 Phase 2 及以后；Phase 1 不存在跨请求授权决策缓存，也不建立授权缓存命中率目标或撤销传播 SLA 契约。未授权披露目标为零；不得通过省略过滤来换取性能。

验收：
- 同一个 Agent 在两个 Environment Scope 之间不能跨环境读取 Claim。
- Permission 拒绝必须阻止 Scope 内本来语义合法的操作。
- 一个 Scope 的 Permission 不授权另一个 Scope。
- Evidence 访问必须独立于 Memory 访问进行检查。
- 被撤销的 Grant 阻止未来读取并触发 Context 协调。
- 异步 Worker 重新检查 Permission。
- Scope 有歧义时拒绝，不猜测。
- Scope 组合不能隐式扩大访问权。
- Scope 关闭后阻止普通写入。
- Policy Service 故障必须遵循 Fail-closed。

## 14. 开放决策与接口

- **Phase 2 延后：** 超出 Phase 1 八类 ScopeKind DAG 最小继承契约（§17）的多所有者 Scope 代数。
- **Phase 2 延后：** 完整权限策略 DSL 与 Role/Attribute 语言。
- **Phase 2 延后：** 有界授权缓存语义与撤销 SLA。
- **DECIDED：** 默认拒绝，结合显式共享 Grant 和 Policy Obligation；Scope 类型封闭枚举；显式声明必需维度；绑定来源与有效性，并对缺失或存在歧义的必需领域 Scope 绑定保持未解决语义（未认证调用方拒绝归属 Owner I 和 Owner H 域）。
- Governance 定义 Grant Lifecycle、撤销、审计和保留。
- BMCP/Adapter 定义已认证 Actor 和 Scope 声明；Agent Label 不是可信身份。
- Compiler 将来源/环境 Scope 附加到 Event/Evidence/Claim 提案。
- Runtime/MCM 在 Activation 和 Context Delivery 前执行 Scope 过滤。
## 15. 防回退范围锁定（#3041 -> #3085）

PR #3041 曾试图在 #1866 下收口口岸边界权威绑定与 Scope 层级语义，但因越出 `02-domain-model` 权威边界、将领域定义与下游实现及协议细节耦合，被 Owner B 与 Chief A 驳回并由 PR #3085（#3084）前向回滚。为防止回归，本规范明确将 `02-domain-model/phase-1-domain-model-freeze.md`（第 60–69 行）冻结的全部排除项锁定为 `02-domain-model` 的明确非目标：

- 具体 ID 生成算法（如 UUIDv7 仍不属于领域层冻结范围）。
- BMCP 二进制线格式（`02-domain-model` 排除领域层对 BMCP 二进制线帧的耦合；这与 `08-bmcp-protocol` 在 #3122 中冻结逻辑 `bmcp://` URI 与 MCP 传输边界不冲突）。
- SQLite DDL 与物理表结构。
- 向量索引或图索引结构。
- LLM 或 Embedding 提供商。
- 物理 Forget 与介质擦除语义。
- 权限策略 DSL / 策略语言语法（留待 Phase 2）。
- 分布式多节点共识或多权威联邦（留待 Phase 2）。

## 16. 单请求无状态口岸校验

每条入站口岸请求在进入 `03-memory-brain` 或任何下游领域组件之前，必须通过单请求、严格无状态的三态校验状态机：

`UNBOUND -> VALIDATED | REJECTED`

| 状态 | 进入条件 | 允许转换 | 强制不变量 |
|---|---|---|---|
| `UNBOUND` | 入站请求抵达口岸边界、尚未完成 Scope 解析 | `VALIDATED` 或 `REJECTED` | 处于 `UNBOUND` 时严禁执行任何领域写操作或记忆读取。 |
| `VALIDATED` | 已认证 Principal、合法封闭 `ScopeKind` 绑定、无环 DAG 路径、存在显式 Allow 且零祖先 Deny，且强制审计写入成功 | 请求校验终态（放行执行） | 严格单请求无状态；Phase 1 不得启用任何跨请求授权缓存，无论是否具有显式撤销绑定。 |
| `REJECTED` | 缺失/歧义 `ScopeContext`、未知 `ScopeKind`、非法边、环路、缺失授权、祖先 Deny，或 `VALIDATED` 路径审计写入失败 | 终态（Fail-closed 中止请求） | `03-memory-brain` 严禁推断、默认填充或伪造缺失的 `ScopeContext`。 |

## 17. 八类 ScopeKind DAG 最小继承公理

`ScopeKind` 是严格封闭的 8 类枚举：`User`、`Project`、`Agent`、`Agent Instance`、`Task`、`Session`、`Environment`、`System`。`Tenant` **不是** `ScopeKind`，必须严格通过 `Environment`（`tenant_or_project_scope_id`）表达。

### 17.1 完整 8x8 允许父子 DAG 边表

行表示 **父 `ScopeKind`**，列表示 **子 `ScopeKind`**。全部单元格均已显式定义（0 个未定义单元格）；任何标记为 `Forbidden` 的边必须以 `SCOPE_INVALID` 拒绝。

| 父 \ 子 | User | Project | Agent | Agent Instance | Task | Session | Environment | System |
|---|---|---|---|---|---|---|---|---|
| **User** | Forbidden | Allowed | Allowed | Forbidden | Allowed | Allowed | Forbidden | Forbidden |
| **Project** | Forbidden | Forbidden | Allowed | Forbidden | Allowed | Allowed | Forbidden | Forbidden |
| **Agent** | Forbidden | Forbidden | Forbidden | Allowed | Allowed | Allowed | Forbidden | Forbidden |
| **Agent Instance** | Forbidden | Forbidden | Forbidden | Forbidden | Allowed | Allowed | Forbidden | Forbidden |
| **Task** | Forbidden | Forbidden | Forbidden | Forbidden | Allowed | Allowed | Forbidden | Forbidden |
| **Session** | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden |
| **Environment** | Allowed | Allowed | Allowed | Allowed | Allowed | Allowed | Forbidden | Forbidden |
| **System** | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Allowed | Forbidden |

*同类型 `Task -> Task` 父子边仅允许建立在**不同 `scope_id` 实例**之间（`parent_scope_id != child_scope_id`）。所有类型均严格禁止同一实例自引用（`scope_id == parent_scope_id`）及任何传递环（`A -> ... -> A`），检测到环路必须以 `SCOPE_CYCLE_DETECTED` Fail-closed 拒绝。*

### 17.2 最小继承公理与结构性拒绝

1. **公理 1（默认拒绝 / Deny-by-Default）：** 任何有效祖先路径上均不存在显式 Allow 授权时，必须返回 `SCOPE_DENIED`。
2. **公理 2（显式拒绝天花板 / Explicit Deny Ceiling）：** 任意祖先节点上的显式 Deny 无条件覆盖任意子节点或兄弟路径上的 Allow，必须返回 `SCOPE_DENIED`。
3. **公理 3（多父菱形 / Multi-Parent Diamond）：** 在多父 DAG 菱形结构中，当且仅当至少一条有效祖先路径携带显式 Allow **且** 零条祖先路径携带显式 Deny 时方允许访问。
4. **结构性拒绝：** 父子解析中出现任何环路必须返回 `SCOPE_CYCLE_DETECTED`；任何 `Forbidden` 父子边、缺失必填维度或未注册 `ScopeKind`（包括直接传入 `Tenant`）必须返回 `SCOPE_INVALID`。

### 17.3 继承求值真值表

| 用例 ID | 场景 | 祖先 / 结构输入 | 预期结果 | 错误码 |
|---|---|---|---|---|
| `DAG-TT-01` | 单 Scope 显式 Allow | 合法 `User` Scope，显式 Allow，0 个 Deny | `VALIDATED` | 无 |
| `DAG-TT-02` | 单 Scope 无授权 | 合法 `User` Scope，0 个 Allow，0 个 Deny | `REJECTED` | `SCOPE_DENIED` |
| `DAG-TT-03` | 通过 Environment 绑定 Tenant | `Environment(tenant_or_project_scope_id=T1) -> Project -> Task`，`Project` 显式 Allow，0 个 Deny | `VALIDATED` | 无 |
| `DAG-TT-04` | 直接将 `Tenant` 作为 `ScopeKind` | 直接传入 `scope_kind="Tenant"` | `REJECTED` | `SCOPE_INVALID` |
| `DAG-TT-05` | 多父菱形仅 Allow | `Env -> Project(Allow) -> Task` 且 `Env -> Agent(NoGrant) -> Task`，0 个 Deny | `VALIDATED` | 无 |
| `DAG-TT-06` | 多父菱形 Allow + Deny | `Env -> Project(Allow) -> Task` 且 `Env -> Agent(Deny) -> Task` | `REJECTED` | `SCOPE_DENIED` |
| `DAG-TT-07` | 祖先 Deny 天花板 | `Environment(Deny) -> Project(Allow) -> Task(Allow)` | `REJECTED` | `SCOPE_DENIED` |
| `DAG-TT-08` | 父链环路 | `Task(T1) -> Task(T2) -> Task(T1)` | `REJECTED` | `SCOPE_CYCLE_DETECTED` |
| `DAG-TT-09` | 同 ID 自引用 | `Task(T1) -> Task(T1)`（`parent_scope_id == scope_id`） | `REJECTED` | `SCOPE_CYCLE_DETECTED` |

## 18. Phase 1 静态审计失败规则与负向 Fail-Closed 测试向量

Phase 1 执行零策略语言依赖的静态审计失败规则：

1. **`REJECTED` 路径审计规则：** 确定性拒绝（`SCOPE_DENIED`、`SCOPE_INVALID` 或 `SCOPE_CYCLE_DETECTED`）严格发生在审计写入之前。若随后的审计写入失败，口岸必须保留并返回原始拒绝错误码，且必须递增强制告警指标 `scope_audit_write_failure_total`（严禁静默吞错）。
2. **`VALIDATED` 路径审计规则：** 在向调用方/执行器返回 `VALIDATED` 之前，口岸必须完成强制审计写入。若审计写入失败，口岸必须转入 `REJECTED` 并以 `AUDIT_UNAVAILABLE` Fail-closed 拒绝（零静默放行）。

### 18.1 负向 Fail-Closed 测试向量

| 向量 ID | 故障 / 负向输入 | 预期口岸状态 | 强制错误码与可观测效果 |
|---|---|---|---|
| `SP-NEG-01` | 未注册 `ScopeKind`（如 `Tenant`）、缺失必填 `Environment` 维度或 `Forbidden` 边（`Session -> Task`） | `REJECTED` | `SCOPE_INVALID`；严禁调用下游 `03-memory-brain`。 |
| `SP-NEG-02` | 无授权的合法 Scope，或菱形/祖先存在显式 Deny | `REJECTED` | `SCOPE_DENIED`；不得泄露受保护对象的存在性或内容。 |
| `SP-NEG-03` | 环状 `parent_scope_id` 链（`T1 -> T2 -> T1`） | `REJECTED` | `SCOPE_CYCLE_DETECTED`；立即终止遍历，杜绝无限递归。 |
| `SP-NEG-04` | 请求通过 Scope/Permission 校验（`VALIDATED` 路径），但强制审计写入返回 I/O 错误 | `REJECTED` | `AUDIT_UNAVAILABLE`；Fail-closed 拒绝，零静默放行、零下游执行。 |
| `SP-NEG-05` | 请求因 `SCOPE_DENIED` 被拒绝（`REJECTED` 路径），且随后审计写入返回 I/O 错误 | `REJECTED` | 保留原始 `SCOPE_DENIED` 错误码（不得覆盖），并递增强制告警指标 `scope_audit_write_failure_total`。 |
