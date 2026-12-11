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
      last_verification_note: "BMCP 操作注册表与错误映射契约中文镜像（#3364）；已锁定 Root blob 3de89ca5322b713a1704d248230648182895f496。"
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
- 源版本: 2e50ec5a77a3356844c94c474f7021bb620e096f
- 英文镜像：[BMCP Operation Registry, Identity Crosswalk, and Structured Error Contract](../../en/08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md)
## 1. 目的、范围与权属
本规范建立 **PG2-01**（`#3364`）的独立规范性契约：
1. 建立覆盖全部 9 个逻辑 BMCP 家族的正式 **BMCP 操作注册表**（`bmcp.<family>.<action>.v1`），同时将 **Owner F** 所属的召回/检索操作（`f.recall.*`）严格隔离在 BMCP 注册表之外。 2. 定义 **C <-> H <-> 幂等身份 <-> W3C Trace 身份映射表**及五条不可妥协的身份铁律（`R-ID-01` 至 `R-ID-05`），确保在 MCP `2026-07-28`（`SEP-2567` / `SEP-2575`）无状态传输下与传输层会话标识完全解耦。 3. 定义融合 RFC 9457 问题语义、JSON-RPC 2.0 保留应用错误码区间（`-32030`..`-32036`，严禁占用 `-32020`）以及 MCP 工具结构化错误载荷（`isError: true`）的**结构化错误映射契约**。 4. 将 `C-DEC-003` 五态 `provider_outcome` 交接模型与 `SideEffectStatus`、`retry_disposition`、Owner G `Applied` 状态迁移谓词以及 MCP Streamable HTTP 断流下的 `PG2-04` 重放安全铁律完整对齐。
- **1.1 权属与评审边界**: **主责方**：**Owner C**（Agent 集成）与 **Owner H**（BMCP 协议）。; **协同确认方**：**Owner F**（召回/检索命名空间隔离确认）与 **Owner G**（`Applied` 迁移谓词与对账门控确认）。; **不变量预算**：本契约 **MUST NOT** 新增架构不变量（严格保持**零新增 `I-01..I-24` 之外的不变量**）。所有规则严格绑定现有 24 条架构不变量（`I-01` 至 `I-24`），核心约束 `I-01`、`I-13`、`I-16`、`I-18` 与 `I-20`（文档双语与元信息一致性遵循 `GOV-DOC-001` / `GOV-DOC-002` 规则）。; **零碰撞交付边界**：为避免与并行推进的协议及治理赛道（`#3184`、`#3187`、`#3060`、`#3366`）产生合并冲突，`08-bmcp-protocol/protocol-index.md`、`13-engineering-decisions/decision-register.md`、`07-agent-integration/agent-integration-overview.md` 与 `07-agent-integration/agent-integration-guide.md` 中的交叉索引链接特意延后至并行波次合并后的索引同步 PR 处理。
## 2. 正式 BMCP 操作注册表（`bmcp.<family>.<action>.v1`）
**2.1 规范操作命名语法**: 所有规范性 BMCP 操作标识 MUST 匹配以下小写点分语法：: `^bmcp\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\.v[1-9][0-9]*$`
- `bmcp` 为固定协议前缀，专用于 `agent-integration-overview.md` §16.2 定义的 9 个逻辑 BMCP 家族。; `<family>` MUST 为第 2.2 节注册的 9 个规范家族标识之一。; `<action>` MUST 为具备明确变更与幂等语义的动宾蛇形命名（`snake_case`）。; `.v<N>` 为正整数主契约版本（初始基线为 `v1`）。
### 2.2 九大家族规范操作注册表
| # | 逻辑家族（§16.2） | 家族标识 | 方向 | 规范 v1 操作 | 变更类别 | 幂等与围栏要求 |
|---|---|---|---|---|---|---|
| 1 | Telemetry（遥测） | `telemetry` | `Agent/Adapter -> Brain` | `bmcp.telemetry.report_metrics.v1`, `bmcp.telemetry.report_health.v1` | 非变更（建议性） | 基于 `message_id` 尽力去重；绝不推进业务状态 |
| 2 | Event Ingress（事件接入） | `event_ingress` | `Producer/Agent -> Brain` | `bmcp.event_ingress.submit_turn.v1`, `bmcp.event_ingress.submit_observation.v1` | 变更（持久化接入） | 强制携带 `Operation Idempotency Identity` 与规范载荷 SHA-256 摘要（`I-16`） |
| 3 | Context Snapshot（上下文快照） | `context_snapshot` | `Brain -> Adapter` | `bmcp.context_snapshot.fetch.v1`, `bmcp.context_snapshot.deliver.v1` | 读取 / 围栏投递 | 受快照 epoch 版本围栏约束；允许同键重试 |
| 4 | Context Delta（上下文增量） | `context_delta` | `Brain -> Adapter` | `bmcp.context_delta.stream.v1`, `bmcp.context_delta.apply_patch.v1` | 单调状态增量 | 严格按单调增量序列 / 游标围栏有序推进 |
| 5 | Delivery（投递） | `delivery` | `Brain -> Adapter` | `bmcp.delivery.dispatch_envelope.v1`, `bmcp.delivery.confirm_receipt.v1` | 至少一次投递 | 基于 `Operation Idempotency Identity` 去重；签收不等于 `Applied`（`I-18`） |
| 6 | Acknowledgement（确认） | `acknowledgement` | `Adapter -> Brain` | `bmcp.acknowledgement.ack_delivery.v1`, `bmcp.acknowledgement.nack_delivery.v1` | 状态通知 | 按 `(delivery_id, ack_type)` 幂等；MUST NOT 伪造 Owner G `Applied` |
| 7 | Capability Negotiation（能力协商） | `capability_negotiation` | `Bidirectional`（双向） | `bmcp.capability_negotiation.handshake.v1`, `bmcp.capability_negotiation.advertise.v1` | 控制 / 协商 | 在 MCP `2026-07-28` 下保持无状态安全；主版本不兼容必须 fail-closed |
| 8 | Forget / Revocation（遗忘/撤销） | `forget_revocation` | `Brain/I -> Adapter`（及授权控制请求） | `bmcp.forget_revocation.issue_directive.v1`, `bmcp.forget_revocation.confirm_purge.v1` | 高权限变更 | 强制权限令牌、撤销 epoch 围栏与 `Operation Idempotency Identity`（`I-13`、`I-20`） |
| 9 | Administrative Governance（管理治理） | `admin_governance` | `I/Control Plane -> Adapter/Gateway` | `bmcp.admin_governance.rotate_policy.v1`, `bmcp.admin_governance.quarantine_adapter.v1` | 控制面变更 | 严格 RBAC/策略校验、审计留痕与幂等策略修订（`I-13`、`I-20`） |
**2.3 F 归属召回/检索隔离契约**: **召回/检索（Recall / Search）严格归属 Owner F，不属于 BMCP 家族。**
- Owner F 归属的召回与证据拉取操作 MUST 保持在 9 家族 BMCP 注册表之外，并 MUST 使用 `f.recall.*` 命名空间： — `f.recall.query.v1` — `f.recall.fetch_evidence.v1`; 网关、模式校验器与适配器路由器 MUST 拒绝任何试图注册、宣告或调用 `bmcp.recall.*`，或将 `f.recall.*` 别名为 BMCP 家族的行为，必须返回 `-32034`（`BMCP_RECALL_BOUNDARY_VIOLATION`）并 fail-closed（`I-01`、`I-13`）。
## 3. C <-> H <-> 幂等身份 <-> W3C Trace 身份映射
**3.1 跨层身份映射表**: 所有 C 归属与 H 归属身份均为**应用层契约字段**，必须在 BMCP 信封中显式携带。由于 MCP `2026-07-28`（`SEP-2567` / `SEP-2575`）在无状态 Streamable HTTP 部署中移除了传输层 `Mcp-Session-Id` 保证，`AgentSessionId` 及全部 C/H 身份字段 MUST 与传输层或 MCP 会话头严格解耦。
| 层级 / 权属 | 字段名 | 作用域与可变性 | 必需传播与跨层绑定 |
|---|---|---|---|
| Owner C（四元组） | `AgentSessionId` | 逻辑 Agent 会话；会话内跨轮次不可变 | 在 BMCP 信封中显式携带；绝不从传输层 `Mcp-Session-Id` 派生或受其失效影响 |
| Owner C（四元组） | `AgentTurnId` | `AgentSessionId` 内的单次对话/执行轮次；单轮不可变 | 界定单轮内发出的全部请求；轮次发起工作流时绑定至 `correlation_id` |
| Owner C（四元组） | `AgentRequestId` | 单轮内的单个逻辑意图/动作；**跨重试不可变** | C 侧发起请求与 `Operation Idempotency Identity` 的 1:1 逻辑对应项 |
| Owner C（四元组） | `AgentAttemptId` | `AgentRequestId` 的单次传输/执行尝试；**每次重试必须轮换** | 与 H 层单次物理线缆尝试的 `message_id` 呈 1:1 映射 |
| Owner H（三元组） | `message_id` | 单条物理 BMCP 消息/信封全局唯一；**每次重试必须轮换** | 每次线缆尝试均唯一；与 `AgentAttemptId` 成对用于传输诊断与去重日志 |
| Owner H（三元组） | `correlation_id` | 端到端逻辑工作流/事务链标识；跨跳不可变 | 在多跳请求/响应/回调链中保持不变；MUST NOT 覆盖 `causation_id` |
| Owner H（三元组） | `causation_id` | 直接触发当前消息的前驱 `message_id`（或源事件 ID） | 构成严格因果 DAG；MUST 指向直接前驱，严禁泛化为根 `correlation_id` |
| Owner H / E（幂等） | `Operation Idempotency Identity` | 归属作用域元组 `(tenant_id, principal_id, operation_name, idempotency_key, canonical_payload_sha256)` | 同一逻辑操作**跨重试不可变**；摘要不一致 MUST 以 `-32031` fail-closed（`I-16`） |
| 可观测性（`C-DEC-006`） | `traceparent` | W3C Trace Context（`version-trace_id-parent_id-trace_flags`） | 仅用于遥测与可观测性关联；严格非权威、非幂等 |
- **3.2 五条身份铁律（`R-ID-01` 至 `R-ID-05`）**: **`R-ID-01`（Trace 非权威原则）**：`traceparent` 与 `trace_id` MUST ONLY 用于分布式可观测性（`C-DEC-006`），MUST NOT 充当幂等键、去重令牌或鉴权/授权凭证。; **`R-ID-02`（重试键稳定与尝试轮换）**：同一逻辑操作的每次重试 MUST 保持 `Operation Idempotency Identity` 与 `AgentRequestId` 严格不变（含规范载荷摘要），同时将 `AgentAttemptId` 与 `message_id` 轮换为全新唯一值。; **`R-ID-03`（因果精确性）**：`causation_id` MUST 严格指向直接触发当前消息的前驱消息或事件标识，存在中间跳时 MUST NOT 与 `correlation_id` 混同或回退为后者。; **`R-ID-04`（严格租户与主体隔离）**：严禁跨租户（Tenant）或跨主体（Principal）复用任何 C 归属或 H 归属身份字段（`AgentSessionId`、`AgentRequestId`、`Operation Idempotency Identity`、`message_id`、`correlation_id`）；接收方 MUST 按 `(tenant_id, principal_id)` 隔离检索并以 `-32033` 拒绝冲突（`I-13`、`I-20`）。; **`R-ID-05`（身份缺失与冲突 Fail-Closed）**：任何缺失、格式非法、不匹配或冲突的身份字段（包括复用已有 `idempotency_key` 但规范载荷 SHA-256 摘要不同）MUST 立即 fail-closed 且不得产生状态变更（`I-16`、`I-18`）。
## 4. 结构化错误映射契约（RFC 9457、JSON-RPC 2.0 与 MCP 工具）
**4.1 规范 `bmcp_error` 载荷模式（RFC 9457 语义）**: 每条 BMCP 错误响应 MUST 输出与 RFC 9457 Problem Details 语义对齐的机器可读 `bmcp_error` 对象。严禁客户端或适配器通过自由文本启发式解析或字符串匹配推断错误类别。
- `error_type` | `string`（URN） | 规范问题类型 URI/URN：`urn:aimba:bmcp:error:<kebab-slug>` ;; `bmcp_category` | `string`（枚举） | 第 4.2 节定义的大写错误分类码; `owner` | `string` | 权责架构 Owner（`Owner C`、`Owner H`、`Owner F`、`Owner G`、`Owner I` 或显式组合） ;; `retry_disposition` | `string`（枚举） | 严格限定为 `RETRY_SAME_KEY`、`RECONCILE_FIRST` 或 `DO_NOT_RETRY` 之一; `outcome_certainty` | `string`（枚举） | 严格限定为 `PROVEN_NONE`、`PROVEN_COMMITTED` 或 `SIDE_EFFECT_UNKNOWN` 之一 ;; `sanitized_detail` | `string` | 脱敏后的人类可读诊断文本（禁止包含密钥、令牌、原始 PII 或内部堆栈）
**4.2 JSON-RPC 2.0 保留错误码映射表（`-32030`..`-32036`）**: JSON-RPC 2.0 应用错误码区间 **`-32030` 至 `-32036`** 专供本契约保留。错误码 **`-32020`**（由 `#3184` 历史模式退役治理保留）明确排除在外，MUST NOT 复用或覆盖。
| JSON-RPC 错误码 | `bmcp_category` | `error_type`（RFC 9457 URN） | `owner` | `retry_disposition` | `outcome_certainty` | 触发条件 |
|---|---|---|---|---|---|---|
| `-32030` | `BMCP_IDENTITY_INVALID` | `urn:aimba:bmcp:error:identity-invalid` | `Owner C/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | C 四元组或 H 三元组缺失/非法，或违反 `R-ID-01`..`R-ID-03`、`R-ID-05` |
| `-32031` | `BMCP_IDEMPOTENCY_CONFLICT` | `urn:aimba:bmcp:error:idempotency-conflict` | `Owner H/E` | `DO_NOT_RETRY` | `PROVEN_NONE` | 相同 `idempotency_key` 提交了不同的规范载荷 SHA-256 摘要（`I-16`） |
| `-32032` | `BMCP_CAPABILITY_UNSUPPORTED` | `urn:aimba:bmcp:error:capability-unsupported` | `Owner H` | `DO_NOT_RETRY` | `PROVEN_NONE` | 未注册操作名、不支持的主版本或未协商能力 |
| `-32033` | `BMCP_AUTHORITY_OR_SCOPE_DENIED` | `urn:aimba:bmcp:error:authority-denied` | `Owner I/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | 未授权主体、围栏缺失/过期或跨租户身份复用（`R-ID-04`、`I-13`、`I-20`） |
| `-32034` | `BMCP_RECALL_BOUNDARY_VIOLATION` | `urn:aimba:bmcp:error:recall-boundary-violation` | `Owner F/H` | `DO_NOT_RETRY` | `PROVEN_NONE` | 试图注册或调用 `bmcp.recall.*`，或将 `f.recall.*` 路由为 BMCP 家族（`I-01`） |
| `-32035` | `BMCP_TRANSIENT_BACKPRESSURE` | `urn:aimba:bmcp:error:transient-backpressure` | `Owner H` | `RETRY_SAME_KEY` | `PROVEN_NONE` | 准入层限流、队列饱和或在产生提交副作用前的瞬时过载 |
| `-32036` | `BMCP_OUTCOME_INDETERMINATE` | `urn:aimba:bmcp:error:outcome-indeterminate` | `Owner C/H/G` | `RECONCILE_FIRST` | `SIDE_EFFECT_UNKNOWN` | 下游超时、Streamable HTTP 断流或需经 `PG2-04` 对账确认的不确定交接 |
**4.3 MCP 工具错误绑定（`isError: true`）**: 当 BMCP 操作通过 MCP Tools 暴露（对齐 MCP `2025-11-25` 与 `2026-07-28` 服务端工具规范）：
1. 协议/应用级失败 MUST 在工具结果上设置 `isError: true`，并在结构化错误载荷（`structuredContent.bmcp_error` 或 JSON-RPC `error.data.bmcp_error`）中携带完整 `bmcp_error` 对象。 2. 客户端与适配器 MUST 按程序读取 `bmcp_error.retry_disposition` 与 `bmcp_error.outcome_certainty`；严禁通过对纯文本 `content[].text` 做正则或子串启发式匹配来推断可重试性或提交状态。 3. 传输层 HTTP `2xx` 或 MCP `isError: false` 仅证明线缆层信封送达，MUST NOT 视为 Owner E `Accepted` 或 Owner G `Applied` 的证明（`I-18`）。
## 5. `C-DEC-003` 五态交接与重放安全对齐（`PG2-04`）
**5.1 五态 `provider_outcome` 映射表**: 依据 `C-DEC-003`，每次 C 到 H 的交接 MUST 收敛至以下五种规范 `provider_outcome` 状态之一，并严格遵循对应迁移谓词：
| `C-DEC-003` `provider_outcome` | `outcome_certainty`（`SideEffectStatus`） | 强制 `retry_disposition` | Owner G `Applied` 迁移谓词 |
|---|---|---|---|
| `HANDOFF_ACCEPTED` | `PROVEN_COMMITTED` *（仅限交接边界）* | `DO_NOT_RETRY` | **不自动构成 `Applied`**。在权威 E/G 持久化提交与见证校验完成前，Owner G `Applied` 保持 `FALSE`（`I-18`）。 |
| `HANDOFF_REJECTED` | `PROVEN_NONE` | `DO_NOT_RETRY` *（仅在伴随 `-32035` 时允许 `RETRY_SAME_KEY`）* | `FALSE`（未应用；可安全上报确定性失败或在 `-32035` 下同键重试）。 |
| `NOT_INVOKED` | `PROVEN_NONE` | `RETRY_SAME_KEY` *（轮换 `AgentAttemptId` 与 `message_id`）* | `FALSE`（远端副作用确证不存在；按 `R-ID-02` 安全重试）。 |
| `UNKNOWN` | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` | **阻断（`PENDING_RECONCILIATION`）**。在 `PG2-04` 对账解析出权威状态前，Owner G MUST NOT 迁移至 `Applied` 或终态失败。 |
| `IN_DOUBT` | `SIDE_EFFECT_UNKNOWN` | `RECONCILE_FIRST` | **阻断（`PENDING_RECONCILIATION`）**。在 `PG2-04` 对账解析出权威状态前，Owner G MUST NOT 迁移至 `Applied` 或终态失败。 |
**5.2 重放安全铁律（MCP `2026-07-28` `SEP-2575`）**: 在 MCP `2026-07-28`（`SEP-2575`）中，无状态 Streamable HTTP 传输移除了 SSE `Last-Event-ID` 断点续传能力。因此：
1. **严禁乐观降级为 `PROVEN_NONE`**：MCP Streamable HTTP 调用过程中的任何连接中断、提前 EOF、网关重置或响应超时，MUST 归类为 `provider_outcome = UNKNOWN` 或 `IN_DOUBT`、`outcome_certainty = SIDE_EFFECT_UNKNOWN` 及错误码 `-32036`（`BMCP_OUTCOME_INDETERMINATE`）；MUST NOT 降级为 `PROVEN_NONE` 或 `NOT_INVOKED`。 2. **强制经 `PG2-04` 执行 `RECONCILE_FIRST`**：在发起新逻辑请求或推进终态状态机前，适配器 MUST 先针对 `PG2-04` C 侧本地账本执行 `RECONCILE_FIRST`，并使用原始 `Operation Idempotency Identity` 完成双端幂等核验。 3. **状态码不可伪造终态（`I-18`）**：HTTP `2xx`、JSON-RPC `result` 或 MCP `isError: false` 均不可伪造 Owner E `Accepted` 或 Owner G `Applied`；唯有权责子系统的权威持久化状态证明才满足 G `Applied` 迁移谓词。
## 6. 可证伪验收向量
实现与后续一致性测试套件 MUST 验证以下可证伪向量：
- `AV-3364-01` | 试图在 BMCP 注册表中注册或路由 `bmcp.recall.query.v1` | 以 `-32034`（`BMCP_RECALL_BOUNDARY_VIOLATION`）fail-closed 拒绝；仅 Owner F 下的 `f.recall.query.v1` / `f.recall.fetch_evidence.v1` 合法 ;; `AV-3364-02` | 使用 `traceparent` 作为 `idempotency_key` 提交变更型 `bmcp.event_ingress.submit_turn.v1` | 依 `R-ID-01` 以 `-32030`（`BMCP_IDENTITY_INVALID`）fail-closed 拒绝; `AV-3364-03` | 保持 `Operation Idempotency Identity`、`AgentRequestId` 与载荷摘要不变，轮换 `AgentAttemptId` 与 `message_id` 重试 `bmcp.event_ingress.submit_turn.v1` | 依 `R-ID-02` 接受并执行幂等重放/去重 ;; `AV-3364-04` | 复用既有 `idempotency_key` 但修改规范载荷 | 依 `R-ID-05` 与 `I-16` 以 `-32031`（`BMCP_IDEMPOTENCY_CONFLICT`）fail-closed 拒绝; `AV-3364-05` | 在两个不同 `tenant_id` 间复用 `AgentSessionId` 或 `Operation Idempotency Identity` | 依 `R-ID-04` 以 `-32033`（`BMCP_AUTHORITY_OR_SCOPE_DENIED`）fail-closed 拒绝 ;; `AV-3364-06` | 无 `Last-Event-ID`（`SEP-2575`）的 MCP Streamable HTTP 响应中途断流 | 归类为 `UNKNOWN`/`IN_DOUBT` + `SIDE_EFFECT_UNKNOWN` + `-32036` + `RECONCILE_FIRST`；严禁降级为 `PROVEN_NONE`; `AV-3364-07` | 适配器收到 HTTP `200` + MCP `isError: false` 与 `HANDOFF_ACCEPTED`，但无 Owner G 见证证明 | 依 `I-18` 与第 5.1 节，Owner G `Applied` 保持 `FALSE` ;; `AV-3364-08` | MCP 工具返回 `isError: true` 与结构化 `bmcp_error`（`-32035`） | 客户端仅依据 `bmcp_error.retry_disposition == RETRY_SAME_KEY` 分支，不做纯文本解析
## 7. 现有架构不变量对齐矩阵（零新增 `I-01..I-24` 之外的不变量）
- `I-01` | 维护 9 大 BMCP 家族单一事实来源，并将 Owner F 所属 `f.recall.*` 严格隔离于 BMCP 之外 ;; `I-13` / `I-20` | 在接收 `forget_revocation`、`admin_governance` 或状态变更操作前，强制校验显式作用域/权限、跨租户身份隔离与有效权威/epoch 围栏（`I-13`、`R-ID-04`）及遗忘与保留治理边界（`I-20`）; `I-16` | 将变更操作绑定至归属作用域 `Operation Idempotency Identity` + 规范载荷 SHA-256 摘要（`R-ID-02`、`R-ID-05`、`-32031`） ;; `I-18` | 严禁传输层 `2xx`、MCP `isError: false` 或 `HANDOFF_ACCEPTED` 伪造 E `Accepted` 或 G `Applied`; `GOV-DOC-001` / `GOV-DOC-002` | 文档治理规则（非架构不变量），严格保持中英文双语语义等价与源版本指针一致性
## 8. 规范性外部参考
- MCP `2026-07-28` 规范变更日志（`SEP-2567` / `SEP-2575`）：https://modelcontextprotocol.io/specification/2026-07-28/changelog; MCP `2026-07-28` 服务端工具规范：https://modelcontextprotocol.io/specification/2026-07-28/server/tools; MCP `2025-11-25` 服务端工具规范：https://modelcontextprotocol.io/specification/2025-11-25/server/tools; RFC 9457（HTTP API 问题详情）：https://www.rfc-editor.org/info/rfc9457/; JSON-RPC 2.0 规范：https://www.jsonrpc.org/specification; Agent2Agent（A2A）协议规范：https://a2a-protocol.org/latest/specification/; CloudEvents 规范：https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md
