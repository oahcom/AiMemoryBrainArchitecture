---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3364"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "BMCP 操作注册表与错误映射契约中文镜像（#3364）；已对齐 Root blob 0c4be1caae1b36c10ee45333b39da9faf74453a5（待正式核验）。"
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
    source: "08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md"
    en: "docs/en/08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md"
    zh-CN: null
---

# BMCP 操作注册表、身份映射与结构化错误契约

- 源规范：[规范性原文](../../../08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md)
- 源版本: 0c4be1caae1b36c10ee45333b39da9faf74453a5
- 英文镜像：[BMCP Operation Registry, Identity Crosswalk, and Structured Error Contract](../../en/08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md)

## 1. 目的、范围与权属

本规范建立 **PG2-01**（`#3364`）的独立规范性契约：

1. 建立覆盖全部 9 个逻辑 BMCP 家族的正式 **BMCP 操作注册表**（`bmcp.<family>.<action>.v1`），同时将 **Owner F** 所属的召回/检索操作（`f.recall.*`）严格隔离在 BMCP 注册表之外。
2. 定义 **C <-> H <-> 幂等身份 <-> W3C Trace 身份映射表**及五条不可妥协的身份铁律（`R-ID-01` 至 `R-ID-05`），严格维护 C 与 H 的身份权属边界（`agent-integration-overview.md` §17），无损绑定至 H 的 `HIdempotencyIdentity`（`h-idempotency-namespace-and-replay-boundary-contract.md` §3.1），并确保在 MCP `2026-07-28`（`SEP-2567` / `SEP-2575`）无状态传输下与传输层会话标识完全解耦。
3. 定义融合 RFC 9457 问题语义、JSON-RPC 2.0 保留应用错误码区间（`-32030`..`-32036`，严禁占用 `-32020`）以及 MCP 协议级 JSON-RPC `error` 对象与工具执行级 `result.isError: true` 结构化载荷严格分离的**结构化错误映射契约**。
4. 将 `C-DEC-003` 五态 `provider_outcome` 交接模型（在 `decision-register.md` 中仍为 `CANDIDATE`，待 C/H/G 联合批准）与 `SideEffectStatus`、`retry_disposition`、Owner G `Applied` 状态迁移谓词以及 MCP Streamable HTTP 断流下的 `PG2-04` 重放安全铁律完整对齐。

### 1.1 权属与评审边界

- **主责方**：**Owner C**（Agent 集成）与 **Owner H**（BMCP 协议）。
- **协同确认方**：**Owner F**（召回/检索命名空间隔离确认）与 **Owner G**（`Applied` 迁移谓词与对账门控确认）。
- **不变量预算**：本契约 **MUST NOT** 新增架构不变量（严格保持**零新增 `I-01..I-24` 之外的不变量**）。所有规则严格绑定现有架构不变量（`I-01`、`I-10`、`I-11`、`I-13`、`I-16`、`I-18`、`I-20`；文档双语与元信息一致性遵循 `GOV-DOC-001` / `GOV-DOC-002`）。
- **零碰撞交付边界**：为避免与并行推进的协议及治理赛道（`#3184`、`#3187`、`#3060`、`#3366`）产生合并冲突，`08-bmcp-protocol/protocol-index.md`、`13-engineering-decisions/decision-register.md`、`07-agent-integration/agent-integration-overview.md` 与 `07-agent-integration/agent-integration-guide.md` 中的交叉索引链接及状态回写延后至合并后的索引同步 PR 处理。

## 2. 正式 BMCP 操作注册表（`bmcp.<family>.<action>.v1`）

### 2.1 规范操作命名语法

所有规范性 BMCP 操作标识 MUST 匹配小写点分语法 `^bmcp\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\.v[1-9][0-9]*$`：

- `bmcp` 为固定协议前缀，专用于 `agent-integration-overview.md` §16.2 定义的 9 个逻辑 BMCP 家族。
- `<family>` MUST 为第 2.2 节注册的 9 个规范家族标识之一。
- `<action>` MUST 为具备明确变更与幂等语义的动词或动宾蛇形命名（`snake_case`，例如 `deliver`、`stream`、`handshake`、`advertise`、`submit_turn`）。
- `.v<N>` 为正整数主契约版本（初始基线为 `v1`）。

### 2.2 九族规范操作注册表

每个操作族保留 `agent-integration-overview.md` §16.2 的族级归属与处置，同时按规范 v1 操作逐一明确发起方 -> 接收方方向：

| # | 逻辑族 (§16.2) | 族标识 (Slug) | 规范 v1 操作（显式发起方 -> 接收方方向） | 变更类别 | 幂等与 Fencing 要求 |
|---|---|---|---|---|---|
| 1 | Telemetry | `telemetry` | `bmcp.telemetry.report_metrics.v1`（`Agent/Adapter -> Brain`）、`bmcp.telemetry.report_health.v1`（`Agent/Adapter -> Brain`） | 非变更（建议性） | 基于 `message_id` 尽力去重；绝不推进状态 |
| 2 | Event Ingress | `event_ingress` | `bmcp.event_ingress.submit_turn.v1`（`Producer/Agent -> Brain`）、`bmcp.event_ingress.submit_observation.v1`（`Producer/Agent -> Brain`） | 变更（持久化接入） | 强制 `HIdempotencyIdentity` + 绑定 `canonical_payload_sha256`（`I-16`） |
| 3 | Context Snapshot | `context_snapshot` | `bmcp.context_snapshot.deliver.v1`（`Brain -> Adapter`；任何反向 `Adapter -> Brain` 拉取操作均延期，须待 C/G/H 权属方显式批准方向例外后再定义） | 受围栏入站交付 | 按快照 epoch（`ContextRef`/`ContextVersion`）实施版本围栏；相同键重试安全 |
| 4 | Context Delta | `context_delta` | `bmcp.context_delta.stream.v1`（`Brain -> Adapter`）、`bmcp.context_delta.apply_patch.v1`（`Brain -> Adapter`） | 单调状态增量 | 按单调增量序列 / 游标围栏严格保序 |
| 5 | Delivery | `delivery` | `bmcp.delivery.dispatch_envelope.v1`（`Brain -> Adapter`）、`bmcp.delivery.confirm_receipt.v1`（`Adapter -> Brain` 传输回执回调） | 至少一次交付 | 按 `HIdempotencyIdentity` 去重；回执 != `Applied`（`I-18`） |
| 6 | Acknowledgement | `acknowledgement` | `bmcp.acknowledgement.ack_delivery.v1`（`Adapter -> Brain`）、`bmcp.acknowledgement.nack_delivery.v1`（`Adapter -> Brain`） | 状态通知 | 按 `(delivery_id, ack_type)` 幂等；绝不得伪造 Owner G `Applied` |
| 7 | Capability Negotiation | `capability_negotiation` | `bmcp.capability_negotiation.handshake.v1`（`Bidirectional`）、`bmcp.capability_negotiation.advertise.v1`（`Bidirectional`） | 控制 / 协商 | MCP `2026-07-28` 下无状态安全；主版本不兼容时 fail-closed |
| 8 | Forget / Revocation | `forget_revocation` | `bmcp.forget_revocation.issue_directive.v1`（`Brain/I -> Adapter`）、`bmcp.forget_revocation.confirm_purge.v1`（`Adapter -> Brain/I` 清除确认） | 高权限变更 | 强制权威令牌、撤销 epoch 围栏与 `HIdempotencyIdentity`（`I-13`、`I-20`） |
| 9 | Administrative Governance | `admin_governance` | `bmcp.admin_governance.rotate_policy.v1`（`I/Control Plane -> Adapter/Gateway`）、`bmcp.admin_governance.quarantine_adapter.v1`（`I/Control Plane -> Adapter/Gateway`） | 控制面变更 | 严格 RBAC/策略校验、审计留痕与幂等策略修订（`I-13`、`I-20`） |

### 2.3 F 归属召回/检索隔离契约

**召回/检索（Recall / Search）严格归属 Owner F，不属于 BMCP 家族。**

- Owner F 归属的召回与证据拉取操作 MUST 保持在 9 家族 BMCP 注册表之外，并 MUST 使用 `f.recall.*` 命名空间（`f.recall.query.v1`、`f.recall.fetch_evidence.v1`）。
- 网关、模式校验器与适配器路由器 MUST 拒绝任何试图注册、宣告或调用 `bmcp.recall.*`，或将 `f.recall.*` 别名为 BMCP 家族的行为，必须返回 `-32034`（`BMCP_RECALL_BOUNDARY_VIOLATION`）并 fail-closed（`I-01`、`I-13`）。

## 3. C <-> H <-> 幂等身份 <-> W3C Trace 身份映射

### 3.1 跨层身份权属与关联映射表

与 `07-agent-integration/agent-integration-overview.md` §17 保持一致，**C 保留其四个 Agent 标识，H 拥有三个协议标识**；本契约不创建 1:1 C-H 字段转换或未冻结的线缆序列化映射。由于 MCP `2026-07-28`（`SEP-2567` / `SEP-2575`）在无状态 Streamable HTTP 部署中移除了传输层 `Mcp-Session-Id` 保证，全部 C 本地与 H 线缆身份字段 MUST 与传输层或 MCP 会话头严格解耦。本映射严格区分四个层级：

1. **C 本地身份保留**：`AgentSessionId`、`AgentTurnId`、`AgentRequestId` 与 `AgentAttemptId` 由 Owner C 本地拥有并保留，不无条件强制写入 H 归属的 BMCP 线缆信封。
2. **H 归属线缆身份**：`message_id`、`correlation_id` 与 `causation_id` 为 H 归属协议字段，在 BMCP 线缆信封中显式携带。
3. **允许的本地诊断/追踪关联**：C 侧本地关联账本 MAY 将一个 `AgentAttemptId` 关联至 `0..N` 条物理 H 消息（`message_id`）用于可观测性与对账，但不得将该本地追踪关联升格为 H 线缆契约。
4. **显式授权的跨层传播**：任何 C 归属字段跨 C/H 边界的线缆传播均保持未冻结状态，除非经专门的 C+H 联合线缆模式 profile 显式授权。

| 层级 / 权属 | 字段名 | 作用域与可变性 | 必需传播与跨层关联 |
|---|---|---|---|
| Owner C（四元组） | `AgentSessionId` | 逻辑 Agent 会话；会话内跨轮次不可变 | 由 Owner C 本地保留（仅在 C+H 联合 profile 显式授权时线缆传播）；绝不从传输层 `Mcp-Session-Id` 派生或受其失效影响 |
| Owner C（四元组） | `AgentTurnId` | `AgentSessionId` 内的单次对话/执行轮次；单轮不可变 | 界定单轮内发出的全部 C 请求；轮次发起工作流时关联至 `correlation_id` |
| Owner C（四元组） | `AgentRequestId` | 单轮内的单个逻辑 C 意图/动作；**跨重试不可变** | 由 C 在重试间保留；与 H 的 `HIdempotencyIdentity` 关联（但不替代或重定义后者） |
| Owner C（四元组） | `AgentAttemptId` | C 侧 Agent 调用尝试标识；**每次 C 侧重试轮换** | 由 C 本地保留（不是 H 传输尝试，也不是幂等键）；单个 `AgentAttemptId` 在传输重发或对账探测中可在本地关联 `0..N` 条物理 H 消息（`message_id`） |
| Owner H（三元组） | `message_id` | 单条物理 BMCP 消息/信封全局唯一；**每次物理线缆传输轮换** | 归属 H；每次物理线缆消息均唯一，并在诊断日志中记录关联的 `AgentAttemptId` |
| Owner H（三元组） | `correlation_id` | 端到端逻辑工作流/事务链标识；跨跳不可变 | 在多跳请求/响应/回调链中保持不变；MUST NOT 覆盖 `causation_id` |
| Owner H（三元组） | `causation_id` | 直接触发当前消息的前驱 `message_id`（或源事件 ID） | 构成严格因果 DAG；MUST 指向直接前驱，严禁泛化为根 `correlation_id` |
| Owner H / E（幂等） | `Operation Idempotency Identity` -> `HIdempotencyIdentity` | 查找元组 `(protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)` **绑定至**不可变 `canonical_payload_sha256` | 无损绑定 `h-idempotency-namespace-and-replay-boundary-contract.md` §3.1（该文档当前仍为 `Draft/Candidate/Informative`，本契约不单方面批准 H 线缆冻结；`protocol_domain="bmcp"`、`operation_kind=bmcp.<family>.<action>.v<N>`）。默认去重作用域为 `(authority_ref, tenant_or_scope_ref, operation_kind)`；`principal_id` 为 I 归属授权输入（`R-ID-04`），非经专门评审的 profile 声明稳定 `agent_authority_ref` 不作为默认去重维度。相同查找元组搭配不同 `canonical_payload_sha256` MUST 以 `-32031` fail-closed（`I-16`） |
| 可观测性（`C-DEC-006`） | `traceparent` | W3C Trace Context（`version-trace_id-parent_id-trace_flags`） | 仅用于遥测与可观测性关联；严格非权威、非幂等 |

### 3.2 五条身份铁律（`R-ID-01` 至 `R-ID-05`）

- **`R-ID-01`（Trace 非权威原则）**：`traceparent` 与 `trace_id` MUST ONLY 用于分布式可观测性（`C-DEC-006`），MUST NOT 充当幂等键、去重令牌或鉴权/授权凭证。
- **`R-ID-02`（重试键稳定与尝试轮换）**：同一逻辑操作的每次重试 MUST 保持 `HIdempotencyIdentity`（及其绑定的 `canonical_payload_sha256`）与 `AgentRequestId` 严格不变，同时在每次 C 侧调用重试时轮换 `AgentAttemptId`，并在每次物理 H 线缆传输时轮换 `message_id`。
- **`R-ID-03`（因果精确性）**：`causation_id` MUST 严格指向直接触发当前消息的前驱消息或事件标识，存在中间跳时 MUST NOT 与 `correlation_id` 混同或回退为后者。
- **`R-ID-04`（严格租户与主体隔离）**：严禁跨未授权 `(authority_ref, tenant_or_scope_ref, principal_id)` 边界复用任何 C 归属或 H 归属身份字段（`AgentSessionId`、`AgentTurnId`、`AgentRequestId`、`AgentAttemptId`、`message_id`、`correlation_id`、`causation_id`）或 `HIdempotencyIdentity`；接收方 MUST 执行 I 归属的作用域/主体授权校验并以 `-32033` 拒绝未授权复用（`I-13`、`I-20`）。
- **`R-ID-05`（身份缺失与冲突 Fail-Closed）**：任何缺失、格式非法、不匹配或冲突的身份字段（包括以已有 `HIdempotencyIdentity` 查找元组提交不同 `canonical_payload_sha256` 摘要）MUST 立即 fail-closed 且不得产生状态变更（`I-16`、`I-18`）。

## 4. 结构化错误映射契约（RFC 9457、JSON-RPC 2.0 与 MCP 工具）

### 4.1 规范 `bmcp_error` 载荷模式（RFC 9457 语义）

每条 BMCP 错误响应 MUST 输出与 RFC 9457 Problem Details 语义对齐的机器可读 `bmcp_error` 对象。严禁客户端或适配器通过自由文本启发式解析或字符串匹配推断错误类别。

| 字段 | 类型 | 规范约束 |
|---|---|---|
| `error_type` | `string`（URN） | 规范问题类型 URI/URN：`urn:aimba:bmcp:error:<kebab-slug>` |
| `bmcp_category` | `string`（枚举） | 第 4.2 节定义的大写错误分类码 |
| `owner` | `string` | 权责架构 Owner（`Owner C`、`Owner D`、`Owner E`、`Owner H`、`Owner F`、`Owner G`、`Owner I` 或显式组合） |
| `retry_disposition` | `string`（枚举） | 严格限定为 `RETRY_SAME_KEY`、`RECONCILE_FIRST` 或 `DO_NOT_RETRY` 之一 |
| `outcome_certainty` | `string`（枚举） | 严格限定为 `PROVEN_NONE`、`PROVEN_COMMITTED`（仅限权威持久化提交证据，绝非单独交接接收）或 `SIDE_EFFECT_UNKNOWN` 之一 |
| `sanitized_detail` | `string` | 脱敏后的人类可读诊断文本（禁止包含密钥、令牌、原始 PII 或内部堆栈） |

### 4.2 JSON-RPC 2.0 保留错误码映射表（`-32030`..`-32036`）

JSON-RPC 2.0 应用错误码区间 **`-32030` 至 `-32036`** 专供本契约保留。错误码 **`-32020`** 专用于 MCP `2026-07-28` Streamable HTTP Request Object `HeaderMismatch`（见 `08-bmcp-protocol/mcp-transport-and-memory-read-contract.en.md` §2.2.1 / §3.2 与 `protocol-baseline-bundle-manifest-and-cross-layer-contract.md` §6，而非历史模式退役治理），明确排除在 `-32030..-32036` 之外且 MUST NOT 复用或覆盖。

| JSON-RPC 错误码 | `bmcp_category` | `error_type`（RFC 9457 URN） | `owner` | `retry_disposition` | `outcome_certainty` | 触发条件 |
|---|---|---|---|---|---|---|
| `-32030` | `BMCP_IDENTITY_INVALID` | `urn:aimba:bmcp:error:identity-invalid` | `Owner C/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | C 四元组或 H 三元组缺失/非法，或违反 `R-ID-01`..`R-ID-03`、`R-ID-05` |
| `-32031` | `BMCP_IDEMPOTENCY_CONFLICT` | `urn:aimba:bmcp:error:idempotency-conflict` | `Owner H/E` | `DO_NOT_RETRY` | `PROVEN_NONE` | 相同 `HIdempotencyIdentity` 查找元组提交了不同的 `canonical_payload_sha256`（`I-16`） |
| `-32032` | `BMCP_CAPABILITY_UNSUPPORTED` | `urn:aimba:bmcp:error:capability-unsupported` | `Owner H` | `DO_NOT_RETRY` | `PROVEN_NONE` | 未注册操作名、不支持的主版本或未协商能力 |
| `-32033` | `BMCP_AUTHORITY_OR_SCOPE_DENIED` | `urn:aimba:bmcp:error:authority-denied` | `Owner I/D/G/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | 未授权主体、围栏缺失/过期/陈旧或披露前新鲜度/权威/恢复围栏/协调者/审计落盘拒绝，或跨租户/跨主体身份复用（`R-ID-04`、`I-13`、`I-20`） |
| `-32034` | `BMCP_RECALL_BOUNDARY_VIOLATION` | `urn:aimba:bmcp:error:recall-boundary-violation` | `Owner F/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | 试图注册或调用 `bmcp.recall.*`，或将 `f.recall.*` 路由为 BMCP 家族（`I-01`） |
| `-32035` | `BMCP_TRANSIENT_BACKPRESSURE` | `urn:aimba:bmcp:error:transient-backpressure` | `Owner H/G` | `RETRY_SAME_KEY` | `PROVEN_NONE` | 准入层限流、队列饱和或在披露/提交副作用前的瞬时准入租约或存储锁获取过载（`STORAGE_BUSY_RETRYABLE`） |
| `-32036` | `BMCP_OUTCOME_INDETERMINATE` | `urn:aimba:bmcp:error:outcome-indeterminate` | `Owner C/H/G` | `RECONCILE_FIRST` | `SIDE_EFFECT_UNKNOWN` | 下游超时、Streamable HTTP 断流或需经 `PG2-04` 对账确认的不确定交接 |

### 4.3 MCP 错误通道分离（协议错误 vs. 工具执行错误）

对齐 MCP `2025-11-25` 与 `2026-07-28` 服务端工具规范，基于 MCP 承载的 BMCP MUST 严格区分**协议错误**与**工具执行错误**：

1. **协议错误（JSON-RPC `error` 对象）**：在 JSON-RPC / MCP 协议或分发边界检测到的失败（例如未知工具/操作 `-32032`、信封或身份格式非法 `-32030`、协议层鉴权/围栏/恢复拒绝 `-32033`、召回边界越权 `-32034`）MUST 作为 **JSON-RPC `error` 对象**返回（`error.code` 位于 `-32030..-32036`、`error.message` 与 `error.data.bmcp_error`），MUST NOT 包装为工具 `result`。
2. **工具执行错误（`result.isError: true`）**：在已调用 MCP 工具内部发生的应用/领域执行失败（例如幂等摘要冲突 `-32031`、工具内披露前围栏陈旧/快照冲突/协调者/审计落盘拒绝 `-32033`、瞬时背压 `-32035`、下游结果不确定 `-32036`）MUST 作为 **`result.isError: true` 的工具结果**返回，并在 `structuredContent.bmcp_error` 中携带结构化 `bmcp_error` 对象（适用时按 MCP `2026-07-28` 已协商工具模式设置 `resultType`），禁止仅返回自由文本。由于第 4.2 节定义了 `bmcp_category` 与 `-32030..-32036` 的 1:1 双射，接收方可由 `bmcp_category` 确定性恢复数值应用错误码（实现亦 MAY 在 `structuredContent.bmcp_error.bmcp_code` 中可选镜像该数值码）。
3. **程序化判定与防伪造**：客户端与适配器 MUST 仅依据 `bmcp_error.retry_disposition` 与 `bmcp_error.outcome_certainty` 分支（严禁启发式解析 `content[].text`）。传输层 HTTP `2xx` 或 MCP `isError: false` 仅证明线缆层信封送达，MUST NOT 伪造 Owner E `Accepted` 或 Owner G `Applied`（`I-18`）。

## 5. `C-DEC-003` 五态交接与重放安全对齐（`PG2-04`）

### 5.1 五态 `provider_outcome` 对照矩阵（`C-DEC-003` 批准契约）

*状态说明：`C-DEC-003` 在 `13-engineering-decisions/decision-register.md` 中仍保持 `CANDIDATE (exact joint adoption OPEN)`，等待 C/H/G 联合正式批准。本节定义该批准流程的规范目标矩阵。*

遵循 `CSubmitOutcome 1.0.1`（`SideEffectStatus` 枚举：`PROVEN_OCCURRED | PROVEN_NONE | POSSIBLE_OR_UNKNOWN`）及 Owner G 的精确双轴消费契约（`phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md` §2），`provider_outcome` 与 C 归属的 `SideEffectStatus` 必须成对评估——严禁坍缩为单一标签——并与 BMCP 归一化 `outcome_certainty`（`PROVEN_NONE | PROVEN_COMMITTED | SIDE_EFFECT_UNKNOWN`）保持清晰区分：

| `C-DEC-003` `provider_outcome` | C 归属 `SideEffectStatus` 与证据依据 | 归一化 BMCP `outcome_certainty` | 强制 `retry_disposition` | Owner G `Applied` 处置 |
|---|---|---|---|---|
| `HANDOFF_ACCEPTED` | `PROVEN_OCCURRED` *（仅确认交接边界已受理；提供方执行仍处于 `EXECUTION_NOT_REPORTED`，遵循 `TR1C-POE-MUST-05`）* | `SIDE_EFFECT_UNKNOWN` *（在权威提供方/E/G 提交证据确立 `PROVEN_COMMITTED` 前）* | `DO_NOT_RETRY` *（等待或对账下游执行与 E/G 证据）* | **仅具备进入完整 G Predicate 评估的资格；绝不自动 `Applied`**。必须重新验证全部 I/D/Scope/Environment/Context/session/capability/lineage 条件与见证证明（`I-10`、`I-18`）。 |
| `HANDOFF_REJECTED` | `PROVEN_NONE` *（必须具备权威 no-handoff 证据；仅 `HANDOFF_REJECTED` 标签本身不能证明无副作用）* | `PROVEN_NONE` | `DO_NOT_RETRY` *（仅当配对 `-32035` 时允许 `RETRY_SAME_KEY`）* | **禁止**（`FALSE`；保留负面历史；不得受保护复用）。 |
| `HANDOFF_REJECTED` | `POSSIBLE_OR_UNKNOWN` *（缺少权威 no-handoff 证据；按未解决/`IN_DOUBT` 处置）* | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` *（抑制不安全新 Attempt；使用同一 attempt/key 对账）* | **禁止**（`FALSE`；在权威 `PG2-04` 对账完成前持续抑制）。 |
| `HANDOFF_REJECTED` | `PROVEN_OCCURRED` *（尽管被拒但副作用已发生；必须保留副作用已发生事实）* | `SIDE_EFFECT_UNKNOWN` *（严禁坍缩为 `PROVEN_NONE` 或 retry-as-new）* | `RECONCILE_FIRST` *（保留副作用已发生事实；严禁 retry-as-new）* | **禁止**（`FALSE`；在权威对账完成前持续抑制）。 |
| `NOT_INVOKED` | `PROVEN_NONE` *（必须同时具备权威 no-handoff 与 not-invoked 出站前证据）* | `PROVEN_NONE` | `RETRY_SAME_KEY` *（后续 Attempt 须重新检查门禁并按 `R-ID-02` 轮换 `AgentAttemptId` 与 `message_id`）* | 当前 Attempt **禁止**（`FALSE`）。 |
| `UNKNOWN` | `POSSIBLE_OR_UNKNOWN` *（无法依据现有证据确定是否跨越边界或权威结果）* | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` *（保留同一 request/attempt/provider 键；严禁 retry-as-new）* | **禁止**（`PENDING_RECONCILIATION`；在 `PG2-04` 对账确立权威状态前持续抑制）。 |
| `IN_DOUBT` | `POSSIBLE_OR_UNKNOWN` *（交接或副作用可能已发生，但权威结果不可用）* | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` *（保留同一 request/attempt/provider 键；**抑制不安全新 Attempt**；严禁 retry-as-new）* | **禁止**（`PENDING_RECONCILIATION`；在 `PG2-04` 对账确立权威状态前抑制不安全新 Attempt）。 |

任何经证明相互矛盾的 `(provider_outcome, SideEffectStatus)` 或证据组合均判定为 `INVALID`；证据缺失或不可用则判定为 `UNKNOWN`。C 与 G 均不得将 `UNKNOWN`/`IN_DOUBT` 降级转换为 `NOT_INVOKED`、`HANDOFF_REJECTED` 或安全中止。

### 5.2 重放安全铁律（MCP `2026-07-28` `SEP-2575`）

在 MCP `2026-07-28`（`SEP-2575`）中，无状态 Streamable HTTP 传输移除了 SSE `Last-Event-ID` 断点续传能力。因此：

1. **基于证据分类与严禁乐观降级**：具有 C 归属肯定性出站前证据（确证 Attempt 未越过出站边界）的传输或本地失败归类为 `NOT_INVOKED`（`PROVEN_NONE`）。反之，MCP Streamable HTTP 调用过程中的任何出站后或无法判定是否出站的连接中断、提前 EOF、网关重置或响应超时，MUST 归类为 `provider_outcome = UNKNOWN`（边界穿越不确定）或 `IN_DOUBT`（交接/副作用可能已发生，需抑制不安全新 Attempt）、`outcome_certainty = SIDE_EFFECT_UNKNOWN` 及错误码 `-32036`（`BMCP_OUTCOME_INDETERMINATE`）；MUST NOT 乐观降级为 `PROVEN_NONE` 或 `NOT_INVOKED`。
2. **强制经 `PG2-04` 执行 `RECONCILE_FIRST`**：在发起新逻辑请求或推进终态状态机前，适配器 MUST 先针对 `PG2-04` C 侧本地账本执行 `RECONCILE_FIRST`，并使用原始 `HIdempotencyIdentity` 完成双端幂等核验。
3. **状态码不可伪造终态（`I-18`）**：HTTP `2xx`、JSON-RPC `result` 或 MCP `isError: false` 均不可伪造 Owner E `Accepted` 或 Owner G `Applied`；唯有权责子系统的权威持久化状态证明才满足 G `Applied` 迁移谓词。

## 6. 可证伪验收向量

实现与后续一致性测试套件 MUST 验证以下可证伪向量：

| 向量 ID | 场景 | 预期规范结果 |
|---|---|---|
| `AV-3364-01` | 试图在 BMCP 注册表中注册或路由 `bmcp.recall.query.v1` | 以 JSON-RPC 错误 `-32034`（`BMCP_RECALL_BOUNDARY_VIOLATION`）fail-closed 拒绝；仅 Owner F 下的 `f.recall.query.v1` / `f.recall.fetch_evidence.v1` 合法 |
| `AV-3364-02` | 使用 `traceparent` 作为 `idempotency_key` 提交变更型 `bmcp.event_ingress.submit_turn.v1` | 依 `R-ID-01` 以 `-32030`（`BMCP_IDENTITY_INVALID`）fail-closed 拒绝 |
| `AV-3364-03` | 保持 `HIdempotencyIdentity`、`canonical_payload_sha256` 与 `AgentRequestId` 不变，轮换 `AgentAttemptId` 与 `message_id` 重试 `bmcp.event_ingress.submit_turn.v1` | 依 `R-ID-02` 接受并执行幂等重放/去重 |
| `AV-3364-04` | 复用既有 `HIdempotencyIdentity` 查找元组但修改规范载荷 | 依 `R-ID-05` 与 `I-16` 以 `-32031`（`BMCP_IDEMPOTENCY_CONFLICT`）fail-closed 拒绝 |
| `AV-3364-05` | 跨未授权租户/主体作用域复用任意 C 四元组（`AgentSessionId`、`AgentTurnId`、`AgentRequestId`、`AgentAttemptId`）、H 三元组（`message_id`、`correlation_id`、`causation_id`）或 `HIdempotencyIdentity` | 依 `R-ID-04` 以 `-32033`（`BMCP_AUTHORITY_OR_SCOPE_DENIED`）fail-closed 拒绝 |
| `AV-3364-06` | 无 `Last-Event-ID`（`SEP-2575`）的 MCP Streamable HTTP 响应中途断流 | 归类为 `UNKNOWN`/`IN_DOUBT` + `SIDE_EFFECT_UNKNOWN` + `-32036` + `RECONCILE_FIRST`；严禁降级为 `PROVEN_NONE` |
| `AV-3364-07` | 适配器收到 HTTP `200` + MCP `isError: false` 与 `HANDOFF_ACCEPTED`，但无 Owner G 见证证明 | 依 `I-18` 与第 5.1 节，Owner G `Applied` 保持 `FALSE` |
| `AV-3364-08` | MCP 工具执行失败返回 `-32035`（`BMCP_TRANSIENT_BACKPRESSURE`）对比协议分发失败返回 `-32032`（`BMCP_CAPABILITY_UNSUPPORTED`） | 工具执行错误返回 `result.isError: true` + `structuredContent.bmcp_error`（`RETRY_SAME_KEY`）；协议分发错误返回 JSON-RPC `error`（`error.code=-32032`、`error.data.bmcp_error`、`DO_NOT_RETRY`）；客户端仅按程序分支而不做纯文本解析 |

## 7. 现有架构不变量对齐矩阵（零新增 `I-01..I-24` 之外的不变量）

| 不变量 | 本契约的落地约束 |
|---|---|
| `I-01` | 维护 9 大 BMCP 家族单一事实来源，并将 Owner F 所属 `f.recall.*` 严格隔离于 BMCP 之外 |
| `I-10` | 将上下文投递的 `Applied` 严格门控于显式适配器确认与 Owner G 见证证明（`context_snapshot`、`context_delta`、`delivery` 与 `acknowledgement` 家族与第 5.1 节；绝不因 `HANDOFF_ACCEPTED` 自动置为 `Applied`） |
| `I-11` | 通过将 `context_snapshot`、`context_delta`、`delivery` 与 `event_ingress` 协议操作与 C 侧推理执行及运行时装配解耦，维护既定的推理上下文装配边界 |
| `I-13` / `I-20` | 在接收 `forget_revocation`、`admin_governance` 或状态变更操作前，强制校验显式作用域/权限、跨租户/跨主体身份隔离与有效权威/epoch 围栏（`I-13`、`R-ID-04`）及遗忘与保留治理边界（`I-20`） |
| `I-16` | 将变更操作绑定至 H 的 `HIdempotencyIdentity` + 不可变 `canonical_payload_sha256`（`R-ID-02`、`R-ID-05`、`-32031`） |
| `I-18` | 严禁传输层 `2xx`、MCP `isError: false` 或 `HANDOFF_ACCEPTED` 伪造 E `Accepted` 或 G `Applied` |
| `GOV-DOC-001` / `GOV-DOC-002` | 文档治理规则（非架构不变量），严格保持中英文双语语义等价与源版本指针一致性 |

## 8. 规范性外部参考

- MCP `2026-07-28` 规范变更日志（`SEP-2567` / `SEP-2575`）：https://modelcontextprotocol.io/specification/2026-07-28/changelog
- MCP `2026-07-28` 服务端工具规范：https://modelcontextprotocol.io/specification/2026-07-28/server/tools
- MCP `2025-11-25` 服务端工具规范：https://modelcontextprotocol.io/specification/2025-11-25/server/tools
- RFC 9457（HTTP API 问题详情）：https://www.rfc-editor.org/info/rfc9457/
- JSON-RPC 2.0 规范：https://www.jsonrpc.org/specification
- Agent2Agent（A2A）协议规范：https://a2a-protocol.org/latest/specification/
- CloudEvents 规范：https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md
<!-- Aimba-Supersedes-Reconciliation: #4046 (4aacef5c8a50af418d4ca5565c2a06a7b8d02cd8) -->
