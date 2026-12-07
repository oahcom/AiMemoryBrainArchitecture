# Agent Integration Telemetry / Agent 集成遥测

**Owner:** C — Agent/Provider integration telemetry and cross-boundary correlation.
**Status:** C-owned telemetry integration requirements proposal.
**Evidence layer:** PROPOSED; NOT YET MEASURED for production topology and measurements; OPEN for I approvals.
**Decision Owner:** C for integration telemetry; I for identity, authorization, trust governance, privacy policy and audit authority.

## 1. Purpose and authority

This document defines four distinct signal classes: Traces, Metrics, Logs and Audit.

They have different purposes, integrity, cardinality, privacy, retention and authority requirements. None substitutes for another.

Telemetry provides operational observability. It does not create authorization, establish canonical truth, prove durable Brain Commit or establish G Applied merely because an event appears in a Trace or dashboard.

## 2. Four signal classes

| Signal | Purpose and properties | Authority |
|---|---|---|
| Traces | Sampled spans and causal relationships across Agent, inference, Provider, Tool and Brain; may be incomplete due to sampling, dropped spans, process/exporter failure or retention | OTel instrumentation; C integration |
| Metrics | Bounded aggregate capacity, health, latency, failure, queue and usage measurements; low-cardinality dimensions | Measurement owner |
| Logs | Structured diagnostic events; access, redaction and export controls; mutable operational records | Operating service; applicable policy |
| Audit | Security, identity, authorization, policy and accountability evidence under approved integrity and retention | I |

Traces may carry trace/span IDs, parent/child relationships, bounded stage/status attributes, timing, approved opaque references and error classifications. They do not prove a business transaction committed.

Metrics may include request/attempt counts, latency histograms, first-token latency, Provider/Model aggregate latency, Tool duration, timeout/retry/cancellation counts, queue metrics and reported usage. They are not per-operation evidence.

Logs may contain bounded event type, normalized error category, Provider/Tool family, approved opaque references, attempt ordinal, validator identity/version and diagnostic state. Redaction must occur before leaving the controlled logging boundary. Raw secrets, credentials, API keys, bearer tokens and unapproved sensitive data must not be logged.

Audit semantics must identify authoritative producers, actor/Principal and resource references, action/scope/decision/policy version, event and recorded times, integrity and anti-rollback controls, access/export authority, retention/deletion/legal hold and reconciliation.

Audit implementation, integrity guarantees and retention policy remain **OPEN** pending I approval.

## 3. Identifier separation

| Identifier | Meaning | Authority/source |
|---|---|---|
| TraceId | Distributed trace context | OTel instrumentation |
| SpanId / ParentSpanId | Span and observed parent | OTel instrumentation |
| RequestId | Logical request | Owning request authority |
| AttemptId | Execution Attempt | C/runtime contract |
| OperationId | Brain/domain operation | Brain/D |
| Idempotency Key | Operation deduplication/replay scope | Owning operation authority |
| Principal | Authenticated actor | I |
| CorrelationId | Cross-boundary workflow correlation | Agreed contract |
| ProviderOperationId | Provider-issued handle | Provider, if available |
| ToolInvocationId | Tool invocation | Tool runtime |
| SessionId | Runtime/conversation scope | Typed identity authority |

`TraceId ≠ RequestId ≠ OperationId ≠ Idempotency Key ≠ Principal`.

These identifiers are not interchangeable even when stored in similarly shaped strings or attached to the same span.

External trace headers and baggage are untrusted input; validate, bound, sanitize or restart them at trust boundaries. They are not proof of Principal identity or authorization.

## 4. Trace propagation and OTel Context

OpenTelemetry Context and W3C Trace Context propagate causal metadata such as `traceparent` and `tracestate`. Baggage requires stricter allowlisting and size/content limits.

OTel Context is instrumentation context. It does not replace:
- I authenticated identity and Principal resolution.
- I authorization for actor/action/resource/scope.
- I trust registration or policy epoch.
- I audit authority or immutable audit evidence.
- Request, Attempt, Operation or idempotency identities.
- D lifecycle/Forget authority.
- Storage Commit evidence.
- G Applied authority.

A span may record an approved authorization reference; it cannot make or override the authorization decision.

Internal trace context/baggage must not be forwarded to untrusted Providers by default. Forwarding requires explicit allowlist and approved boundary behavior. Baggage must not carry secrets, credentials, sensitive Memory, unapproved Principal/tenant identifiers or raw prompts.

## 5. Privacy and content minimization

Prefer bounded metadata, opaque references and digests over raw user or Model content.

The following must not enter ordinary logs or unrestricted Traces by default:
- Full prompts or user-content templates.
- Model output or hidden reasoning.
- Memory content, candidates or retrieved passages.
- Source documents and arbitrary external records.
- Sensitive raw Tool arguments/results.
- Credentials, API keys, bearer tokens, secrets or private keys.
- Unapproved Principal, tenant or personal identifiers.

A digest or opaque reference may still be linkable data; it remains subject to approved privacy and access policy and is not automatically anonymous.

Sampling/redaction must not silently disable a separately required Audit obligation. If required Audit emission fails, follow I-approved failure policy; ordinary Logs/Traces are not substitutes.

## 6. Cardinality, sampling and retention

Metrics remain low-cardinality aggregates. Request-specific, user-specific and content-specific values are not metric labels.

Trace sampling reduces diagnostic coverage; an absent span does not prove an execution stage did not occur. Sampling cannot discard separately required Audit evidence.

Log rotation, Trace retention, metric aggregation and Audit retention are different policies, not one interchangeable telemetry TTL.

The following remain **OPEN** pending I approval:
- Collection purpose and approved scope.
- Permitted content/attribute allowlists.
- Access roles and export destinations.
- Retention and deletion periods.
- Legal hold and exception handling.
- Cross-region/data-residency requirements.
- User access, correction and deletion requests.
- Audit integrity and anti-rollback requirements.

No retention duration, data-residency guarantee or privacy approval is claimed. Applicable values remain **NOT YET MEASURED** or **OPEN**.

## 7. Implementation candidates

These are candidates, not mandatory architecture decisions:
- OpenTelemetry API/SDK and W3C Trace Context.
- OTel Collector or equivalent controlled pipeline.
- Structured redacted application Logs.
- Prometheus-compatible aggregate Metrics.
- Separately governed Audit store/ledger under I authority.

Collector, exporter, backend, dashboard and storage choices require evaluation against minimization, trust, access, failure, residency and I-approved retention.

OTel semantic conventions, including GenAI conventions, are versioned dependencies. Pin adopted versions. Their existence does not approve project-specific collection or privacy policy.

Exact SDK/exporter versions, deployed topology, production coverage, data residency and retention settings: **NOT YET MEASURED**.

## 8. Normative requirements

C owns integration telemetry requirements. I retains identity, authorization, trust, privacy and Audit policy authority.

### MUST

- **TR1C-TEL-MUST-01:** Traces, Metrics, Logs and Audit remain four distinct signal classes with separate purposes and handling.
- **TR1C-TEL-MUST-02:** Traces represent observed causal execution relationships, not a complete business transaction record.
- **TR1C-TEL-MUST-03:** Metrics represent bounded aggregate measurements and use low-cardinality dimensions.
- **TR1C-TEL-MUST-04:** Logs are structured diagnostic records subject to redaction, access control and export control.
- **TR1C-TEL-MUST-05:** Audit uses I-governed event semantics, identity/authorization authority, integrity controls and retention policy.
- **TR1C-TEL-MUST-06:** `TraceId`, `RequestId`, `OperationId`, `Idempotency Key` and `Principal` remain distinct and cannot substitute for one another.
- **TR1C-TEL-MUST-07:** SpanId, ParentSpanId, CorrelationId, AttemptId, ProviderOperationId, ToolInvocationId and SessionId retain their defined meanings and authority.
- **TR1C-TEL-MUST-08:** External trace headers and baggage are untrusted input and are validated/sanitized or restarted at trust boundaries.
- **TR1C-TEL-MUST-09:** OTel Context is used only for instrumentation/propagation; it does not replace I identity, authorization, trust or Audit authority.
- **TR1C-TEL-MUST-10:** Ordinary Logs and Traces are not represented as immutable Audit evidence, even if retained/exported.
- **TR1C-TEL-MUST-11:** Full prompts, Model output, Memory content and raw Tool arguments do not enter ordinary Logs by default.
- **TR1C-TEL-MUST-12:** Secrets, credentials, API keys, bearer tokens and private keys are excluded from ordinary telemetry.
- **TR1C-TEL-MUST-13:** Metric labels do not contain raw prompts, Model output, Memory content, arbitrary Tool arguments, Principal/tenant identifiers, Session IDs, Request IDs or Operation IDs.
- **TR1C-TEL-MUST-14:** Trace/baggage forwarding to an untrusted external Provider requires explicit allowlist and approved boundary behavior.
- **TR1C-TEL-MUST-15:** Digest or opaque content references remain subject to approved privacy/access policy and are not assumed anonymous.
- **TR1C-TEL-MUST-16:** Sampling, redaction, rotation and aggregation do not silently replace or suppress independently required Audit obligations.
- **TR1C-TEL-MUST-17:** Retention, deletion, access, export and legal-hold behavior follow I-approved policy; until approval, privacy and retention policy remain `OPEN`.

### MUST NOT

- **TR1C-TEL-MUSTNOT-01:** Do not infer a missing execution stage or business failure solely from absent Trace span or sampled-out event.
- **TR1C-TEL-MUSTNOT-02:** Do not use TraceId as RequestId, OperationId, Idempotency Key or Principal.
- **TR1C-TEL-MUSTNOT-03:** Do not treat OTel Context, baggage or external trace header as proof of identity, authorization or trust.
- **TR1C-TEL-MUSTNOT-04:** Do not treat ordinary Logs, Traces, dashboards, Metrics or exported telemetry as immutable Audit evidence.
- **TR1C-TEL-MUSTNOT-05:** Do not claim privacy/retention approval or fixed retention duration before I approves the applicable policy.

## 9. OPEN approval and measurement status

| Area | Status |
|---|---|
| Four signal-class boundaries | C-owned proposal |
| Identifier separation | C-owned integration constraint |
| OTel Context vs I authority | Boundary defined; I authority unchanged |
| Ordinary Logs/Traces as Audit evidence | Not accepted |
| Default prompt/Model/Memory logging | Prohibited by this proposal |
| Privacy policy | OPEN pending I |
| Retention/deletion policy | OPEN pending I |
| Audit integrity/anti-rollback | OPEN pending I |
| Exact SDK/exporter versions | NOT YET MEASURED |
| Production telemetry topology/coverage | NOT YET MEASURED |
| Data residency/deployed retention | NOT YET MEASURED |

## 10. 完整中文版本

**Owner：** C — Agent/Provider 集成遥测及跨边界关联。C 负责集成遥测；I 保留身份、授权、信任治理、隐私政策与审计权威。
**状态：** C 所有的遥测集成要求提案。
**证据层：** PROPOSED；生产拓扑及测量为 NOT YET MEASURED；I 批准事项为 OPEN。

Trace、Metrics、Logs 与 Audit 是四种不同信号类别，目的、完整性、基数、隐私、保留和权威各不相同，任何一种都不能替代另一种。遥测只提供运行可观察性；事件出现在 Trace 或 Dashboard 中，不会因此产生授权、规范事实、持久 Brain Commit 或 G Applied 证明。Trace 反映观察到的因果关系，可能因采样、Span 丢失、进程/Exporter 故障或保留策略而不完整；Metrics 是低基数的有界聚合测量；Logs 是受访问、脱敏和导出控制的结构化诊断记录；Audit 必须遵循 I 批准的完整性与保留要求。Audit 的实现、完整性保证和保留政策在 I 批准前均为 OPEN。

TraceId、SpanId、ParentSpanId、RequestId、AttemptId、OperationId、Idempotency Key、Principal、CorrelationId、ProviderOperationId、ToolInvocationId 与 SessionId 各有不同含义和来源权威，不得互换。外部 Trace Header 与 Baggage 属于不可信输入，必须在信任边界验证、限制、净化或重新开始。OTel Context 仅是埋点/传播上下文，不替代 I 身份解析、授权、信任注册、Audit 权威、Request/Attempt/Operation/幂等身份、D 生命周期/Forget、Storage Commit 或 G Applied。Span 可以记录经批准的授权引用，但不能作出或覆盖授权决定。默认不得向不可信 Provider 转发内部 Trace Context/Baggage；任何转发均需明确 Allowlist 及批准的边界行为。Baggage 不得携带秘密、凭据、敏感 Memory、未经批准的 Principal/Tenant 标识或原始 Prompt。

普通 Logs/Trace 默认不得包含完整 Prompt、Model 输出、Memory 内容/候选/检索段落、源文档、任意外部记录、敏感 Tool 参数/结果、凭据、API Key、Bearer Token、秘密、私钥或未经批准的身份信息。Digest 或不透明内容引用仍可能被关联，仍受隐私和访问政策约束，不能自动视为匿名数据。采样/脱敏不得静默取消单独要求的 Audit 义务；所需 Audit 发出失败时，必须遵循 I 批准的失败政策，普通 Logs/Trace 不得替代 Audit。

Metrics 必须保持低基数聚合，不得把请求、用户或内容特定值用作 Metric Label。Trace 采样会降低诊断覆盖率；Span 缺失不能证明执行阶段未发生。采样不得丢弃独立要求的 Audit 证据。Log 轮转、Trace 保留、Metric 聚合和 Audit 保留是不同政策，不得合并成一个遥测 TTL。以下事项在 I 批准前均为 OPEN：收集目的/范围、允许内容/属性清单、访问角色/导出目的地、保留与删除期限、法律保全与例外处理、跨区域/数据驻留、用户访问/更正/删除请求、Audit 完整性与防回滚要求。不得声称已批准任何保留期限、数据驻留保证或隐私政策；适用值仍为 NOT YET MEASURED 或 OPEN。

候选实现包括 OpenTelemetry API/SDK 与 W3C Trace Context、受控 OTel Collector/Pipeline、脱敏结构化应用 Logs、Prometheus 兼容聚合 Metrics，以及由 I 管辖的独立 Audit Store/Ledger。这些均为候选方案而非强制架构决定；Collector、Exporter、Backend、Dashboard 和存储选择须评估数据最小化、信任、访问、故障、驻留及 I 批准的保留政策。OTel Semantic Conventions（包括 GenAI conventions）是有版本的依赖，采用时必须固定版本；其存在不等于项目特定收集或隐私政策获批。确切 SDK/Exporter 版本、部署拓扑、生产覆盖率、数据驻留及保留配置均为 NOT YET MEASURED。

### 规范要求 — MUST

- **TR1C-TEL-MUST-01：** Trace、Metrics、Logs 与 Audit 必须保持为四种不同信号类别，分别具有独立目的和处理方式。
- **TR1C-TEL-MUST-02：** Trace 表示观察到的因果执行关系，不是完整业务事务记录。
- **TR1C-TEL-MUST-03：** Metrics 表示有界聚合测量，并使用低基数维度。
- **TR1C-TEL-MUST-04：** Logs 必须是结构化诊断记录，并受脱敏、访问控制及导出控制约束。
- **TR1C-TEL-MUST-05：** Audit 必须使用由 I 管辖的事件语义、身份/授权权威、完整性控制及保留政策。
- **TR1C-TEL-MUST-06：** `TraceId`、`RequestId`、`OperationId`、`Idempotency Key` 与 `Principal` 必须保持不同，不得相互替代。
- **TR1C-TEL-MUST-07：** `SpanId`、`ParentSpanId`、`CorrelationId`、`AttemptId`、`ProviderOperationId`、`ToolInvocationId` 与 `SessionId` 必须保留其定义含义及来源权威。
- **TR1C-TEL-MUST-08：** 外部 Trace Header 与 Baggage 属于不可信输入，必须在信任边界验证/净化或重新开始。
- **TR1C-TEL-MUST-09：** OTel Context 仅用于埋点/传播，不得替代 I 身份、授权、信任或 Audit 权威。
- **TR1C-TEL-MUST-10：** 即使普通 Logs 与 Trace 被保留或导出，也不得将其表述为不可变 Audit 证据。
- **TR1C-TEL-MUST-11：** 默认不得将完整 Prompt、Model 输出、Memory 内容及原始 Tool 参数写入普通 Logs。
- **TR1C-TEL-MUST-12：** 秘密、凭据、API Key、Bearer Token 与私钥必须排除在普通遥测之外。
- **TR1C-TEL-MUST-13：** Metric Label 不得包含原始 Prompt、Model 输出、Memory 内容、任意 Tool 参数、Principal/Tenant 标识、Session ID、Request ID 或 Operation ID。
- **TR1C-TEL-MUST-14：** 向不可信外部 Provider 转发 Trace/Baggage，必须有明确 Allowlist 和批准的边界行为。
- **TR1C-TEL-MUST-15：** Digest 或不透明内容引用仍受批准的隐私/访问政策约束，不得假定其匿名。
- **TR1C-TEL-MUST-16：** 采样、脱敏、轮转和聚合不得静默替代或抑制独立要求的 Audit 义务。
- **TR1C-TEL-MUST-17：** 保留、删除、访问、导出及法律保全行为必须遵循 I 批准的政策；批准前隐私和保留政策保持 `OPEN`。

### 规范要求 — MUST NOT

- **TR1C-TEL-MUSTNOT-01：** 不得仅因 Trace Span 缺失或事件被采样排除，就推断执行阶段缺失或业务失败。
- **TR1C-TEL-MUSTNOT-02：** 不得将 TraceId 用作 RequestId、OperationId、Idempotency Key 或 Principal。
- **TR1C-TEL-MUSTNOT-03：** 不得将 OTel Context、Baggage 或外部 Trace Header 视为身份、授权或信任证明。
- **TR1C-TEL-MUSTNOT-04：** 不得将普通 Logs、Trace、Dashboard、Metrics 或导出的遥测视为不可变 Audit 证据。
- **TR1C-TEL-MUSTNOT-05：** 在 I 批准适用政策之前，不得声称隐私/保留政策已批准或存在固定保留期限。

**证据与裁决边界：** C 负责集成遥测要求；I 负责身份、授权、信任治理、隐私政策及 Audit 权威。生产拓扑、覆盖率、SDK/Exporter 版本、数据驻留和保留配置均为 NOT YET MEASURED；隐私、保留、访问/导出及 Audit 完整性政策在 I 批准前均为 OPEN。候选技术不是已批准部署，不得把研究建议表述为生产事实。

## 11. Removed clauses

| Clause ID | Reason |
|---|---|
| None | TR1C-TEL-MUST-01–17 and MUSTNOT-01–05 retained. |

## 12. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Full session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
