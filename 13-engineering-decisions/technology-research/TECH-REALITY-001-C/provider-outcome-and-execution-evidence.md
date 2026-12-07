# Provider Outcome and Execution Evidence / Provider Outcome 与执行证据

**Owner:** C — Agent Integration
**Status:** C-owned integration requirements proposal; NOT CROSS-OWNER WIRE-FROZEN; not implementation approval or production deployment evidence.
**Evidence layer:** PROPOSED; HISTORICAL_ONLY for H 1.2.15 historical evidence; NOT YET MEASURED for outstanding runtime validation.
**Scope:** Independently observable stages and evidence for Agent, Provider, Tool, Memory Brain and G Applied.

## 1. Purpose and authority

C owns Agent/Provider integration, Request/Attempt correlation, handoff classification and integration-boundary evidence.

| Owner | Decision authority |
|---|---|
| A | System integration and deployment |
| B | Typed domain meaning and epistemic distinctions |
| C | Agent/Provider integration and handoff evidence |
| D | Canonical lifecycle and Forget |
| E | Derived-memory production |
| G | ContextVersion and Applied predicate |
| H | BMCP schemas, wire protocol and ACK |
| I | Identity, authorization, trust and privacy |
| Storage | Durable commit and visibility |

A C-owned observation cannot establish an outcome owned by another authority. Provider response cannot establish Brain Commit or G Applied.

## 2. Nine independently decidable stages

The lifecycle is:

`Request → Attempt → Handoff → Provider Execution → Output Receipt → Validation → Tool Execution → Brain Commit → G Applied`

| Stage | Evidence and completion boundary | Owner |
|---|---|---|
| Request | Logical caller intent and scope; identity independent of Provider invocation | Owning request authority / C integration |
| Attempt | One separately identifiable execution effort, immutable identity and parent Request | C/runtime |
| Handoff | Exact immutable final request crosses C's egress boundary; acceptance is not execution | C |
| Provider Execution | Provider-side execution lifecycle based on authoritative Provider/runtime evidence | Provider/H |
| Output Receipt | Bytes, structured output or stream arrive at receiving boundary; partial/missing/complete distinguished | Receiving integration |
| Validation | Exact output reference/digest, scope, rules, validator and result | Declared validator/domain Owner |
| Tool Execution | Separately authorized invocation, execution and side-effect evidence | I for authorization; Tool runtime for execution |
| Brain Commit | Canonical decision and durable state transition | Brain/D/I/Storage authorities |
| G Applied | Applied predicate for relevant ContextVersion or inclusion boundary | G |

A stage's absence must not be inferred from missing telemetry. The nine stages MUST NOT be collapsed into a generic success, completed or failed state.

### 2.1 Evidence states

Handoff vocabulary:
- `HANDOFF_ACCEPTED`: handoff accepted only.
- `NOT_INVOKED`: affirmative evidence establishes the Attempt did not cross Provider egress.
- `UNKNOWN`: boundary crossing or authoritative outcome cannot be established.
- `IN_DOUBT`: handoff or side effect may have occurred, but authoritative outcome is unavailable; preserve until reconciled and suppress unsafe new Attempts.

Provider execution evidence:
- `EXECUTION_NOT_REPORTED`
- `EXECUTION_STARTED`
- `EXECUTION_RUNNING`
- `EXECUTION_COMPLETED`
- `EXECUTION_FAILED`
- `EXECUTION_CANCELLED`
- `EXECUTION_UNKNOWN`

Output receipt distinguishes `OUTPUT_COMPLETE`, `OUTPUT_PARTIAL`, `OUTPUT_MISSING`, `OUTPUT_INVALID_FRAMING` and `OUTPUT_NOT_REPORTED`.

Tool outcomes distinguish `TOOL_NOT_INVOKED`, `TOOL_AUTHORIZATION_DENIED`, `TOOL_EXECUTION_STARTED`, `TOOL_EXECUTION_SUCCEEDED`, `TOOL_EXECUTION_FAILED`, `TOOL_EXECUTION_UNKNOWN`, `TOOL_EXECUTION_IN_DOUBT` and `TOOL_EXECUTION_CANCELLED`.

Missing metadata retains `UNAVAILABLE`, `NOT_REPORTED`, `UNKNOWN` or `NOT_APPLICABLE`; never substitute fabricated IDs, timestamps, zero or empty values.

### 2.2 Commit and concurrency boundary

All CAS, Lease, version, fencing, lifecycle, authorization and other authoritative preconditions MUST be revalidated at the actual commit boundary.

A preparation-time check alone is insufficient where concurrent writers, lease expiry, revocation, Forget, policy changes, retry or recovery can change state before Commit.

If atomic revalidation is unavailable, the write path MUST use an Owner-approved serialization or fencing mechanism with equivalent guarantee. A failed or stale precondition prevents Commit; retry requires fresh authoritative decisions.

`PREPARED`, `ACCEPTED`, `QUEUED` or `VALIDATED` is not `COMMITTED`. Only authoritative durable commit evidence establishes Commit. Only G-owned evidence establishes Applied.

## 3. Cross-stage evidence and identity

| Reference | Authority |
|---|---|
| RequestId / RequestRef | Owning request authority |
| AttemptId / AttemptRef | C/runtime |
| ProviderRef / ModelRef | Integration configuration |
| ProviderOperationRef | Provider, if available |
| HandoffEvidenceRef | C |
| OutputRef / OutputDigest | Receiving boundary |
| ValidationRef | Declared validator/Owner |
| ToolInvocationId | Tool runtime |
| OperationId | Brain/D |
| CommitRef | Storage/Brain |
| ContextVersion / AppliedEvidenceRef | G |
| TraceId / CorrelationRef | Instrumentation/agreed contract |

These identifiers are distinct: Request, Attempt, Operation, Provider operation, Tool invocation, Trace, Correlation, idempotency key and Principal cannot substitute for one another.

A minimum evidence record retains applicable event/stage identity, parent reference, source authority, source event time, recorded time, immutable payload reference/digest, explicit uncertainty, schema/validator/policy version, authorization/lifecycle/fence/commit references, retry lineage, idempotency scope and reconciliation references.

## 4. Retry, idempotency and reconciliation

Retry is a new execution decision, not an automatic consequence of timeout.

Before retry, consider:
1. Authoritative current Attempt state.
2. Whether the prior handoff crossed egress.
3. Provider idempotency and lookup guarantees.
4. Possible external side effects.
5. Current I authorization.
6. Current D lifecycle/Forget restrictions.
7. Current request, policy and lease/fence conditions.

If handoff may have occurred, reconcile the same Attempt and Provider idempotency key before creating another Attempt. If the Provider cannot authoritatively identify or reconcile the operation, preserve `IN_DOUBT`; do not claim exactly-once execution.

Provider, Brain and Tool idempotency are separate scopes and authorities. Late results are appended as immutable observations. Conflicting results are both preserved for reconciliation; last-write-wins is not an acceptable evidence policy.

Cancellation is a request to stop. It does not prove Provider execution stopped, Tool side effects rolled back or Brain operation was cancelled before Commit.

## 5. Historical evidence and current status

H Unified `1.2.15` validator/CI material is **HISTORICAL_ONLY**.

It does not establish:
- Current production deployment or H wire freeze.
- Joint C/H acceptance.
- Production issuer authentication or key registration/custody.
- Live gateway enforcement.
- Production replay/anti-rollback guarantees.
- Deployed I/D/Storage integration.
- End-to-end Provider-to-Brain-to-G Applied completion.

Current H 1.2.15 deployment and cross-Owner acceptance: **NOT YET MEASURED**.

## 6. Normative requirements

The following are C-owned integration proposals. They do not independently freeze another Owner's schema, wire contract, authorization, lifecycle or implementation.

### MUST

- **TR1C-POE-MUST-01:** Nine lifecycle stages remain independently identifiable and decidable.
- **TR1C-POE-MUST-02:** Request has logical identity independent of Attempts and Provider operations.
- **TR1C-POE-MUST-03:** Each Attempt has immutable identity, parent Request reference and outcome evidence.
- **TR1C-POE-MUST-04:** Handoff classification uses C-owned egress evidence, not downstream output or timeout alone.
- **TR1C-POE-MUST-05:** `HANDOFF_ACCEPTED` means handoff acceptance only, not Inference Completed.
- **TR1C-POE-MUST-06:** Provider Execution is recorded separately from Handoff, with explicit unknown/not-reported states.
- **TR1C-POE-MUST-07:** Output Receipt is separate from Provider Execution and preserves partial, missing and complete distinctions.
- **TR1C-POE-MUST-08:** Validation binds exact received output reference/digest and identifies scope, rules and result.
- **TR1C-POE-MUST-09:** Tool authorization, invocation, execution and side-effect outcome are independently identified and evidenced.
- **TR1C-POE-MUST-10:** Brain Commit requires relevant canonical authority and durable commit evidence.
- **TR1C-POE-MUST-11:** G Applied requires G-owned evidence and remains distinct from Brain Commit.
- **TR1C-POE-MUST-12:** Stage transitions and late/duplicate observations preserve immutable provenance and source/recorded timestamps.
- **TR1C-POE-MUST-13:** Missing Provider/runtime metadata uses explicit `UNAVAILABLE`, `NOT_REPORTED`, `UNKNOWN` or `NOT_APPLICABLE`.
- **TR1C-POE-MUST-14:** Ambiguous handoff is reconciled against the same Attempt and Provider idempotency identity before another Attempt.
- **TR1C-POE-MUST-15:** Provider, Brain and Tool idempotency remain separate scopes and authorities.
- **TR1C-POE-MUST-16:** Late/duplicate outcomes are appended; conflicting outcomes remain for reconciliation.
- **TR1C-POE-MUST-17:** Every authoritative CAS, Lease, fence, version, lifecycle and authorization precondition is revalidated at actual Commit.
- **TR1C-POE-MUST-18:** If atomic Commit-boundary revalidation is unavailable, use Owner-approved serialization/fencing with equivalent guarantee.
- **TR1C-POE-MUST-19:** Failed/stale Commit precondition prevents Commit; retry obtains fresh authoritative decisions.
- **TR1C-POE-MUST-20:** C reports integration evidence but does not declare B domain truth, D lifecycle acceptance, Storage Commit or G Applied.
- **TR1C-POE-MUST-21:** Historical H 1.2.15 validator/CI results remain bounded historical evidence, not current production or trust proof.
- **TR1C-POE-MUST-22:** Cancellation is recorded as request/outcome, not proof of stopped execution or rolled-back side effects.
- **TR1C-POE-MUST-23:** User-visible delivery remains distinct from Provider execution, receipt, validation, Tool execution, Brain Commit and G Applied.

### MUST NOT

- **TR1C-POE-MUSTNOT-01:** Do not merge adjacent lifecycle stages into one success/failure status.
- **TR1C-POE-MUSTNOT-02:** Do not equate HTTP success, Provider acceptance/execution, receipt or parse success with canonical operation success.
- **TR1C-POE-MUSTNOT-03:** Do not infer `NOT_INVOKED` or `HANDOFF_REJECTED` from timeout, lost ACK, socket closure, crash, empty queue or lookup outage alone.
- **TR1C-POE-MUSTNOT-04:** A write cannot rely solely on preparation-time CAS, Lease, authorization, lifecycle or fence checks if they can change before Commit.
- **TR1C-POE-MUSTNOT-05:** Do not overwrite prior outcome evidence with late, duplicate or conflicting results.
- **TR1C-POE-MUSTNOT-06:** Historical H 1.2.15 test evidence is not proof of current production deployment, trust registration or end-to-end Applied behavior.

## 7. OPEN validation status

| Area | Status |
|---|---|
| Nine-stage semantic separation | C-owned proposal |
| Handoff vocabulary | Historical C proposal; current joint binding OPEN |
| Provider execution lifecycle support | NOT YET MEASURED |
| Output receipt completeness | NOT YET MEASURED |
| Independent validation implementation | NOT YET MEASURED |
| Tool authorization/side-effect integration | Cross-Owner implementation NOT YET MEASURED |
| Commit-boundary CAS/Lease/fence revalidation | Deployed path NOT YET MEASURED |
| G Applied evidence continuity | NOT YET MEASURED |
| H 1.2.15 production deployment | NOT YET MEASURED; historical evidence only |

## 8. 中文要点

九阶段必须独立观察和判定。Handoff 接受不代表推理完成；Output Receipt 不代表 Validation；Tool 成功不代表 Brain Commit；Brain Commit 不代表 G Applied。

Request、Attempt、Provider、Tool、Operation、Trace、Correlation 和 Principal 身份不可互换。超时和 ACK 丢失不能证明未执行。迟到和冲突结果必须保留；非幂等副作用不得盲目重试。

所有 CAS、Lease、版本、Fence、Lifecycle 和 Authorization 前置条件必须在实际 Commit 边界重新验证。取消不等于回滚。H 1.2.15 仅为历史证据。所有未测量状态和 OPEN 项继续保留。

证据层：PROPOSED / HISTORICAL_ONLY / NOT YET MEASURED。
裁决 Owner：C 负责集成语义；B、D、G、H、I、Storage 等保留各自权威。
不能证明：生产部署、跨 Owner 接受、 exactly-once、Commit 或 Applied。

## 9. Removed clauses

| Clause ID | Reason |
|---|---|
| None | No numbered normative clause removed. |

## 10. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Full session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
