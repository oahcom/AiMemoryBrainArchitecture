# Agent Integration Telemetry / Agent 集成遥测

**Status: C-owned telemetry integration requirements proposal. Privacy, retention and audit policy remain subject to I approval.**

## 1. Purpose and authority boundary / 目的与权威边界

This document defines the boundary between four telemetry signal classes: **Traces, Metrics, Logs and Audit**.

The four classes serve different purposes and have different integrity, cardinality, privacy, retention and authority requirements. They are complementary; none is a substitute for another.

C owns Agent/Provider integration telemetry requirements and cross-boundary correlation requirements. I owns identity, authorization, trust governance, privacy policy and audit authority. Other domain owners retain authority over their own operation and lifecycle facts.

Telemetry provides operational observability. It does not create authorization, establish canonical truth, prove a durable Brain commit, or establish G Applied merely because an event appears in a trace or dashboard.

## 2. Four signal classes / 四类信号

### 2.1 Traces

**Purpose:** represent causal execution flow across Agent, inference, Provider, Tool and Brain boundaries.

A Trace is a sampled or otherwise collected representation of spans and their causal relationships. It may include:

- trace and span identifiers;
- parent/child relationships or span links;
- stage names and bounded status attributes;
- event timing and duration;
- approved opaque references to Requests, Attempts or Operations;
- error classifications and propagation metadata.

A Trace may be incomplete because of sampling, dropped spans, process failure, context propagation gaps, exporter failure or retention limits. Parent/child relationships describe observed causality; they do not prove a business transaction committed.

Trace context is correlation and propagation metadata. It is not an authenticated Principal, authorization decision, immutable evidence ledger or canonical operation identity.

### 2.2 Metrics

**Purpose:** represent bounded aggregate measurements for capacity, health, latency and operational trends.

Metrics may include, when measured and approved:

- request and attempt counts;
- latency histograms and time-to-first-token;
- Provider/Model-family aggregate latency;
- Tool duration by bounded Tool class;
- aggregate timeout, retry, cancellation and failure counts;
- outcome distributions;
- queue depth, backlog and queue age;
- reported token/usage totals;
- Brain request/commit-path latency where the relevant owner exposes it.

Metrics should use bounded, low-cardinality dimensions. They must not use raw prompts, model outputs, Memory contents, arbitrary Tool arguments, user identifiers, tenant identifiers, Session IDs, Request IDs, Operation IDs or Principal identifiers as metric labels.

A metric is an aggregate measurement, not a per-operation evidence record. A counter increment or histogram observation cannot prove that a particular Request, Attempt, Tool invocation or Brain operation succeeded.

### 2.3 Logs

**Purpose:** provide structured diagnostic events for troubleshooting and operational analysis.

Logs may contain, subject to approved policy:

- event type and bounded lifecycle stage;
- normalized error category;
- Provider/Tool family;
- approved opaque non-sensitive references;
- attempt ordinal and duration;
- validator identity/version and bounded validation result;
- operational state transitions and diagnostic context.

Logs require access controls, redaction and export controls. Redaction must occur before data leaves the controlled logging boundary. Raw secrets, credentials, API keys, bearer tokens and unapproved personal or sensitive data must not be logged.

Full prompts, model outputs, Memory contents, source documents and raw Tool arguments are not ordinary diagnostic fields. Their inclusion requires an explicit I-approved purpose, scope and handling policy; they are not enabled by default.

Ordinary logs are mutable operational records. They may be sampled, rotated, aggregated, dropped, reindexed or deleted under operational procedures. A log line is not an immutable audit record.

### 2.4 Audit

**Purpose:** preserve I-governed security, identity, authorization, policy and accountability evidence under an explicitly approved integrity and retention model.

Audit records are distinct from diagnostic logs and traces. Their governance must define:

- authoritative event producers and event semantics;
- authenticated actor/Principal and target resource references;
- action, scope, decision and applicable policy/version;
- event time and recorded time;
- integrity, append-only/tamper-evidence and anti-rollback requirements;
- access control, separation of duties and export authority;
- retention, deletion, legal hold and privacy requirements;
- reconciliation and correction procedures.

I owns approval of audit semantics and governance. A C telemetry event, OTel span, dashboard, application log or exported metric does not become Audit evidence merely by being retained or labeled as security-related.

Audit implementation, integrity guarantees and retention policy remain **OPEN** pending I approval.

## 3. Identifier separation / 标识符隔离

The following identities are semantically distinct:

| Identifier | Meaning | Authority/source |
|---|---|---|
| TraceId | One distributed trace context | OTel instrumentation |
| SpanId / ParentSpanId | One span and its observed parent | OTel instrumentation |
| RequestId | One logical request | Owning request authority |
| AttemptId | One execution attempt for a Request | C/runtime contract |
| OperationId | One Brain/domain operation | Brain/D authority |
| Idempotency Key | Deduplication/replay scope for a particular operation | Owning operation authority |
| Principal | Authenticated actor identity | I identity authority |
| CorrelationId | Cross-boundary business/workflow correlation | Agreed contract |
| ProviderOperationId | Provider-issued operation handle | Provider, if available |
| ToolInvocationId | One Tool invocation | Tool runtime |
| SessionId | Runtime/conversation scope | Typed identity authority |

The required separation is:

**`TraceId ≠ RequestId ≠ OperationId ≠ Idempotency Key ≠ Principal`**

These values are not interchangeable, even if an implementation stores them in similarly shaped strings or attaches several of them to the same span.

TraceId identifies a trace, not a logical request. RequestId identifies a request, not a Brain operation. OperationId identifies an operation, not its idempotency scope. An idempotency key identifies a deduplication scope, not an authenticated actor. Principal identifies an authenticated actor, not a trace or operation.

External trace headers and baggage are untrusted input. They must be validated, bounded, sanitized or restarted at a trust boundary. They must never be accepted as proof of Principal identity or authorization.

## 4. Trace propagation and OTel Context / Trace 传播与 OTel Context

OpenTelemetry Context and W3C Trace Context support propagation of causal trace metadata such as `traceparent` and `tracestate`. Baggage can carry arbitrary cross-service values and therefore requires stricter allowlisting and size/content limits.

OTel Context is instrumentation context. It does not replace:

- I's authenticated identity and Principal resolution;
- I's authorization decision for actor/action/resource/scope;
- I's trust registration and policy epoch;
- I's audit authority or immutable audit evidence;
- Request, Attempt, Operation or idempotency identities;
- D lifecycle/Forget authority;
- Storage commit evidence;
- G Applied authority.

An OTel span may record a reference to an authorization decision where policy permits. It cannot make that decision, authenticate its subject, or override a denied/revoked decision.

Internal trace context and baggage must not be forwarded to untrusted external Providers by default. Any forwarding requires an explicit allowlist, data minimization and approved boundary behavior. Baggage must not carry secrets, credentials, sensitive Memory, unapproved Principal/tenant identifiers or raw prompt content.

## 5. Privacy and content minimization / 隐私与内容最小化

Telemetry should prefer bounded metadata, opaque references and digests over raw user or model content.

The following must not enter ordinary logs or unrestricted traces by default:

- full prompts or prompt templates containing user content;
- model-generated output or hidden reasoning;
- Memory content, Memory candidates or retrieved Memory passages;
- source documents or arbitrary external records;
- raw Tool arguments or Tool results containing sensitive data;
- credentials, API keys, bearer tokens, secrets or private keys;
- unapproved Principal, tenant or personal identifiers.

A content reference or digest is still potentially linkable data. It must be evaluated under the same approved privacy and access policy; replacing content with a digest does not automatically make the data anonymous or unrestricted.

Sampling and redaction must not silently disable a separately required security or audit obligation. If a required audit event cannot be emitted, the system must follow the I-approved failure policy rather than treating ordinary logs or traces as a substitute.

## 6. Cardinality, sampling and retention / 基数、采样与保留

Metrics should remain low-cardinality and aggregate. Request-specific, user-specific or content-specific values must not be metric labels.

Trace sampling is an observability optimization. It can reduce diagnostic coverage and must not be used to infer that an unobserved stage did not happen. Sampling policy must not be used to discard records that I separately requires as Audit evidence.

Log rotation, trace retention, metric aggregation and audit retention are different policies. They must not be silently conflated into a single telemetry TTL.

The following policy decisions remain **OPEN** until approved by I:

- collection purpose and lawful/approved scope;
- permitted content and attribute allowlists;
- access roles and export destinations;
- retention and deletion periods;
- legal hold and exception handling;
- cross-region/data-residency requirements;
- handling of user requests for access, correction or deletion;
- audit integrity and anti-rollback requirements.

No retention duration, data residency guarantee or privacy approval is claimed here. These remain **NOT YET MEASURED** or **OPEN**, as applicable.

## 7. Implementation candidates / 实现候选

The following are implementation candidates, not mandatory architecture decisions:

- OpenTelemetry API/SDK for instrumentation and W3C Trace Context propagation;
- an OTel Collector or equivalent controlled telemetry pipeline;
- structured redacted application logs;
- Prometheus-compatible aggregate metrics;
- a separately governed audit store or ledger under I authority.

Collector, exporter, backend, dashboard and storage choices must be evaluated against data minimization, trust boundaries, access controls, failure behavior, residency and I-approved retention.

OTel semantic conventions, including GenAI-specific conventions, are versioned dependencies. Implementations should pin and document the exact convention/SDK versions they adopt. A convention's existence does not approve project-specific data collection or privacy policy.

Exact SDK/exporter versions, deployed topology, production coverage, data residency and retention settings: **NOT YET MEASURED**.

## 8. Normative requirements / 规范要求

The following requirements define C-owned integration constraints. I retains authority over identity, authorization, trust, privacy and audit policy.

### MUST

- **TR1C-TEL-MUST-01** — Traces, Metrics, Logs and Audit MUST remain four distinct signal classes with separate purposes and handling rules.
- **TR1C-TEL-MUST-02** — Traces MUST represent observed causal execution relationships and MUST NOT be treated as a complete business transaction record.
- **TR1C-TEL-MUST-03** — Metrics MUST represent bounded aggregate measurements and MUST use low-cardinality dimensions.
- **TR1C-TEL-MUST-04** — Logs MUST be structured diagnostic records subject to redaction, access control and export control.
- **TR1C-TEL-MUST-05** — Audit MUST use I-governed event semantics, identity/authorization authority, integrity controls and retention policy.
- **TR1C-TEL-MUST-06** — `TraceId`, `RequestId`, `OperationId`, `Idempotency Key` and `Principal` MUST remain distinct and MUST NOT substitute for one another.
- **TR1C-TEL-MUST-07** — SpanId, ParentSpanId, CorrelationId, AttemptId, ProviderOperationId, ToolInvocationId and SessionId MUST retain their own defined meanings and authority.
- **TR1C-TEL-MUST-08** — External trace headers and baggage MUST be treated as untrusted input and validated/sanitized or restarted at trust boundaries.
- **TR1C-TEL-MUST-09** — OTel Context MUST be used only for instrumentation/propagation and MUST NOT replace I identity, authorization, trust or audit authority.
- **TR1C-TEL-MUST-10** — Ordinary logs and traces MUST NOT be represented as immutable audit evidence, even when retained or exported.
- **TR1C-TEL-MUST-11** — Full prompts, model outputs, Memory content and raw Tool arguments MUST NOT enter ordinary logs by default.
- **TR1C-TEL-MUST-12** — Secrets, credentials, API keys, bearer tokens and private keys MUST be excluded from ordinary telemetry.
- **TR1C-TEL-MUST-13** — Metric labels MUST NOT contain raw prompts, model outputs, Memory content, arbitrary Tool arguments, Principal identifiers, tenant identifiers, Session IDs, Request IDs or Operation IDs.
- **TR1C-TEL-MUST-14** — Trace/baggage forwarding to an untrusted external Provider MUST require an explicit allowlist and approved boundary behavior.
- **TR1C-TEL-MUST-15** — A digest or opaque content reference MUST still be evaluated under the approved privacy/access policy and MUST NOT be assumed anonymous.
- **TR1C-TEL-MUST-16** — Sampling, redaction, rotation and aggregation MUST NOT silently replace or suppress an independently required Audit obligation.
- **TR1C-TEL-MUST-17** — Retention, deletion, access, export and legal-hold behavior MUST follow I-approved policy; until approval, privacy and retention policy MUST remain `OPEN`.

### MUST NOT

- **TR1C-TEL-MUSTNOT-01** — The system MUST NOT infer a missing execution stage or business failure solely from an absent Trace span or sampled-out event.
- **TR1C-TEL-MUSTNOT-02** — The system MUST NOT use TraceId as RequestId, OperationId, Idempotency Key or Principal.
- **TR1C-TEL-MUSTNOT-03** — The system MUST NOT treat OTel Context, baggage or an external trace header as proof of identity, authorization or trust.
- **TR1C-TEL-MUSTNOT-04** — The system MUST NOT treat ordinary logs, traces, dashboards, metrics or exported telemetry as immutable Audit evidence.
- **TR1C-TEL-MUSTNOT-05** — The system MUST NOT claim privacy/retention approval or a fixed retention duration before I has approved the applicable policy.

## 9. Open approval and measurement status / 待批准与测量状态

| Area | Status |
|---|---|
| Four signal-class boundaries | Defined as C-owned proposal |
| Identifier separation | Defined as C-owned integration constraint |
| OTel Context vs I authority | Boundary defined; I authority unchanged |
| Ordinary logs/traces as audit evidence | Explicitly not accepted |
| Prompt/model output/Memory default logging | Prohibited by this proposal |
| Privacy policy approval | OPEN pending I |
| Retention/deletion policy approval | OPEN pending I |
| Audit integrity and anti-rollback design | OPEN pending I |
| Exact SDK/exporter versions | NOT YET MEASURED |
| Production telemetry topology and coverage | NOT YET MEASURED |
| Data residency and deployed retention configuration | NOT YET MEASURED |

---

## 完整中文版本

# Agent 集成遥测

**状态：C 负责的遥测集成要求提案。隐私、保留和审计策略仍须由 I 批准。**

## 1. 目的与权威边界

本文定义四类遥测信号之间的边界：**Traces、Metrics、Logs 和 Audit**。

四类信号服务于不同目的，具有不同的完整性、基数、隐私、保留和权威要求。它们相互补充，任何一类都不能替代其他类别。

C 负责 Agent/Provider 集成遥测要求和跨边界关联要求。I 负责身份、授权、信任治理、隐私策略和审计权威。其他领域 Owner 仍然拥有各自操作和生命周期事实的权威。

Telemetry 提供运行可观测性。仅仅因为某事件出现在 Trace 或 Dashboard 中，并不会由此产生授权、确立规范事实、证明持久化 Brain Commit 或确立 G Applied。

## 2. 四类信号

### 2.1 Traces

**目的：** 表示跨越 Agent、Inference、Provider、Tool 和 Brain 边界的因果执行流程。

Trace 是由 Spans 及其因果关系构成的采样或其他形式的收集结果。它可以包含：

- Trace 和 Span 标识；
- Parent/Child 关系或 Span Link；
- 阶段名称和有界状态属性；
- 事件时间和持续时间；
- 经批准的 Request、Attempt 或 Operation 不透明引用；
- 错误分类和传播元数据。

Trace 可能不完整，原因包括 Sampling、Span 丢失、进程故障、Context 传播缺口、Exporter 故障或保留限制。Parent/Child 关系描述观察到的因果关系，不证明业务 Transaction 已提交。

Trace Context 是关联和传播元数据，不是经过认证的 Principal、授权决策、不可变证据账本或规范 Operation 身份。

### 2.2 Metrics

**目的：** 表示用于容量、健康度、延迟和运行趋势的有界聚合测量。

在已测量且获批的情况下，Metrics 可以包含：

- Request 和 Attempt 数量；
- 延迟 Histogram 和 Time-to-First-Token；
- 按 Provider/Model Family 聚合的延迟；
- 按有界 Tool Class 统计的 Tool 持续时间；
- 聚合的 Timeout、Retry、Cancellation 和 Failure 数量；
- Outcome 分布；
- Queue Depth、Backlog 和 Queue Age；
- 已报告的 Token/Usage 总量；
- 相关 Owner 暴露的 Brain Request/Commit 路径延迟。

Metrics 应使用有界、低基数维度。不得将原始 Prompt、模型输出、Memory 内容、任意 Tool 参数、用户标识、Tenant 标识、Session ID、Request ID、Operation ID 或 Principal 标识用作 Metric Label。

Metric 是聚合测量，不是逐 Operation 的证据记录。Counter 增量或 Histogram 观察不能证明某个特定 Request、Attempt、Tool Invocation 或 Brain Operation 已成功。

### 2.3 Logs

**目的：** 提供用于故障排查和运行分析的结构化诊断事件。

在获批策略允许的情况下，Logs 可以包含：

- 事件类型和有界生命周期阶段；
- 规范化错误类别；
- Provider/Tool Family；
- 获批的不透明非敏感引用；
- Attempt 序号和持续时间；
- Validator 身份/版本和有界验证结果；
- 运行状态转换和诊断上下文。

Logs 必须具有访问控制、脱敏和导出控制。数据离开受控日志边界前必须完成脱敏。不得记录原始 Secret、凭证、API Key、Bearer Token 或未获批的个人/敏感数据。

完整 Prompt、模型输出、Memory 内容、源文档和原始 Tool 参数不是普通诊断字段。只有存在 I 批准的明确目的、Scope 和处理策略时，才允许纳入；默认不得启用。

普通 Logs 是可变的运行记录。它们可能根据运行流程被采样、轮转、聚合、丢弃、重新索引或删除。单条 Log 不是不可变 Audit 记录。

### 2.4 Audit

**目的：** 根据明确批准的完整性和保留模型，保存由 I 治理的安全、身份、授权、策略和问责证据。

Audit 记录与诊断 Logs 和 Traces 不同。其治理必须定义：

- 权威事件生产者和事件语义；
- 经过认证的 Actor/Principal 和目标 Resource 引用；
- Action、Scope、Decision 和适用 Policy/Version；
- 事件时间和记录时间；
- 完整性、Append-Only/防篡改和 Anti-Rollback 要求；
- 访问控制、职责分离和导出权威；
- 保留、删除、Legal Hold 和隐私要求；
- 对账和更正流程。

I 负责批准 Audit 语义和治理。C Telemetry 事件、OTel Span、Dashboard、应用 Log 或导出 Metric，不会仅仅因为被保留或标记为安全相关就成为 Audit 证据。

Audit 实现、完整性保证和保留策略仍为 **OPEN**，等待 I 批准。

## 3. 标识符隔离

以下身份在语义上相互独立：

| 标识符 | 含义 | 权威/来源 |
|---|---|---|
| TraceId | 一个分布式 Trace Context | OTel Instrumentation |
| SpanId / ParentSpanId | 一个 Span 及其观察到的父级 | OTel Instrumentation |
| RequestId | 一个逻辑 Request | 请求权威方 |
| AttemptId | 一个 Request 的一次执行尝试 | C/Runtime Contract |
| OperationId | 一个 Brain/领域 Operation | Brain/D 权威 |
| Idempotency Key | 特定 Operation 的去重/重放 Scope | Operation 权威方 |
| Principal | 经过认证的 Actor 身份 | I 身份权威 |
| CorrelationId | 跨边界业务/工作流关联 | 已约定 Contract |
| ProviderOperationId | Provider 分配的 Operation 句柄 | Provider（如可用） |
| ToolInvocationId | 一次 Tool Invocation | Tool Runtime |
| SessionId | Runtime/Conversation Scope | 类型化身份权威 |

必须保持以下隔离：

**`TraceId ≠ RequestId ≠ OperationId ≠ Idempotency Key ≠ Principal`**

这些值不可互换，即使实现将它们存储为形状相似的字符串，或将多个值附加到同一个 Span。

TraceId 标识 Trace，不标识逻辑 Request。RequestId 标识 Request，不标识 Brain Operation。OperationId 标识 Operation，不标识其幂等 Scope。幂等 Key 标识去重 Scope，不标识经过认证的 Actor。Principal 标识经过认证的 Actor，不标识 Trace 或 Operation。

外部 Trace Header 和 Baggage 都是不可信输入。它们必须在信任边界处经过验证、限制、清理或重新建立。它们绝不能被接受为 Principal 身份或授权的证明。

## 4. Trace 传播与 OTel Context

OpenTelemetry Context 和 W3C Trace Context 支持传播 `traceparent`、`tracestate` 等因果 Trace 元数据。Baggage 可以携带任意跨服务值，因此需要更严格的白名单、大小和内容限制。

OTel Context 是 Instrumentation Context，不替代：

- I 的认证身份和 Principal 解析；
- I 针对 Actor/Action/Resource/Scope 的授权决策；
- I 的信任注册和 Policy Epoch；
- I 的审计权威或不可变审计证据；
- Request、Attempt、Operation 或幂等身份；
- D 生命周期/Forget 权威；
- Storage Commit 证据；
- G Applied 权威。

在策略允许的情况下，OTel Span 可以记录授权决策的引用，但它不能作出该决策、认证其主体或覆盖拒绝/撤销的决策。

默认不得将内部 Trace Context 和 Baggage 转发给不可信的外部 Provider。任何转发都必须具备明确白名单、数据最小化和获批的边界行为。Baggage 不得携带 Secret、凭证、敏感 Memory、未经批准的 Principal/Tenant 标识或原始 Prompt 内容。

## 5. 隐私与内容最小化

Telemetry 应优先使用有界元数据、不透明引用和 Digest，而不是原始用户或模型内容。

以下内容默认不得进入普通 Logs 或不受限制的 Traces：

- 包含用户内容的完整 Prompt 或 Prompt Template；
- 模型生成的输出或隐藏推理；
- Memory 内容、Memory 候选或检索出的 Memory 片段；
- 源文档或任意外部记录；
- 包含敏感数据的原始 Tool 参数或 Tool 结果；
- 凭证、API Key、Bearer Token、Secret 或私钥；
- 未获批准的 Principal、Tenant 或个人标识。

内容引用或 Digest 仍可能成为可关联数据。必须根据同一获批隐私和访问策略评估；用 Digest 替代内容并不会自动使数据匿名或不受限制。

Sampling 和 Redaction 不得悄然禁用独立要求的安全或审计义务。如果无法发出必需的 Audit 事件，系统必须遵循 I 批准的失败策略，而不是将普通 Logs 或 Traces 当作替代品。

## 6. 基数、采样与保留

Metrics 应保持低基数和聚合性质。Request、用户或内容特定的值不得作为 Metric Label。

Trace Sampling 是可观测性优化。它可能降低诊断覆盖率，不得用于推断未观察到的阶段没有发生。Sampling 策略不得用于丢弃 I 单独要求的 Audit 证据。

Log Rotation、Trace Retention、Metric Aggregation 和 Audit Retention 属于不同策略。不得悄然将它们混为一个 Telemetry TTL。

在 I 批准前，以下策略决策仍为 **OPEN**：

- 收集目的和合法/获批范围；
- 允许的内容和属性白名单；
- 访问角色和导出目的地；
- 保留和删除期限；
- Legal Hold 和例外处理；
- 跨区域/数据驻留要求；
- 用户访问、更正或删除请求的处理；
- Audit 完整性和 Anti-Rollback 要求。

本文不声称任何保留期限、数据驻留保证或隐私批准。视情况，这些仍为 **NOT YET MEASURED** 或 **OPEN**。

## 7. 实现候选

以下是实现候选，不是强制架构决策：

- 用于 Instrumentation 和 W3C Trace Context 传播的 OpenTelemetry API/SDK；
- OTel Collector 或等效的受控 Telemetry Pipeline；
- 结构化且经过脱敏的应用 Logs；
- Prometheus 兼容的聚合 Metrics；
- 由 I 权威单独治理的 Audit Store 或 Ledger。

Collector、Exporter、Backend、Dashboard 和 Storage 的选择必须根据数据最小化、信任边界、访问控制、失败行为、数据驻留和 I 批准的保留策略进行评估。

包括 GenAI 专用规范在内的 OTel Semantic Conventions 都是有版本的依赖。实现应固定并记录所采用的精确 Convention/SDK 版本。某项 Convention 的存在不代表项目特定的数据收集或隐私策略已获批准。

精确 SDK/Exporter 版本、已部署拓扑、生产覆盖率、数据驻留和保留设置：**NOT YET MEASURED**。

## 8. 规范要求

以下要求定义 C 负责的集成约束。I 仍保留身份、授权、信任、隐私和审计策略的权威。

### MUST

- **TR1C-TEL-MUST-01** — Traces、Metrics、Logs 和 Audit 必须保持为四类不同信号，分别具有独立目的和处理规则。
- **TR1C-TEL-MUST-02** — Traces 必须表示观察到的因果执行关系，不得作为完整业务 Transaction 记录。
- **TR1C-TEL-MUST-03** — Metrics 必须表示有界聚合测量，并必须使用低基数维度。
- **TR1C-TEL-MUST-04** — Logs 必须是结构化诊断记录，并受脱敏、访问控制和导出控制约束。
- **TR1C-TEL-MUST-05** — Audit 必须采用由 I 治理的事件语义、身份/授权权威、完整性控制和保留策略。
- **TR1C-TEL-MUST-06** — `TraceId`、`RequestId`、`OperationId`、`Idempotency Key` 和 `Principal` 必须保持独立，不得相互替代。
- **TR1C-TEL-MUST-07** — SpanId、ParentSpanId、CorrelationId、AttemptId、ProviderOperationId、ToolInvocationId 和 SessionId 必须保留各自定义的含义和权威。
- **TR1C-TEL-MUST-08** — 外部 Trace Header 和 Baggage 必须作为不可信输入处理，并在信任边界处验证/清理或重新建立。
- **TR1C-TEL-MUST-09** — OTel Context 必须仅用于 Instrumentation/传播，不得替代 I 的身份、授权、信任或审计权威。
- **TR1C-TEL-MUST-10** — 普通 Logs 和 Traces 不得被描述为不可变审计证据，即使它们已被保留或导出。
- **TR1C-TEL-MUST-11** — 完整 Prompt、模型输出、Memory 内容和原始 Tool 参数默认不得进入普通 Logs。
- **TR1C-TEL-MUST-12** — Secret、凭证、API Key、Bearer Token 和私钥必须排除在普通 Telemetry 之外。
- **TR1C-TEL-MUST-13** — Metric Label 不得包含原始 Prompt、模型输出、Memory 内容、任意 Tool 参数、Principal 标识、Tenant 标识、Session ID、Request ID 或 Operation ID。
- **TR1C-TEL-MUST-14** — 向不可信外部 Provider 转发 Trace/Baggage 必须要求明确白名单和获批的边界行为。
- **TR1C-TEL-MUST-15** — Digest 或不透明内容引用仍必须根据获批的隐私/访问策略评估，不得假定其为匿名数据。
- **TR1C-TEL-MUST-16** — Sampling、Redaction、Rotation 和 Aggregation 不得悄然替代或抑制独立要求的 Audit 义务。
- **TR1C-TEL-MUST-17** — 保留、删除、访问、导出和 Legal Hold 行为必须遵循 I 批准的策略；批准前，隐私和保留策略必须保持 `OPEN`。

### MUST NOT

- **TR1C-TEL-MUSTNOT-01** — 系统不得仅凭 Trace Span 缺失或事件被 Sampling 排除，就推断某个执行阶段缺失或业务失败。
- **TR1C-TEL-MUSTNOT-02** — 系统不得将 TraceId 用作 RequestId、OperationId、Idempotency Key 或 Principal。
- **TR1C-TEL-MUSTNOT-03** — 系统不得将 OTel Context、Baggage 或外部 Trace Header 视为身份、授权或信任的证明。
- **TR1C-TEL-MUSTNOT-04** — 系统不得将普通 Logs、Traces、Dashboard、Metrics 或导出的 Telemetry 视为不可变 Audit 证据。
- **TR1C-TEL-MUSTNOT-05** — I 尚未批准适用策略前，系统不得声称隐私/保留策略已获批准或存在固定保留期限。

## 9. 待批准与测量状态

| 领域 | 状态 |
|---|---|
| 四类信号边界 | 已定义为 C 负责的提案 |
| 标识符隔离 | 已定义为 C 负责的集成约束 |
| OTel Context 与 I 权威的区别 | 边界已定义；I 权威不变 |
| 普通 Logs/Traces 作为 Audit 证据 | 明确不接受 |
| Prompt/模型输出/Memory 默认日志记录 | 本提案禁止 |
| 隐私策略批准 | OPEN，等待 I |
| 保留/删除策略批准 | OPEN，等待 I |
| Audit 完整性和 Anti-Rollback 设计 | OPEN，等待 I |
| 精确 SDK/Exporter 版本 | NOT YET MEASURED |
| 生产 Telemetry 拓扑和覆盖率 | NOT YET MEASURED |
| 数据驻留和已部署保留配置 | NOT YET MEASURED |
