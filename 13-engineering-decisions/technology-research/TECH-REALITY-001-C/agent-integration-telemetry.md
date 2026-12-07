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

## 10. 中文要点

Trace、Metrics、Logs、Audit 是四类不同信号。Trace 是因果观察，不是完整事务记录；Metrics 是低基数聚合测量；Logs 是可变诊断记录；Audit 由 I 管理。

TraceId、RequestId、OperationId、Idempotency Key 和 Principal 不可互换。OTel Context 不提供身份、授权、信任或审计权威。外部 Trace Header 和 Baggage 必须视为不可信输入。

普通遥测默认不得记录完整 Prompt、Model Output、Memory 内容、原始 Tool 参数和凭据。摘要、Digest 仍受隐私政策约束。采样和删除不得替代独立 Audit 义务。

隐私、保留期限、删除、数据驻留、Audit 完整性及反回滚仍须 I 批准；未测量事项保持 NOT YET MEASURED。

证据层：PROPOSED / OPEN / NOT YET MEASURED。
裁决 Owner：C 负责集成遥测；I 负责隐私、身份、授权、信任和 Audit。
不能证明：生产审计完整性、固定保留期限、部署拓扑或隐私批准。

## 11. Removed clauses

| Clause ID | Reason |
|---|---|
| None | TR1C-TEL-MUST-01–17 and MUSTNOT-01–05 retained. |

## 12. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Full session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
