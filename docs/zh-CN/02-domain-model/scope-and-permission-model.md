---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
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
- 源版本：2e3d67e15130083fc10fd998cf1ab00ec6d08e8a
- 对应英文：[Scope and Permission Model](../../en/02-domain-model/scope-and-permission-model.md)
- 状态：Under-Review（与 frontmatter `decision_status: Under-Review` 一致；分离与隔离、`ScopeRef` 非凭证语义、单一所有权、禁止隐式继承及无状态 `UNBOUND -> VALIDATED | REJECTED` 领域结构校验已与 `09-security-governance` 及不变量 `I-13` 语义收敛、正式 Owner B + Chief A 核准待定；策略语言与角色/属性模型、Issuer 联邦及外部 I/H Owner 批准为 OPEN）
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
- parent_scope_ids：可选去重直接父 `scope_id` 集合（0 个、1 个或多个），用于表达受 §17.1 校验的结构性 Scope DAG 边；单父 Scope 可（MAY）暴露简写别名 `parent_scope_id`（等价于单元素 `parent_scope_ids = [parent_scope_id]`），两者同时出现在载荷中时必须（MUST）保持一致（`parent_scope_id` 属于 `parent_scope_ids`，且对于菱形 DAG 等多父拓扑以 `parent_scope_ids` 为权威）；
- namespace_key：稳定不透明区分符；
- status：active、suspended、closed、revoked；
- created_at 和可选 closed_at；
- policy_ref：Governance 策略选择器。

**结构层级校验：** `Scope.parent_scope_ids` 中的每个值都必须（MUST）唯一解析到一个已注册的 `Scope` 实体。每条父子边都必须（MUST）符合 §17.1 矩阵；自引用边和传递环必须 fail-closed（`SCOPE_CYCLE_DETECTED`），悬空引用、格式错误的标识符和禁止的边必须 fail-closed（`SCOPE_INVALID`）。DAG 构建、父级/祖先遍历、环检测及任何结构层级求值只能（MUST）基于 `Scope.parent_scope_ids`（或与之保持一致的单父别名 `parent_scope_id`）执行。

**领域对象上下文绑定：** `scope_refs` 是附着于领域对象/记录（例如 Claim、Event 和 Memory）的独立字段，用于将对象绑定到一个或多个适用性/上下文 `Scope` 实体。`scope_refs` 指定的每个 `scope_id` 都必须（MUST）唯一解析到一个有效且已注册的 `Scope` 实体；无法解析、悬空、有歧义或无效的引用必须 fail-closed，不得（MUST NOT）忽略、视为通配符或部分接受。绑定必须根据被引用 Scope 的身份和声明类型进行校验；action/resource 的必需维度规则仍须在本节显式声明。

**映射边界：** `scope_refs` 是领域对象到 Scope 实体的引用，不是结构性父边。不得（MUST NOT）将其插入、推断为或沿其遍历 `Scope.parent_scope_ids`。领域对象可以通过 `scope_refs` 引用 Environment Scope，以满足必需的 Environment 上下文维度，而无需将该 Environment Scope 设为结构性父级。如果确实存在层级关系，必须（MUST）通过独立的显式 `parent_scope_ids` 边表达，并通过 §17.1 校验。Scope 层级遍历、DAG 无环性及祖先/后代求值绝不得（MUST NEVER）使用 `scope_refs`。

Agent Scope 在此基础上增加 agent_id、可选 agent_instance_id、Owner Scope 和 Policy。Environment Scope 绑定 environment_kind、environment_identity、Tenant/Project Parent、必填非空 environment_version（缺失、为空或未版本化时必须以 UNVERSIONED_ENVIRONMENT_SCOPE Fail-Closed 拒绝）和 Status。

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

3. **Scope 身份。** Scope 是稳定的命名空间/适用性身份，由不透明 `scope_id`、已注册的 `scope_kind` 和命名空间区分符确定。Scope 身份不等同于 Principal 身份。`owner_ref` 和 `parent_scope_ids`（含单父简写 `parent_scope_id`）是结构化领域引用；它们本身不确立 Principal 身份、所有权权威、Grant 或 Permission 继承。

4. **单一 Memory 所有权边界。** 每个规范 Memory 在其已声明的 Scope 引用中必须（MUST）具有且仅具有一个明确指定的所有权 Scope。所有权角色必须（MUST）由适用的领域/资源契约显式解析。缺失或存在歧义的所有权指定必须（MUST）保持未解决，不得（MUST NOT）通过推断补齐。其他 Scope 引用表达适用性或上下文约束，不得（MUST NOT）静默成为额外所有者。这是一项领域语义绑定规则，不代表批准新增物理存储字段或 DDL。

5. **Scope 类型解释。**
   - User Scope 标识用户命名空间；本节不定义或确立其与已认证 Principal 的绑定关系。
   - Project Scope 标识项目命名空间；项目所有权和管理权归属适用的治理域。
   - Agent 和 Agent Instance Scope 标识 Workload 命名空间。仅凭其存在或活动状态，不会将 Agent 或 Workload 指定为规范 Memory 的所有者。
   - Task、Session 和 Environment Scope 限定适用性与上下文；不会仅因出现在 `scope_refs` 中就将其视为 Memory 所有者。
   - System Scope 标识由 Brain 治理的操作元数据；仅凭命名空间成员资格，不得将 Agent 指定为其所有者。

6. **禁止隐式继承。** 父子 Scope 关系不携带任何隐式所有权、成员资格、Grant 或 Permission 继承。父子关系不得（MUST NOT）转移或扩大授权（MUST NOT transfer or broaden authorization），以防止权限渗透（privilege bleed-through）。子 Scope 不能超出其显式授权扩大领域适用性、所有权边界或访问权。跨 Scope 引用和共享必须（MUST）保留适用的来源侧所有权及目标侧领域绑定，并在 Owner I 域下分别独立校验来源侧权威与目标侧授权。

7. **共享不转移所有权。** 共享需要具有明确指定的来源所有权 Scope、接收方 Scope、声明的目的/操作，以及适用的 Grant 和生命周期引用。共享不得改变规范 Memory 的所有权 Scope。Grant 的签发、授权、过期、撤销和审计执行仍归属其对应的治理与安全域负责。

8. **领域绑定完整性。** 每个规范 Memory 必须（MUST）具有可显式解析的所有权 Scope。每个 action/resource class 必须（MUST）显式声明其必需的领域 Scope 维度。不得（MUST NOT）从 required Scope 集合推断必需维度。每个 Scope 绑定必须（MUST）携带适用的来源和有效性信息。缺失、存在歧义、不兼容或其他无法解析的必需领域 Scope 绑定必须（MUST）保持未解决，不得（MUST NOT）视为有效领域绑定。本规则仅涉及领域模型验证；认证状态、Principal 确立及未认证调用方拒绝机制完全归属 Owner I 和 Owner H 域管理。

**Phase 1 / Phase 2 边界：** Phase 1 定义 §17 中的最小领域 Scope 和 DAG 结构契约，以及上述单一所有权 Scope 和显式必需维度规则。完整多所有者 Scope 语义和 Issuer 联邦仍属于 Phase 2 演进事项。Principal 安全身份、传输认证、授权执行和委托语义不由本节重新定义或推迟；其定义权分别归属 Owner I 和 Owner H。

**DECIDED（领域 Scope 绑定）：** 每个 action/resource class 必须（MUST）显式声明必需的领域 Scope 维度，不得（MUST NOT）从 required Scope 集合推断。每个领域 Scope 绑定必须（MUST）携带来源和有效性信息。缺失或存在歧义的必需领域 Scope 绑定必须（MUST）保持未解决，不得（MUST NOT）作为有效领域绑定接受。本决策不确立认证失败拒绝规则，也不替代 Owner I 的安全规范或 Owner H 的传输规范。

**DECIDED — `ScopeRef` 非凭证语义：** 调用方提供的 `ScopeRef` 仅用于标识目标领域命名空间，不得（MUST NOT）作为认证或授权证明。

**信息性交叉引用（端口边界凭证执行）：** 核心子系统边界端口（EventStore、Storage、Context、Compiler、Runtime/MCM）上已认证 `Principal`、`Capability` 及适用 `Delegation` 凭证的运行时校验，以及缺失、未验证或不匹配权威凭证时的 fail-closed `DENY` 执行，完全归属 `09-security-governance`（Owner I；见 `09-security-governance/principal-actor-and-authorization-contract.md` §1.2、`09-security-governance/scope-and-revocation-policy.md` §§3、6 及不变量 `I-13`）与 `08-bmcp-protocol`（Owner H）治理。

**DECIDED — Scope 继承与所有权：** 父子 Scope 关系不携带任何隐式权限继承，且不得（MUST NOT）转移或扩大授权（MUST NOT transfer or broaden authorization）。每个规范 Memory 资产必须（MUST）归属于且仅归属于一个显式所有权 Scope。多方协作必须（MUST）通过显式 Governance Grant 实现，而不得使用存在歧义的多所有者 Scope。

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

**信息性交叉引用（运行时求值、执行与撤销）：** 运行时策略求值裁决——包括默认拒绝处置（缺少显式授权时返回 `SCOPE_DENIED`）、显式授权解析、祖先 `Deny` 天花板（`SCOPE_DENIED` 无条件覆盖任何子/后代显式 `Allow`，含多父菱形 DAG）与撤销语义——均由 `09-security-governance`（Owner I；参见 `09-security-governance/scope-and-revocation-policy.md` §2.2 / `DAG-TT-07` 与 `09-security-governance/principal-actor-and-authorization-contract.md`）独占拥有并治理，不作为 `02-domain-model` 签发的规范性要求。完整策略 DSL 语法留待 Phase 2。

在概念边界上，覆盖 Ingress、Canonical Read、Evidence/Source 解引用、修改与 Lifecycle Transition、Activation/Context Delivery、Export/Share/Forget/Audit 以及异步 Worker 重新执行等时点的运行时权限执行与撤销复核，均归属 `09-security-governance`（Owner I；参见 `09-security-governance/scope-and-revocation-policy.md` §3–§5）治理。排队任务先前获得授权，本身不构成领域层对执行时权限的保证。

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

Domain Validation 另行返回 Scope 未解析、父级不兼容、缺少 Environment Scope、未版本化 Environment Scope（UNVERSIONED_ENVIRONMENT_SCOPE）、禁止跨 Scope 引用或 Scope 状态无效等结果。语义合法的对象仍可能被授权系统拒绝。

## 9. Scope 解析工作流

```mermaid
flowchart TD
 A[携带显式 ScopeContext 的操作] --> B[解析类型化 Scope 引用]
 B --> C{Scope 是否有效且满足 DAG 兼容？}
 C -->|否| D[领域结构性拒绝]
 C -->|是| E[将已校验 ScopeContext 移交 Owner H/I 授权与执行门禁]
```

**信息性交叉引用（认证、策略评估与执行门禁）：** Actor 认证、运行时策略加载、Allow/Deny 评估、执行前与执行后授权决策审计、审计 Sink 失败处置及运行时执行门禁均独占归属于 `08-bmcp-protocol`（Owner H）与 `09-security-governance`（Owner I；参见 `09-security-governance/scope-and-revocation-policy.md` §6 及 §6.1）。在 `02-domain-model` 边界内，所有操作均需显式解析类型化 Scope 引用，且 Scope 解析 MUST NOT 简化为隐式 Tenant ID 检查。

## 10. 数据所有权与一致性

Memory 的所有权必须归属于一个明确指定的所有权 Scope，不得直接根据创建或修改它的 Actor 身份推断。用户来源信息可以关联到 User Scope，但只有通过 I/H 建立的已认证 Principal-to-Scope 绑定才具有权威性。Project 资产由适用的项目权威策略治理。Agent 和 Agent Instance Scope 标识 Workload 命名空间，不会自动拥有规范 Memory。Task、Session 和 Environment Scope 用于限定适用性，除非权威资源契约明确指定其所有权角色。Brain 继续负责其规范身份/版本和受管 Context 权威。Environment Adapter 提供观察，不提供保留策略权威。Evidence 来源的策略可以比派生 Memory 更严格。

规范资产必须分别保留指定的所有权 Scope 和适用性引用。Grant 由 Governance 独立治理并带有版本，Grant 变更不得改写历史所有权。共享不得静默转移所有权。父 Scope 引用不建立隐式成员资格、Permission 继承或所有者权威。**信息性交叉引用（撤销与缓存协调）：** 运行时撤销执行、跨请求授权决策缓存及下游数据/上下文/索引缓存协调均由 `09-security-governance`（Owner I；参见 `09-security-governance/scope-and-revocation-policy.md` §14 及下文 §16）独占治理，并由 Brain/MCM 运行时组件执行。

## 11. 并发、幂等与故障

Scope 与 Grant 定义均带版本，操作携带显式声明的 Scope 与 Policy/Grant 版本上下文。Idempotency Key 的范围由 Actor、Operation、Resource 和相关 Scope 确定。

**信息性交叉引用（运行时复检、故障与授权缓存）：** 在 Grant/授权撤销、`PermissionEpoch` 递增或 Forget Fence 激活时缓存授权决策的立即 fail-closed 失效（确保过期缓存决策不得授权写入或受保护读取），以及长时间运行任务的权限复检、操作期间策略变更时的 Worker 暂停/Fail-closed 处置、Permission Service 的 fail-closed 处置、跨请求授权缓存、决策租约撤销绑定、具体缓存 TTL 与撤销 SLA，均独占归属于 `09-security-governance`（Owner I；参见 `09-security-governance/scope-and-revocation-policy.md` §§3、4.1、6、14 及不变量 `I-13`）与 `08-bmcp-protocol`（Owner H），并由运行时/MCM 组件执行，详见 §16。

## 12. 安全与隔离约束

- **信息性交叉引用（默认拒绝策略求值）：** 运行时默认拒绝授权求值与显式 Grant 解析均由 Owner I 在 `09-security-governance/scope-and-revocation-policy.md` 中独占治理（详见上文 §6）。
- 永远不要从 Display String 或模型生成文本推断 Scope。
- 不允许隐式跨 User/Environment Join。
- 在排序、聚合和可能泄露数据的结果计数之前应用 Scope 过滤。
- 独立授权 Evidence 和 Provenance 引用。
- Agent 提供的 Scope 声明在 Adapter/Gateway 认证并解析之前均不可信。
- Memory 内容不能修改 Policy 或自行授予访问权。
- 日志/指标不得包含受保护内容和标识符。
- **信息性交叉引用（撤销与 Forget 传播）：** 撤销或 Forget 触发的 Context、Working Set、缓存、投影及跨请求授权决策失效均由 Owner I 在 `09-security-governance/scope-and-revocation-policy.md` §14 独占治理，并由运行时/MCM 执行。

## 13. 性能与验收

在领域模型边界内度量 Scope 解析成本与对抗性结构隔离测试。运行时授权延迟、策略缓存/租约命中率指标、撤销传播 SLA、异步 Worker 权限复检及 Policy Service fail-closed 验收标准均由 `09-security-governance`（Owner I；参见 `09-security-governance/scope-and-revocation-policy.md` §14）独占治理。未授权披露目标为零；不得通过省略 Scope 过滤来换取性能。

验收：
- 同一个 Agent 在两个 Environment Scope 之间不能跨环境读取 Claim。
- Permission 拒绝必须阻止 Scope 内本来语义合法的操作。
- 一个 Scope 的 Permission 不授权另一个 Scope。
- Evidence 访问必须独立于 Memory 访问进行检查。
- Scope 有歧义时拒绝，不猜测。
- Scope 组合不能隐式扩大访问权。
- Scope 关闭后阻止普通写入。

## 14. 开放决策与接口

- **Phase 2 延后 / Phase 1 候选作用域代数（Stage-2 双向回链至 `02-domain-model/formal-scope-composition-algebra-contract.md`）：** 多所有者共享作用域代数（`2 <= |owner_ids| <= max_co_owners_per_shared_scope [TO_VALIDATE]`，§2 `MultiOwnerSharedScopeCompositionContract`）延后至 Phase 2；虽然 Phase 1 基线（§5.1 与下文 §14）已确立资产级单一所有权、严格 `ScopeRef ≠ Grant` 隔离以及 Phase 1 八类 ScopeKind DAG 结构契约（§17），但 `02-domain-model/formal-scope-composition-algebra-contract.md` §§1–3（`Under-Review` / `Candidate`）中的形式化 `ScopeTuple` 代数规则（涵盖 Phase 1 单一所有权基数 `|owner_ids| == 1`、仅收窄交半格组合 `⊓` 与必选 `environment_version` 的 `UNVERSIONED_ENVIRONMENT_SCOPE` Fail-Closed）均作为与 `02-domain-model/phase-1-domain-model-freeze.md` §7 对齐的 Phase 1 目标候选规范，在正式冻结与 ADR 签批前 `02-domain-model/phase-1-domain-model-freeze.md` §7 仍保持 `Scope algebra：OPEN`。
- **Phase 2 延后：** 完整权限策略 DSL 与 Role/Attribute 语言。
- **委派给 Owner I（`09-security-governance`）与 Owner H（`08-bmcp-protocol`）：** 运行时端口边界凭证校验（`Principal`/`Capability`/`Delegation`）与 fail-closed `DENY` 执行、撤销/`PermissionEpoch` 递增/Forget Fence 激活时的缓存授权 fail-closed 失效、具体缓存 TTL、决策租约机制与撤销传播 SLA（参见 `09-security-governance/principal-actor-and-authorization-contract.md` §1.2、`09-security-governance/scope-and-revocation-policy.md` §§3、4.1、6、14 及不变量 `I-13`）。
- **DECIDED：** 显式共享 Grant 与 Policy Obligation（运行时默认拒绝授权求值委派给 Owner I）；Scope 类型封闭枚举；显式声明必需维度；绑定来源与有效性，并对缺失或存在歧义的必需领域 Scope 绑定保持未解决语义（未认证调用方传输层拒绝执行归属 Owner I 和 Owner H 域）。
- **DECIDED：** `ScopeRef` 仅标识目标领域命名空间，不得（MUST NOT）作为认证或授权证明。
- **DECIDED：** 父子 Scope 不存在任何隐式权限继承，且不得（MUST NOT）转移或扩大授权（MUST NOT transfer or broaden authorization）；每个规范 Memory 资产具有且仅具有一个显式所有权 Scope；多方协作必须使用显式 Governance Grant。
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

## 16. `ScopeContext` 领域边界与无状态口岸边界校验（`UNBOUND -> VALIDATED | REJECTED`）

在 `02-domain-model` 权威边界内，所有带 Scope 的领域操作均要求携带显式且结构合法的 `ScopeContext`，包含已注册的封闭 `ScopeKind`、显式必需维度与无环父子绑定（§17）。

- **单请求无状态结构校验契约（`UNBOUND -> VALIDATED | REJECTED`）：** 每个入站请求均以 `UNBOUND` 状态进入领域侧 `ScopeContext` 结构校验，并按单请求无状态转移为 `VALIDATED`（全部类型化 `Scope` 引用可解析、含 `Environment` 在内的必需维度齐全且带版本、§17.1 DAG 边合法且无环）或 `REJECTED`（`SCOPE_INVALID`、`SCOPE_CYCLE_DETECTED` 或 `UNVERSIONED_ENVIRONMENT_SCOPE`）。领域结构校验严格按请求执行，不确立授权结论或跨请求有效性。
- **领域必填不变量（`03-memory-brain` 边界）：** `03-memory-brain` 严禁隐式推断、默认填充或伪造缺失或存在歧义的 `ScopeContext`。停留在 `UNBOUND` 或转移为 `REJECTED` 的请求不得进入领域执行。
- **信息性交叉引用（运行时口岸流、缓存与审计前置阻断）：** 完整授权状态机的运行时执行（`UNBOUND -> VALIDATED | REJECTED`，含提交/披露前强制 `VALIDATED -> REJECTED` 复检）、默认拒绝与祖先拒绝执行（`SCOPE_DENIED`）、跨请求授权缓存/决策租约裁决以及执行前审计前置阻断执行规则（`AUDIT_UNAVAILABLE`）均超出 `02-domain-model` 权威范围，独占委托给 `09-security-governance`（Owner I；参见 `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`、`09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md` 与 `09-security-governance/scope-and-revocation-policy.md`）与 `08-bmcp-protocol`（Owner H；参见 `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md`）。

## 17. 八类 ScopeKind 封闭枚举与结构性 DAG 约束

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

*`parent_scope_ids` 中的同类型 `Task -> Task` 父子边仅允许建立在**不同 `scope_id` 实例**之间（`parent_scope_id != child_scope_id`）。所有类型均严格禁止同一实例自引用（`scope_id` 属于 `parent_scope_ids`）及任何跨 `parent_scope_ids` 的传递环（`A -> ... -> A`），检测到环路必须以 `SCOPE_CYCLE_DETECTED` Fail-closed 拒绝。*

### 17.2 结构性拒绝约束与禁止隐式继承边界

- **结构性拒绝（归属 `02-domain-model`）：** 父子解析中出现任何环路或自引用，必须在结构层以 `SCOPE_CYCLE_DETECTED` 拒绝；任何 `Forbidden` 父子边、缺失必填 `Environment` 维度或未注册 `ScopeKind`（包括直接传入 `Tenant`），必须在结构层以 `SCOPE_INVALID` 拒绝。
- **DECIDED — 禁止隐式父/子 Scope 权限继承：** §17.1 中的合法父子 DAG 边仅表达结构性命名空间包含关系，不得（MUST NOT）转移或扩大授权（MUST NOT transfer or broaden authorization）。祖先 `Allow` 授权不得（MUST NOT）隐式向下继承至子 Scope；任何跨父子 Scope 的授权均须遵循 §5.1 与不变量 `I-13`，在 `09-security-governance`（Owner I）下经显式策略/Grant 求值。
- **信息性交叉引用（运行时策略求值与 `SCOPE_DENIED`）：** 运行时策略求值规则——包括默认拒绝（无显式授权时返回 `SCOPE_DENIED`）、显式 Grant 解析与显式祖先 `Deny` 天花板（单路径或多父菱形 DAG 下均以 `SCOPE_DENIED` 覆盖任何后代 `Allow`）——由 `09-security-governance`（Owner I；参见 `09-security-governance/scope-and-revocation-policy.md` §2.2 / `DAG-TT-07`）独占拥有，并受上述禁止隐式继承边界约束。

### 17.3 结构兼容性真值表（领域边界）

下表冻结纯 `02-domain-model` 在单 Scope、经 `Environment` 承载 `Tenant`、多父菱形 DAG 以及环路绑定下的结构兼容性判定。运行时授权求值真值表（`Allow`/`Deny`、默认拒绝、祖先拒绝天花板）由 `09-security-governance/scope-and-revocation-policy.md`（Owner I）独占拥有并维护，且不得（MUST NOT）在 §17.1 DAG 边上引入隐式祖先 `Allow` 向下继承。

| 用例 ID | 结构拓扑 / 绑定输入 | 领域结构判定 | 结构性依据 |
|---|---|---|---|
| `SP-STR-01` | 领域对象绑定单一 `User` 或 `Project` Scope，并通过 `scope_refs` 绑定必需的 `Environment` 上下文；每个被引用 ID 均解析为有效 Scope 实体 | `VALIDATED`（结构合法） | 领域对象引用独立解析；任何 Scope 层级仅通过 `Scope.parent_scope_ids` 单独校验 |
| `SP-STR-02` | 通过 `Environment`（`tenant_or_project_scope_id`）表达 `Tenant` | `VALIDATED`（结构合法） | 满足 §3 第 2 条（`Tenant` 不是独立 `ScopeKind`） |
| `SP-STR-03` | 直接传入裸 `ScopeKind = Tenant` | `SCOPE_INVALID` | 属于封闭 8 类枚举之外的未注册类型 |
| `SP-STR-04` | 经 §4 `parent_scope_ids` 表达的多父菱形 DAG（`Task.parent_scope_ids = [Project, Agent]`、`Project.parent_scope_ids = [Environment]`、`Agent.parent_scope_ids = [Environment]`；`scope_id` 互异） | `VALIDATED`（结构合法，零隐式授权） | §17.1 中所有边均 Allowed 且在 §4 `parent_scope_ids` 下无环；运行时 `Allow`/`Deny` 委托 Owner I |
| `SP-STR-05` | `Task(T1) -> Task(T2)`（`T1 != T2`）对比 `Task(T1) -> Task(T1)` | `T1 -> T2`：`VALIDATED`；`T1 -> T1`：`SCOPE_CYCLE_DETECTED` | 同类型 `Task -> Task` 边必须使用不同 `scope_id` 实例 |

## 18. 纯领域结构负向向量（审计 Sink 失败规则已委托）

**信息性交叉引用（审计 Sink I/O 失败处置与告警指标）：** 运行时审计 Sink I/O 失败处置顺序、审计不可用错误码以及运维告警/指标定义均超出 `02-domain-model` 权威范围，独占委托给 `09-security-governance`（Owner I；参见 `09-security-governance/scope-and-revocation-policy.md` §6 与 `09-security-governance/principal-actor-and-authorization-contract.md`）。`02-domain-model` 不对运行时审计 Sink 错误处置或可观测性指标名称签发任何规范性要求。

### 18.1 纯领域结构负向向量

| 向量 ID | 结构性故障 / 负向输入 | 预期结构性结果 |
|---|---|---|
| `SP-NEG-01` | 未注册 `ScopeKind`（如直接传入 `Tenant`）、缺失必填 `Environment` 维度或 `Forbidden` 父子边（`Session -> Task`） | 结构性拒绝（`SCOPE_INVALID`）；非法 Scope 在进入领域 Scope 解析输出前即被结构性拒绝（运行时下游执行阻断委托给 Owner I/H）。 |
| `SP-NEG-02` | *（已委托 Owner I）* `VALIDATED` 或 `REJECTED` 路径上的运行时审计 Sink I/O 失败 | 由 `09-security-governance/scope-and-revocation-policy.md` §6.1 独占规范：`VALIDATED` 路径执行前审计失败转为 `REJECTED` 并返回 `AUDIT_UNAVAILABLE`（失败闭锁、零静默放行）；`REJECTED` 路径审计失败保留原始拒绝错误码（如 `SCOPE_DENIED`、`SCOPE_INVALID` 或 `SCOPE_CYCLE_DETECTED`；禁止掩盖）并递增强制失败指标 `scope_audit_write_failure_total`。 |
| `SP-NEG-03` | 环状 `parent_scope_ids` / `parent_scope_id` 链（`T1 -> T2 -> T1`）或同 ID 自引用（`T1 -> T1`） | 结构性拒绝（`SCOPE_CYCLE_DETECTED`）；立即终止遍历，杜绝无限递归。 |
| `DM-SP-NEG-04` | `03-memory-brain` 入口边界缺失或存在歧义的 `ScopeContext` | 结构性拒绝（`UNBOUND -> REJECTED`，`SCOPE_INVALID`）；`03-memory-brain` 不得（MUST NOT）推断、默认填充或伪造 `ScopeContext`。 |
