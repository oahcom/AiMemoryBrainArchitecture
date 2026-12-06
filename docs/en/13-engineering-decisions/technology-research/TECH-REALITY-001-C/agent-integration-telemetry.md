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
