# Provider Outcome and Execution Evidence / Provider Outcome 与执行证据

**Status: C-owned integration requirements proposal. Not cross-owner wire-frozen, not implementation approval, and not production deployment evidence.**

## 1. Purpose and authority boundary / 目的与权威边界

This document defines independently observable stages and evidence requirements for a request that may pass through an Agent, inference Provider, Tool runtime, Memory Brain and G Applied boundary.

It refines the C-owned integration requirements. It does not replace the canonical authority of other owners:

- **C** owns Agent/Provider integration, request and attempt correlation, handoff classification, and the evidence required at integration boundaries.
- **B** owns typed domain meaning and epistemic distinctions.
- **D** owns canonical lifecycle and Forget decisions.
- **E** owns derived-memory production.
- **G** owns ContextVersion and the Applied predicate.
- **H** owns BMCP schemas, wire protocol and protocol acknowledgements.
- **I** owns identity, authorization, trust governance and privacy policy.
- **Storage** owns durable commit and visibility mechanics.
- **A** owns system integration and deployment decisions.

A C-owned observation cannot establish an outcome owned by another authority. A Provider response cannot establish Brain Commit or G Applied.

## 2. The nine distinct stages / 九个不可合并阶段

The lifecycle is:

**Request → Attempt → Handoff → Provider Execution → Output Receipt → Validation → Tool Execution → Brain Commit → G Applied**

These are nine distinct stages. They MUST NOT be collapsed into a single `success`, `completed`, or `failed` state. Each stage has its own identity or evidence, owner, outcome and completion predicate. A stage may be absent only where its applicability is explicitly established; absence must not be inferred from missing telemetry.

### 2.1 Request

A Request is the logical inference or agent operation requested by an upstream caller. It expresses the caller's intent and scope, not a provider invocation.

A Request is identified independently of any individual execution attempt. It records, subject to the approved data policy:

- stable Request identity;
- authenticated caller/Principal reference established by I;
- operation purpose and declared scope;
- immutable logical input reference or digest;
- applicable policy and authorization context references;
- creation time and owning request authority.

A Request may exist without any Attempt. Creating a Request does not prove that a Provider was contacted.

**Request decision:** `REQUEST_RECORDED` means the logical request has been durably or authoritatively recorded by its owner. It does not mean execution started.

### 2.2 Attempt

An Attempt is one separately identifiable effort to execute a Request. A Request may have multiple Attempts, but each Attempt has its own immutable identity and evidence.

An Attempt records:

- Attempt identity and parent Request identity;
- Provider and Model references selected for this Attempt;
- adapter/runtime version;
- exact request digest and immutable final request reference;
- provider idempotency scope and key reference, where supported;
- authorization and policy decision references;
- attempt creation time and retry lineage.

A new Attempt is not a continuation of an old Attempt merely because it uses the same Request. Retry eligibility must be established from authoritative evidence, not inferred from a client timeout.

**Attempt decision:** `ATTEMPT_CREATED` means a distinct attempt record exists. It does not prove handoff or Provider execution.

### 2.3 Handoff

Handoff is the boundary-crossing event in which C submits the exact immutable final request to the named Provider. Handoff evidence describes submission and acceptance, not model execution.

The historical C handoff outcome vocabulary is:

| Outcome | Meaning | Required interpretation |
|---|---|---|
| `HANDOFF_ACCEPTED` | Evidence establishes that the Provider accepted the handed-off Attempt | Handoff fact accepted only; Provider execution completion remains separate |
| `HANDOFF_REJECTED` | Authoritative Provider rejection establishes that this Attempt was not accepted | Does not establish anything about a different Attempt |
| `NOT_INVOKED` | Positive evidence establishes that this Attempt did not cross the Provider egress boundary | Requires affirmative no-handoff evidence |
| `UNKNOWN` | The boundary crossing or its authoritative outcome cannot be established | Preserve uncertainty; reconcile |
| `IN_DOUBT` | Handoff or an external side effect may have occurred, but authoritative outcome is unavailable | Non-expiring until reconciled; suppress unsafe new Attempts |

`HANDOFF_ACCEPTED` is **not** `Inference Completed`. It does not establish that generation started, finished, produced a complete response, or passed validation.

A timeout, lost acknowledgement, socket close, process crash, empty queue, missing local record, or Provider lookup outage is not positive evidence for `NOT_INVOKED` or `HANDOFF_REJECTED`.

**Handoff decision:** the handoff outcome is classified only from evidence at the C-owned handoff boundary. Provider execution state must be recorded separately.

### 2.4 Provider Execution

Provider Execution is the Provider-side execution lifecycle for the accepted or possibly accepted Attempt.

Where authoritative Provider/runtime evidence exists, record the observed lifecycle independently:

- `EXECUTION_NOT_REPORTED`;
- `EXECUTION_STARTED`;
- `EXECUTION_RUNNING`;
- `EXECUTION_COMPLETED`;
- `EXECUTION_FAILED`;
- `EXECUTION_CANCELLED`;
- `EXECUTION_UNKNOWN`.

These are evidence states, not assumptions derived from handoff status. If the Provider does not expose execution lifecycle, record that limitation explicitly. Do not synthesize a start or completion event from an HTTP response, accepted submission, elapsed time, or client-side stream closure.

A Provider may report execution completion without supplying a complete output to the caller. Conversely, a received output does not independently prove that the Provider's internal execution lifecycle is fully known.

**Provider Execution decision:** completion requires authoritative execution-completion evidence under the Provider's declared semantics. If unavailable, use `UNKNOWN` or `NOT_REPORTED`, not an invented terminal state.

### 2.5 Output Receipt

Output Receipt is the observation that bytes, structured output, or stream content have arrived at the receiving integration boundary.

Receipt is separate from Provider Execution and separate from Validation.

Record, as applicable:

- original Attempt identity;
- Provider operation/reference where available;
- receipt event identity and source timestamp;
- receipt time recorded by the receiving system;
- stream or response completeness;
- content reference and integrity digest;
- transport and framing metadata;
- explicit partial, missing, malformed, or unavailable conditions.

Receipt states should distinguish `OUTPUT_COMPLETE`, `OUTPUT_PARTIAL`, `OUTPUT_MISSING`, `OUTPUT_INVALID_FRAMING`, and `OUTPUT_NOT_REPORTED`.

A partial stream is not a complete response. A successfully parsed transport envelope is not proof that the content is valid or trustworthy.

**Output Receipt decision:** receipt is complete only when the declared response/stream completion condition is satisfied and the received content is bound to the original Attempt.

### 2.6 Validation

Validation determines whether received output satisfies the declared structural, domain, safety and provenance requirements. It is not implied by receipt or Provider execution completion.

Validation evidence identifies:

- the exact output reference and digest being validated;
- schema/parser and validator identity and version;
- validation policy and rule-set version;
- validation time and validation authority;
- individual check results or a stable result reference;
- explicit rejection, partial-validation or not-run status.

At minimum, distinguish:

- structural parsing;
- declared-format/schema validation;
- domain validation under the relevant domain authority;
- safety and policy validation;
- provenance and source-integrity checks.

A successful parser establishes only that the input conforms to the parser's accepted structure. It does not establish factual correctness, authorization, or canonical-memory eligibility.

Model self-critique, model confidence, Provider metadata, and duplicated copies of the same output are not independent validation.

**Validation decision:** `VALIDATED` applies only to the exact output digest and declared validation scope. Any changed output requires a new validation event.

### 2.7 Tool Execution

Tool Execution is a separately authorized and evidenced operation. A model-generated ToolCallProposal is not a Tool invocation, and Tool authorization is not implied by inference validation.

Before execution:

- I authorization must establish the authenticated Principal, action, resource, scope and applicable policy;
- the Tool runtime must assign its own invocation/execution identity;
- the exact arguments or immutable argument reference must be bound to that invocation;
- applicable D lifecycle and Forget restrictions must be checked;
- side-effect and idempotency semantics must be explicit.

During and after execution, preserve invocation, authorization, start, completion, failure, cancellation, and result evidence as distinct observations.

Tool outcomes must distinguish at least:

- `TOOL_NOT_INVOKED`;
- `TOOL_AUTHORIZATION_DENIED`;
- `TOOL_EXECUTION_STARTED`;
- `TOOL_EXECUTION_SUCCEEDED`;
- `TOOL_EXECUTION_FAILED`;
- `TOOL_EXECUTION_UNKNOWN`;
- `TOOL_EXECUTION_IN_DOUBT`;
- `TOOL_EXECUTION_CANCELLED`.

A Tool result is evidence about the Tool operation. It is not automatically a verified fact, Brain Commit, or G Applied event.

**Tool Execution decision:** success requires the Tool runtime's authoritative completion evidence. When side effects may have occurred but cannot be determined, preserve `IN_DOUBT` and reconcile rather than blindly retrying.

### 2.8 Brain Commit

Brain Commit is the canonical write/commit decision and durable state transition under the relevant Brain, D, Storage and I authorities.

C may submit a candidate or integration request. C, an Agent, a Provider, and a Tool do not thereby gain authority to commit canonical Memory.

A Brain Commit decision must identify:

- the canonical operation and its owning authority;
- the exact candidate/input reference and digest;
- the relevant authorization decision and Principal;
- D lifecycle/Forget decision and current fence/version;
- the applicable Storage transaction or commit reference;
- the commit result and durable visibility evidence;
- the authoritative event time and recorded time.

Commit preparation, validation, or queue admission is not a commit. A successful Provider response or Tool execution is not a commit.

#### Commit-boundary revalidation / 提交边界内重新验证

All compare-and-swap (CAS), Lease, version, fencing, lifecycle, authorization and other authoritative preconditions MUST be revalidated at the actual commit boundary.

A check performed only during preparation is insufficient. State may change between preparation and commit because of concurrent writers, lease expiry, revocation, Forget, policy changes, retries or recovery.

The commit operation must therefore establish that the conditions it relies on are still current at its linearization/commit boundary. If a condition cannot be revalidated atomically with the commit, the operation must use an owner-approved serialization or fencing mechanism that provides an equivalent guarantee. A stale preflight result must not authorize a write.

A failed CAS, expired Lease, changed fence, revoked authorization, or changed lifecycle condition must prevent commit and produce an explicit conflict/rejection/retry-required result. Retrying requires a fresh evaluation under the owning authority.

**Brain Commit decision:** `COMMITTED` requires authoritative durable commit evidence. `PREPARED`, `ACCEPTED`, `QUEUED`, or `VALIDATED` must not be reported as committed.

### 2.9 G Applied

G Applied is the independent predicate that the relevant committed state has been applied to the applicable ContextVersion or context-inclusion boundary under G's authority.

It is not implied by:

- Request creation;
- Attempt creation;
- `HANDOFF_ACCEPTED`;
- Provider Execution completion;
- Output Receipt;
- Validation;
- Tool Execution success;
- Brain Commit;
- a successful API response or acknowledgement from a non-G owner.

Evidence for G Applied must bind the relevant canonical operation/commit reference, applicable ContextVersion, and G-owned Applied decision or receipt.

If G has not produced authoritative evidence, the Applied state is `NOT_YET_APPLIED`, `UNKNOWN`, or `NOT_REPORTED` as appropriate. C must not manufacture an Applied result from an upstream event.

**G Applied decision:** only G can establish the Applied predicate. Brain Commit and G Applied remain distinct outcomes.

## 3. Cross-stage evidence and identity / 跨阶段证据与身份

The evidence graph must preserve relationships without collapsing identities.

| Evidence/identity | Purpose | Authority |
|---|---|---|
| RequestId / RequestRef | Logical request identity | Owning request authority |
| AttemptId / AttemptRef | One execution attempt | C/runtime contract |
| ProviderRef / ModelRef | Configured Provider and Model identity | Integration configuration |
| ProviderOperationRef | Provider-issued execution handle | Provider, if available |
| HandoffEvidenceRef | Evidence of the C handoff boundary | C |
| OutputRef / OutputDigest | Received content and integrity reference | Receiving boundary |
| ValidationRef | Validation event and scope | Declared validator/owner |
| ToolInvocationId | One Tool invocation | Tool runtime |
| OperationId | One Brain domain operation | Brain/D authority |
| CommitRef | Durable canonical commit | Storage/Brain authority |
| ContextVersion | Context version under evaluation | G |
| AppliedEvidenceRef | G Applied decision evidence | G |
| TraceId / CorrelationRef | Causal or cross-boundary correlation | Instrumentation/contract |

RequestId, AttemptId, OperationId, ProviderOperationRef, ToolInvocationId, TraceId, CorrelationRef, idempotency key and Principal are different identifiers. None may be substituted for another.

### 3.1 Minimum evidence record

An evidence record should contain, where applicable:

- event identity and event type;
- stage identity and parent-stage reference;
- source/owner authority;
- source event time and local `recorded_at` as separate values;
- immutable payload reference and digest rather than unrestricted raw content;
- outcome and explicit uncertainty/missing-data state;
- schema, validator, adapter or policy version;
- authorization, lifecycle, fencing and commit references;
- retry lineage and idempotency scope;
- provenance and reconciliation references.

Provider-native metadata should be preserved where available and safe. Missing values must use explicit semantics:

| State | Meaning |
|---|---|
| `UNAVAILABLE` | The source or capability cannot provide the field |
| `NOT_REPORTED` | The field is supported, but absent from this observation |
| `UNKNOWN` | The system cannot determine the value |
| `NOT_APPLICABLE` | The field does not apply to this event |

Do not substitute zero, empty string, fabricated timestamps, or guessed Provider identifiers for missing evidence.

## 4. Retry, idempotency and reconciliation / 重试、幂等与对账

Retry is a new execution decision, not an automatic consequence of a timeout.

A retry decision must consider:

1. authoritative current Attempt state;
2. whether the prior handoff crossed the egress boundary;
3. Provider idempotency and lookup guarantees;
4. possible external side effects;
5. current I authorization;
6. current D lifecycle/Forget restrictions;
7. current request, policy and lease/fence conditions.

If handoff may have occurred, reconcile the same Attempt and Provider idempotency key before creating another Attempt. If the Provider cannot authoritatively identify or reconcile the same operation, preserve `IN_DOUBT`; do not claim exactly-once execution.

Provider idempotency and Brain idempotency are different namespaces and authorities. Neither implies exactly-once execution across external side effects.

Late results must be appended as new immutable observations associated with the original Attempt. Identical duplicates may reference the original digest. Conflicting results must both be preserved and marked for reconciliation; last-write-wins is not an acceptable evidence policy.

Cancellation is a request to stop. It does not prove Provider execution stopped, Tool side effects were rolled back, or a Brain operation was cancelled before commit.

## 5. Historical evidence and current status / 历史证据与当前状态

Historical H 1.2.15 material includes bounded local validator and CI evidence. It is relevant as historical engineering evidence only.

That historical evidence does not establish:

- a current production deployment of H 1.2.15;
- current H wire freeze or joint C/H acceptance;
- production issuer authentication or key registration/custody;
- live gateway enforcement;
- production replay/anti-rollback guarantees;
- deployed integration with I, D or Storage;
- end-to-end Provider-to-Brain-to-G Applied completion.

H 1.2.15 must therefore be described as a historical candidate/test reference, not as a currently deployed production authority. Current deployment and cross-owner acceptance status: **NOT YET MEASURED**.

The following remain unproven unless separately supported by exact, current, owner-authoritative evidence:

- production Provider handoff and execution integration;
- end-to-end stage evidence continuity;
- atomic commit-boundary revalidation in the deployed Brain/Storage path;
- end-to-end G Applied evidence;
- production exactly-once external side-effect behavior.

## 6. Normative requirements / 规范要求

The following requirements are C-owned integration requirements proposed by this document. They do not independently freeze another owner's schema, wire contract, authorization policy, lifecycle semantics or implementation.

### MUST

- **TR1C-POE-MUST-01** — The nine lifecycle stages Request, Attempt, Handoff, Provider Execution, Output Receipt, Validation, Tool Execution, Brain Commit and G Applied MUST remain independently identifiable and independently decidable.
- **TR1C-POE-MUST-02** — A Request MUST have a logical identity independent of all Attempts and Provider operations.
- **TR1C-POE-MUST-03** — Each Attempt MUST have its own immutable identity, parent Request reference and outcome evidence.
- **TR1C-POE-MUST-04** — Handoff classification MUST be based on evidence at the C-owned egress boundary and MUST NOT be inferred from downstream output or timeout alone.
- **TR1C-POE-MUST-05** — `HANDOFF_ACCEPTED` MUST mean acceptance of the handoff fact only and MUST NOT be interpreted as Inference Completed.
- **TR1C-POE-MUST-06** — Provider Execution lifecycle MUST be recorded separately from Handoff and MUST use explicit unknown/not-reported states when authoritative lifecycle evidence is unavailable.
- **TR1C-POE-MUST-07** — Output Receipt MUST be recorded separately from Provider Execution and MUST preserve partial, missing and complete response distinctions.
- **TR1C-POE-MUST-08** — Validation MUST bind to the exact received output reference/digest and MUST identify its validation scope, rules and result.
- **TR1C-POE-MUST-09** — Tool authorization, invocation, execution and side-effect outcome MUST be independently identified and evidenced.
- **TR1C-POE-MUST-10** — Brain Commit MUST be established only by the relevant canonical authority and durable commit evidence.
- **TR1C-POE-MUST-11** — G Applied MUST be established only by G-owned evidence and MUST remain distinct from Brain Commit.
- **TR1C-POE-MUST-12** — Stage transitions and late/duplicate observations MUST preserve immutable provenance and source/recorded timestamps.
- **TR1C-POE-MUST-13** — Missing Provider or runtime metadata MUST use explicit `UNAVAILABLE`, `NOT_REPORTED`, `UNKNOWN` or `NOT_APPLICABLE` semantics.
- **TR1C-POE-MUST-14** — An ambiguous handoff MUST be reconciled against the same Attempt and Provider idempotency identity before a new Attempt is considered.
- **TR1C-POE-MUST-15** — Provider idempotency, Brain idempotency and Tool idempotency MUST remain separate scopes and authorities.
- **TR1C-POE-MUST-16** — Late and duplicate outcomes MUST be appended as observations; conflicting outcomes MUST be preserved for reconciliation.
- **TR1C-POE-MUST-17** — Every CAS, Lease, fence, version, lifecycle, authorization and other authoritative precondition relied on by a write MUST be revalidated at the actual commit boundary.
- **TR1C-POE-MUST-18** — If commit-boundary revalidation cannot be performed atomically, the write path MUST use an owner-approved serialization or fencing mechanism with an equivalent guarantee.
- **TR1C-POE-MUST-19** — A failed or stale commit precondition MUST prevent the commit; a retry MUST obtain fresh authoritative decisions.
- **TR1C-POE-MUST-20** — C MUST preserve the authority boundary: it may report integration evidence but MUST NOT declare B domain truth, D lifecycle acceptance, Storage commit, or G Applied.
- **TR1C-POE-MUST-21** — Historical H 1.2.15 validator/CI results MUST be labeled historical bounded evidence and MUST NOT be presented as current production deployment or trust proof.
- **TR1C-POE-MUST-22** — Cancellation MUST be recorded as a cancellation request/outcome and MUST NOT be treated as proof of stopped execution or rolled-back side effects.
- **TR1C-POE-MUST-23** — User-visible delivery MUST remain distinct from Provider execution, output receipt, validation, Tool execution, Brain Commit and G Applied.

### MUST NOT

- **TR1C-POE-MUSTNOT-01** — The system MUST NOT merge adjacent lifecycle stages into one success/failure status.
- **TR1C-POE-MUSTNOT-02** — The system MUST NOT equate HTTP success, Provider acceptance, Provider execution completion, output receipt or parse success with canonical operation success.
- **TR1C-POE-MUSTNOT-03** — The system MUST NOT infer `NOT_INVOKED` or `HANDOFF_REJECTED` from timeout, lost acknowledgement, socket closure, process crash, empty queue or lookup outage alone.
- **TR1C-POE-MUSTNOT-04** — A write MUST NOT rely solely on CAS, Lease, authorization, lifecycle or fence checks performed during preparation if those conditions can change before commit.
- **TR1C-POE-MUSTNOT-05** — The system MUST NOT overwrite prior outcome evidence with a late, duplicate or conflicting result.
- **TR1C-POE-MUSTNOT-06** — Historical H 1.2.15 test evidence MUST NOT be represented as proof of current production deployment, production trust registration or end-to-end Applied behavior.

## 7. Open validation status / 待验证状态

| Area | Status |
|---|---|
| Nine-stage semantic separation | Defined as C-owned proposal |
| Handoff outcome vocabulary | Historical C semantic proposal; current joint binding OPEN |
| Provider execution lifecycle evidence | Provider-specific support NOT YET MEASURED |
| Output receipt completeness evidence | End-to-end integration NOT YET MEASURED |
| Independent validation implementation | NOT YET MEASURED |
| Tool authorization and side-effect integration | Cross-owner implementation NOT YET MEASURED |
| Commit-boundary CAS/Lease/fence revalidation | Deployed path NOT YET MEASURED |
| G Applied evidence continuity | End-to-end integration NOT YET MEASURED |
| Current H 1.2.15 production deployment | NOT YET MEASURED; historical evidence only |

---
