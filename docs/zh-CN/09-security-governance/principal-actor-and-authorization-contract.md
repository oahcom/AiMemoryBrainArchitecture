---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "上一版 Approved 元数据标记没有对应的批准记录。本文件作为非规范性双语镜像维护，不主张已经获得批准。"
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
    canonical_scope: "security-governance/principal-actor-authorization bilingual mirror"
    canonical_scope_id: "security-governance/principal-actor-authorization"
    canonical_scope_keywords:
      - security-governance
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/principal-actor-and-authorization-contract.md"
---
# Principal、ActorRef 与授权契约

- Owner：Session I
- 文档角色：Informative 双语架构镜像。
- Canonical 权威来源：[根目录 Principal、ActorRef 与授权契约](../../../09-security-governance/principal-actor-and-authorization-contract.md)。

## 1. 权威来源与决策状态

本文描述 Principal、ActorRef、Issuer 信任、ProducerIdentity、委派、Scope 绑定和授权决策的安全语义。

根目录契约是唯一 Canonical 来源。本镜像以中文表达相同的架构语义，不构成独立的规范性权威来源。

以下 Phase 1 决策继续具有约束力：

- **DECIDED（Phase 1）：** ActorRef 和 ScopeRef 使用稳定的强类型领域引用及其既定引用语义。
- **DECIDED（Phase 1）：** PermissionEpoch 必须进行单调校验，必须拒绝 Epoch 回退。
- **DECIDED（Phase 1）：** 授权决策必须使用当前有效 Epoch。旧 Epoch、过期授权和本地缓存不得覆盖当前权威授权状态。
- **CANDIDATE（Phase 2）：** 外部身份联邦、凭证格式、密钥轮换、跨域信任和部署一致性 SLA 属于未来演进事项，不阻塞 Phase 1 基线。

相关依赖：INT-P0-02、INT-P1-03、INT-P1-04、INT-X-03 和 INT-X-06。

## 2. 身份模型

### 2.1 Principal

Principal 是由经过认证的 Issuer 建立的稳定、不透明的安全主体。

支持的概念主体类别包括：

- `human`：用户或管理员；
- `agent`：逻辑 Agent 身份；
- `agent_instance`：正在运行或已配置的 Agent 实例；
- `service`：子系统或服务工作负载；
- `adapter`：已注册的 Adapter 实例；
- `external_recipient`：明确注册的下游处理方或副本接收方。

Principal 标识符必须由 Issuer 和租户/安全域进行命名空间限定。

显示名称、电子邮件地址、模型名称、用户提供的标识符和载荷声明只是描述性数据，不能证明身份。

Principal 标识符一旦退役，不得重新分配。

### 2.2 ActorRef

ActorRef 标识执行某项特定操作的 Principal，并保留完整的授权链。

ActorRef 是强类型领域引用，不是 bearer 凭证、认证令牌，也不能替代传输认证。

其逻辑信息可以包括：

- Principal 引用；
- Issuer 引用；
- 认证上下文引用；
- 可选的 ProducerIdentity 引用；
- 可选的委派链引用；
- 可选的 acting-for Principal 引用；
- 认证时间；
- 认证强度。

上述字段表达语义，不规定线上的编码格式。

职责边界如下：

- B 负责跨域强类型引用的含义和稳定引用规则。
- I 定义有效 ActorRef 必须满足的安全断言。
- H 将经过认证的传输主体绑定到具体操作。
- E、D、F、G 不得接受调用方自行构造的 ActorRef 作为认证证明。

### 2.3 ProducerIdentity

ProducerIdentity 将源生产者绑定到以下信息：

- 经过认证的 Principal 和 Issuer；
- 已注册的生产者/应用身份；
- 适用时的实例或工作负载身份；
- 凭证/密钥标识符及其有效期；
- 声明的源类型和允许的事件族；
- 租户/安全域；
- 撤销状态和凭证 Epoch。

遥测字段 `producer_id` 是载荷级引用，必须与经过认证的 ProducerIdentity 匹配或解析到该身份。

如果不匹配，必须拒绝请求并记录安全审计，不得信任载荷声明的身份。

H 负责传输提取和绑定机制。I 负责政策和信任注册表语义。

### 2.4 Issuer 与信任

只有在相关租户、受众、凭证类型和时间范围内，信任配置均处于有效状态的 Issuer 才能被接受。

Issuer 信任必须显式配置，默认不得传递继承。

经批准的信任配置如果支持密钥轮换，则必须明确密钥标识符、适用的重叠窗口、撤销机制和审计能力。

以下情况必须 fail-closed：

- 未知 Issuer；
- 未知密钥；
- 签名无效；
- 受众不匹配；
- 凭证已过期或尚未生效；
- 凭证已撤销。

## 3. Scope 绑定

请求必须携带已经解析的 Scope 元组，而不是调用方任意提供的字符串列表。

逻辑维度为：

`ScopeBinding = (tenant, user, project, agent, agent_instance, task, session, environment)`

**DECIDED（Phase 1）：**

每个 action/resource 类别必须显式声明所需维度。

不得根据所需 Scope 集合、目标构造参数或调用方提供的 Scope 列表推断必需维度。

声明为依赖环境的资源类别必须包含 `environment` 维度。

必需维度声明或绑定缺失、未声明或存在歧义时，必须返回 DENY 或 INDETERMINATE。缺失维度不得被视为通配符。

| 维度 | 含义 | 绑定来源 |
|---|---|---|
| tenant | 安全与管理边界 | 经过认证的租户成员关系 |
| user | 数据主体或用户拥有的分区 | 经过认证的主体或显式授权 |
| project | 项目命名空间 | 已注册的项目成员关系 |
| agent | 逻辑 Agent 命名空间 | 已注册的 Agent Principal |
| agent_instance | 具体 Agent 运行时身份 | 经过认证的工作负载/实例凭证 |
| task | 任务隔离 | Brain 签发或经过认证的 Agent 任务绑定 |
| session | 会话隔离 | 经过认证且具有过期时间的会话绑定 |
| environment | 世界、存档、模拟环境或租户环境 | 权威 Environment 注册表或经过认证的环境适配器 |

**DECIDED（Phase 1）：**

该元组是一组携带来源证明和有效性的强类型绑定，不是位置固定的线协议 Schema。

每项绑定都必须记录其经过认证的来源。允许的来源类别包括：

- 经过认证的租户成员关系；
- 经过认证的主体；
- 已注册的项目成员关系；
- 已注册的 Agent Principal；
- 工作负载凭证；
- 任务签发；
- 会话绑定；
- 环境注册表。

来自未经认证来源的 Scope 声明必须导致 DENY。

载荷声明的身份只能作为与已认证身份进行比较的声明，不得替代认证。

有效性必须根据权威注册表中的 `active`、`suspended`、`closed` 或 `revoked` 状态确定。无法确认有效性时，决策必须为 DENY。

`tenant` 维度必须从 Environment Scope 的 tenant 字段取得。

`ScopeKind` 是封闭的八种类型枚举，不得通过增加 `Tenant` 类型进行扩展。

### 3.1 Ownership Scope 与 applicability Scope

- **Ownership Scope（所有权范围）**：标识拥有对象并控制管理托管权的安全/领域命名空间。
- **Applicability Scope（适用范围）**：描述对象可能相关或有效的上下文，例如项目或环境。
- 两种 Scope 均不直接授予访问权限。
- 共享属于单独授权的授予行为，不得改写所有权或合并 Scope。
- 子 Scope 不会自动对父 Scope、兄弟 Scope 或后代 Scope 可见。
- 继承必须具有显式政策规则，并且方向经过测试。
- 对象适用于某个 Scope，不代表该 Scope 中的 Principal 可以解引用该对象。

这保留了 B 的 ScopeRef 领域语义，以及 Scope 与 Permission 相互独立的治理不变量。

## 4. 委派

DelegationGrant 是授予方 Principal 向受托方 Principal 发出的、经过签名、可审计且有边界的授权。

它包括：

- 授权标识符和 Issuer；
- 授予方与受托方 Principal 引用；
- 允许的操作和资源类别；
- 精确的 Ownership Scope 和允许的 Applicability Scope；
- 受众或接收方；
- 目的约束；
- 生效时间、过期时间和最长有效期；
- 存在委派链时的父级委派引用；
- 授权版本/Epoch 和撤销句柄；
- 义务和审批证据。

规则：

1. 委派默认拒绝，必须显式选择启用。
2. 受托方不得超出授予方权限、委派操作、Scope、受众、目的和有效期的交集。
3. 委派深度必须受到限制，必须拒绝循环。
4. 除非明确授予 `delegate` 权限，否则受托方不得再次委派。
5. 授予方底层权限被撤销时，依赖该权限的委派必须失效。
6. 过期或无法确认委派链有效性时，必须阻止操作。
7. 委派永远不转移对象所有权或数据主体权利。
8. 人工/管理员 break-glass 是独立、短期、有理由且可审计的路径，不是隐式超级用户权限。

## 5. 授权决策契约

授权请求在逻辑上包含：

```text
AuthorizationRequest {
  authenticated_principal_ref
  actor_ref
  producer_identity_ref?
  action
  resource_ref / resource_class
  ownership_scope_ref
  applicability_scope_refs[]
  requested_purpose
  audience
  environment_scope_ref?
  delegation_chain_ref?
  expected_permission_epoch?
  forget_fence_ref?
  request_id / correlation_id
}
```

策略响应在逻辑上包含：

```text
PolicyDecision {
  decision_id
  effect: ALLOW | DENY | INDETERMINATE
  policy_version
  permission_epoch
  subject_ref
  actor_ref
  action
  resource_ref
  scope_binding_fingerprint
  audience
  obligations[]
  issued_at
  expires_at
  reason_code
}
```

响应绑定到精确的操作、资源、Scope 元组、受众和 Epoch。

响应不得转移到其他资源、目的、Scope 或接收方使用。

决策缓存必须使用全部绑定维度，且过期时间不得晚于决策、凭证、委派或策略本身的有效期。

### 5.1 决策评估顺序

1. 验证传输/会话认证和 Issuer 信任。
2. 解析经过认证的 Principal 和已注册的 ProducerIdentity。
3. 将载荷中的 actor/producer 声明与已认证绑定进行比较。
4. 从权威注册表解析 Ownership Scope 和 Applicability Scope 引用。
5. 验证 tenant/user/project/Agent/task/session/environment 必需维度。
6. 验证委派链、目的、受众、时间和撤销状态。
7. 检查资源生命周期、保留政策、法律保留和 Forget Fence。
8. 评估操作/资源政策及其义务。
9. 只有在全部强制事实均已确认时才返回 ALLOW。
10. 在操作提交或信息披露的线性化点重新检查 Epoch/Fence。

### 5.2 Fail-closed 规则

- 身份缺失或冲突、Issuer 未知、凭证已撤销或过期：DENY。
- 策略服务不可用或响应为 INDETERMINATE：拒绝受保护的读取、写入、导出和交付。
- PermissionEpoch 无法验证或已经过期：不得使用缓存 ALLOW，必须刷新或拒绝。
- 必需 Scope 维度缺失或存在歧义：DENY。
- 委派链不可用、过期、已撤销或超过深度限制：DENY。
- 无法确认资源所有权或当前生命周期：DENY，或返回不泄露信息的 unavailable 结果。
- 无法独立确认 Evidence/Provenance 目标授权：不得解引用。
- 先前的 ALLOW 不是永久能力。租约必须短期有效并且可以撤销。
- 非敏感公开元数据可以采用单独声明的可用性政策，但不得削弱受保护内容检查。

## 6. PermissionEpoch 与线性化

PermissionEpoch 是作用于某个策略域的单调递增代次。

其最小逻辑范围为受影响的 tenant 加 subject/grant 域。精确分区方式仍属于实现决策。

每个决策必须记录其评估时使用的 Epoch。

发生授权授予、撤销或策略变化时，权威方必须推进受影响的 Epoch，并发布失效通知事件。

每个消费者必须维护 high-water mark（高水位标记）。

只有当决策 Epoch 在声明的一致性配置下仍为当前有效 Epoch 时，请求才能继续。

如果失效通知延迟、序列缺失、分区存在缺口或订阅者断开连接，消费者就无法证明状态仍然有效。此时必须同步重新验证或 fail-closed。

对于敏感信息披露和不可逆变更，重新授权必须发生在最终线性化点，而不只是请求接收时。

进行中的操作必须携带取消/撤销令牌，并且必须在提交或披露之前立即检查。

如果操作已经越过定义的披露/提交点，已披露的字节无法被追溯撤回。必须停止后续工作并记录该竞态。

## 7. Ingress、Accepted 与幂等性

E 的 Accepted 回执表示已持久接管，不表示永久授权，也不表示以后可以不经重新验证就执行编译。

在 Ingress 阶段，E 必须在持久接收之前验证当前 `event.ingest`、生产者绑定、源 Scope、载荷分类和保留义务。

每次重试和重放都必须重新验证当前授权及当前 Forget Fence。

幂等性身份由以下字段共同限定：

`authenticated producer + tenant/security domain + operation family + caller idempotency key`

- 相同 Key 和相同规范化载荷摘要：返回原始回执。
- 相同 Key 和不同规范化载荷摘要：返回冲突。
- 回执不得跨 Principal 或 Scope 暴露。

幂等元数据保留时间必须覆盖声明的重试/重放期限。其内容必须最小化，并继续受 Forget 政策约束。

## 8. 错误与可观测性契约

建议使用以下逻辑错误码：

`UNAUTHENTICATED`、`IDENTITY_MISMATCH`、`ISSUER_UNTRUSTED`、`DELEGATION_INVALID`、`SCOPE_REQUIRED`、`SCOPE_MISMATCH`、`PERMISSION_DENIED`、`POLICY_UNAVAILABLE`、`PERMISSION_EPOCH_STALE`、`FORGET_FENCE_ACTIVE`、`RETENTION_BLOCKED`、`AUDIENCE_MISMATCH`、`AUTHORIZATION_INDETERMINATE`。

审计记录包括：

- 决策 ID；
- 策略版本；
- PermissionEpoch；
- Actor 和 Issuer 引用；
- 操作和资源类别；
- Scope 绑定指纹；
- 决策结果；
- 原因码。

不得记录凭证、bearer token、原始敏感载荷或隐藏提示词。

H 负责线上的错误编码。

## 9. 未决决策与依赖

以下状态区分具有约束力：

- **DECIDED INT-P0-02（Phase 1）：** ActorRef/ScopeRef 强类型、经过认证的 Principal 绑定及其授权语义已经确定。既有强类型实现基线继续具有权威性。
- **OPEN INT-P1-03：** C 的生产者/事件身份与环境语义仍需要 H/I 绑定和 E Ingestion 符合性。
- **OPEN INT-P1-04：** E/H/I/Storage 必须确定 durable Accepted 回执语义及适用的保留期限。
- **CANDIDATE（Phase 2）：** 外部 Issuer 联邦、凭证格式、密钥轮换和 KMS、Epoch 分区、跨域信任以及一致性 SLA 仍需要安全工程和部署威胁评估。这些事项不得阻塞 Phase 1 基线。
- **OPEN：** B 的 ActorRef/ScopeRef 强类型细节必须在公开 Schema 冻结之前完成协调。

## 10. Phase 3 身份认证与权限绑定

**状态：** 身份认证绑定、Scope 绑定来源证明和 PermissionEpoch 失效机制为 DECIDED（Phase 1）；外部 Issuer 联邦和密钥轮换为 CANDIDATE（Phase 2）。

Phase 1 使用既定的强类型及引用语义、经过认证的 Scope 绑定来源证明，以及 PermissionEpoch 单调校验。

不得再将 Phase 1 类型语义和身份认证绑定视为尚待协调或对齐的事项。

### 10.1 跨模块身份绑定

授权主体必须从可信认证上下文解析，绝不能从载荷字段取得。

逻辑信任链为：

`Issuer → authenticated credential/session → Principal → ActorRef → optional Delegation chain → ProducerIdentity / AdapterIdentity → action + resource + ScopeRef → PolicyDecision`

- **Principal：** 稳定的安全主体，由可信 Issuer 和租户/安全域进行命名空间限定。退役 ID 永不重新分配。
- **Issuer：** 可信凭证/委派权威，具有有效的受众、密钥、租户和有效期配置。信任必须显式配置，默认不可传递。
- **ActorRef：** B 管理的强类型领域引用，标识某次操作的执行者。I 要求它解析到经过认证的 Principal，并保留 Issuer/认证来源证明。它不是凭证或 bearer token。
- **ProducerIdentity：** 已注册的生产者/应用/工作负载实例，绑定经过认证的 Principal、Issuer、凭证、允许的事件族、Scope 和撤销状态。
- **AdapterIdentity：** 已注册的 Adapter Principal，加上稳定实例身份、Issuer、能力注册/版本和受管理区域/Scope 覆盖范围。载荷中的 Adapter ID 仅是待比较的声明。
- **ScopeRef：** B 管理的强类型领域引用。I 定义其安全用途：Ownership Scope 和 Applicability Scope 独立于 Permission，二者均不直接授予访问权。
- **Delegation：** 从授予方到受托方的签名、有边界的授权链。每一环都必须检查签名/信任、受众、操作/资源、Scope、目的、时间、深度、父级权限和撤销状态。有效权限是所有链条及授予方当前权限的交集。
- **PermissionEpoch：** I 管理的单调授权代次，作用于声明的策略域，至少包含受影响的 tenant 加 subject/grant 域。只有在权威方发布无歧义映射时才允许更细粒度的分区。它使决策、租约和缓存失效，但不是 Forget Fence。
- **RevocationState：** 凭证、委派、Principal、生产者、Adapter 和授权授予的权威 active/revoked/expired/unknown 状态。Unknown 不等于 Active。

### 10.2 载荷声明与身份认证

载荷中的 ActorRef、`producer_id`、`adapter_id`、tenant、project、environment 和 issuer 字符串都是不可信声明。

接收边界必须将每项声明与经过认证的传输/会话/工作负载身份及权威注册表进行比较。

匹配并不能替代签名/会话验证。

不匹配时必须拒绝并记录安全审计。

绝不能将调用方自行构造的 ActorRef 接受为身份认证证明。

### 10.3 委派与撤销

委派验证必须在线执行，或者使用能够证明为当前有效的撤销快照。

任何父级授予方失去底层权限时，所有依赖该权限的授权授予都必须失效。

出现循环、深度超限、父级缺失、Issuer 未知、签名无效、受众不匹配、授权已过期/尚未生效或撤销状态无法解析时，必须 fail-closed。

撤销属于改变 PermissionEpoch 的策略事件。

消费者跟踪其声明策略域中最高的连续 Epoch。

出现序列缺口、离线状态或顺序不确定时，消费者必须停止受保护操作，同步重新验证，使决策/缓存/租约失效，并且只有在权威状态完成协调后才能恢复。

旧缓存 ALLOW 不会仅仅因为 TTL 尚未到期而继续有效。

### 10.4 Epoch 分离与最终授权

以下是由不同 Owner 管理、具有不同排序语义的独立强类型命名空间：

- PermissionEpoch；
- ForgetFenceGeneration；
- D producer-registration barrier；
- I ProducerDomainInventoryEpoch；
- F IndexWatermark；
- G ContextVersion；
- H capability epoch。

不得将它们合并成一个标量、进行数值比较或相互替代。

PermissionEpoch 因授权策略变化而推进。

ForgetFenceGeneration 由 D 的 Canonical Forget 权威负责推进，用于实现抑制。

Forget 请求必须使用当前 PermissionEpoch 单独授权。

撤销可以拒绝某个执行者发起或继续管理操作的权限，但不能消除已经提交的抑制义务。

只有在具有显式委派且可审计权限的情况下，有效的服务/连续性 Principal 才能继续执行清理。

每个受保护边界都必须重新授权：

- Ingress；
- Compile 和每次源数据解引用；
- 派生数据发布；
- Canonical commit；
- Retrieval 候选生成与最终确认；
- Cache/Working Set 读取与写入；
- Evidence/Provenance 解引用；
- Context 变更与协调；
- Delivery；
- Adapter apply 和 reconnect；
- 最终推理提交；
- Export；
- Backup 和 Restore。

敏感信息披露和不可逆变更必须在最终线性化点重新检查。

身份未知、Issuer 不可信、凭证/委派过期、PermissionEpoch 过期、撤销状态无法解析、ScopeRef 缺失或策略服务不可用时，必须 fail-closed。

### 10.5 B 兼容性边界

I 不定义或冻结 ActorRef/ScopeRef 的线协议或领域类型。

B 负责其稳定的强类型引用语义。

本文中的逻辑字段只表达语义断言。

Fact/Claim ADR 仍然处于 **ADR-BLOCKED** 状态。本文不批准 Fact、Claim、ClaimRevision、ConflictSet 或任何 Canonical Schema。

H 负责传输/线协议绑定，并且必须消费 B/I 的决策，不得将载荷声明当作凭证。

## 11. Phase 3.5 显式边界要求

Principal/Permission Mapping 和 Producer/Recipient inventory reconciliation 曾在 `phase-3.5-global-identity-forget-governance.md` 第 2–3 节中进行历史性描述。该历史文档尚未提交，也未恢复；参见仓库中的 documentation-gaps 记录。

每个受保护操作都必须在其自身边界，使用当前 I 策略决策和当前 PermissionEpoch 独立授权。

先前经过认证的 Context、旧缓存 ALLOW、队列工作接收时的授权决策、租约、会话或 Accepted 回执都不能作为可重复使用的授权。

以下操作之前必须重新验证：

- 受保护数据解引用；
- 敏感阶段提交；
- 受保护的依赖注册；
- Canonical commit；
- 最终发布；
- Retrieval 最终确认；
- Context 交付；
- Adapter apply/reconnect；
- 最终推理提交；
- Export；
- Backup 和 Restore。

如果无法确认当前策略、Epoch 或撤销状态，必须停止受保护操作。

B 仍然是 ActorRef/ScopeRef 类型语义的权威方。H 仍然是传输绑定的权威方。

## 12. Phase 3.6 信任链与撤销闭环补充条款

端到端信任链顺序、Issuer Trust Registry 要求、Producer/Agent/Adapter/Runtime Session 绑定规则、完整授权元组、PermissionEpoch 契约、撤销竞态矩阵、Governance Decision Register 和 I36-T01..T20 测试规范，曾在 `phase-3.6-principal-trust-chain-authorization-revocation.md` 中进行历史性描述。

该历史文档尚未提交，也未恢复。

本补充条款不重新定义 B 的 ActorRef/ScopeRef 类型，也不重新定义 H 的传输/线协议 Schema。

本文将现有 B/C/D/E/H 分支产物作为临时证据使用。

A 的 Phase 3.5 闭环审查曾在跨 Owner 闭环和批准的语境下将 INT-P0-02 记录为 OPEN。该历史协调状态不撤销第 9 节所述的 Phase 1 语义决策。本文不宣称已经获得正式跨 Owner 批准。

在已检查的分支树中，没有发现独立的 Phase 3.6 B/H/C Owner 产物。

因此，Phase 3.6 映射仍然是 **CANDIDATE / GOVERNANCE-BLOCKED**。本文不宣称 Contract Freeze 或实现符合性已经成立。
