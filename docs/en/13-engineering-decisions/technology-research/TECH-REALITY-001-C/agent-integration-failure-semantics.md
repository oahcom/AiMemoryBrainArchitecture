# Agent Integration Failure Semantics

## 1. Purpose and status model

This document defines C-side failure classification, retry safety, state placement, and authority handoff for Agent, Provider, Tool, and Brain integration. It is a semantic and operational contract proposal, not proof that any runtime or Provider has implemented these rules. Cross-owner requirements remain subject to the relevant Owner contracts.

The following states are distinct:

- `FAILED`: the operation or attempt is known not to have completed successfully, and there is sufficient evidence to classify the failure. This state does not imply that no earlier side effect occurred.
- `INDETERMINATE`: available evidence cannot establish whether the operation or a side effect occurred, or cannot establish its terminal outcome. This is a first-class state, not a subtype of `FAILED`.
- `PARTIAL`: some explicitly identifiable work or effects completed, but the requested operation as a whole did not reach its required terminal condition.

A state describes the evidence-backed disposition of the relevant operation or attempt. It MUST NOT be inferred solely from an HTTP status, timeout, missing acknowledgement, process exit, or retry result.

### 1.1 Retry and reconciliation rules

1. Retry is permitted only when the relevant operation's retry safety is established and the same Attempt/idempotency scope is preserved where required.
2. If an external side effect may already have occurred, reconcile the original operation with its authoritative target before retrying.
3. A new Attempt MUST NOT be used to conceal an unresolved prior Attempt.
4. A retry that later succeeds is a later successful attempt. It MUST NOT rewrite the original attempt as successful.
5. Record each attempt and each late, duplicate, or conflicting observation separately. Do not overwrite history with a synthesized success.
6. `INDETERMINATE` MUST enter reconciliation. It MUST NOT be reported as success or as a confirmed failure while the side effect remains unknown.
7. Retry policy is bounded by the relevant Provider, Tool, authorization, lifecycle, and idempotency contracts. C cannot override those authorities.

## 2. Failure classification

### FS-01 — Transport failure

- **Record ID:** TR1C-FS-001
- **Classification:** DNS failure, connection refusal, connection loss, TLS/transport error, or interrupted request/response transport.
- **Determination:** Classify as a transport failure only from transport evidence. If evidence positively establishes that the request did not cross the handoff boundary, the attempt may be `FAILED` with a `NOT_INVOKED` disposition. If handoff may have occurred but no authoritative outcome is available, use `INDETERMINATE`.
- **Retry:** Conditional. Retry after positive proof of non-invocation, or after reconciling the same Attempt and idempotency scope. A transport error after send is not sufficient retry permission.
- **Duplicate side-effect risk:** None only when non-invocation is positively established. Otherwise possible; treat as high until reconciled.
- **State placement:** `FAILED` for proven pre-handoff failure; `INDETERMINATE` when handoff or execution may have occurred.
- **Adjudicating authority:** C classifies its transport observation; H adjudicates protocol/handoff evidence where applicable; the Provider's authoritative operation lookup is needed to resolve Provider execution.

### FS-02 — Provider rejection

- **Record ID:** TR1C-FS-002
- **Classification:** A Provider returns an explicit rejection response for the submitted request, including a request-level invalid or unsupported operation response.
- **Determination:** The response must be an attributable Provider response for the same Attempt. A gateway error, local exception, or uncorrelated response is not automatically a Provider rejection. Confirm whether the rejection guarantees that no execution or side effect occurred.
- **Retry:** Normally no retry for an unchanged invalid request. A corrected request may be submitted as a new Attempt after the rejection is recorded. Retry of the same request is allowed only if the Provider's documented semantics establish that it is safe.
- **Duplicate side-effect risk:** Low only when the rejection contract proves no execution. Otherwise unknown and must be treated as possible.
- **State placement:** `FAILED` when rejection and non-execution are established; `INDETERMINATE` when the Provider's response does not settle execution.
- **Adjudicating authority:** C records and classifies the response; the Provider contract/source governs Provider rejection semantics; H governs applicable protocol mapping.

### FS-03 — Rate limiting

- **Record ID:** TR1C-FS-003
- **Classification:** Explicit Provider or service throttling, such as a Provider-native rate-limit response or an authoritative quota decision.
- **Determination:** Preserve the native status, response identity, quota scope, and retry guidance when reported. Do not infer rate limiting from a generic timeout or an unrelated 5xx response.
- **Retry:** Conditional on the Provider's retry guidance, bounded backoff, quota scope, and proof or reconciliation of the original Attempt. A retry after a definitive pre-execution throttle rejection may use a new Attempt if the contract requires it.
- **Duplicate side-effect risk:** Low when the throttle response guarantees rejection before execution; otherwise possible. A `Retry-After` value does not prove non-execution.
- **State placement:** `FAILED` for a definitive rejected Attempt; `INDETERMINATE` if execution status is unresolved. A workflow with completed independent work and a throttled remaining stage may be `PARTIAL`.
- **Adjudicating authority:** C owns retry orchestration at its boundary; the Provider contract governs throttle semantics; I adjudicates authorization/quota policy where the limit is policy-controlled.

### FS-04 — Content filtering or safety refusal

- **Record ID:** TR1C-FS-004
- **Classification:** An attributable Provider safety refusal, content-filter event, or policy-filtered response.
- **Determination:** Preserve the Provider's explicit refusal/filter indication and the affected response scope. Do not infer a filter decision from empty output, truncation, parser failure, or generic error text.
- **Retry:** Do not automatically retry the same content to evade the refusal. A materially changed request may be considered only through the applicable policy and authorization path; it is not a replay of the original successful operation.
- **Duplicate side-effect risk:** Normally low for a generation-only refusal, but must not be assumed for a request that combines generation with external Tool effects or other side-effecting stages.
- **State placement:** `FAILED` for a terminal refusal of the requested generation; `PARTIAL` if separately authorized earlier stages completed; `INDETERMINATE` if an external side effect remains unresolved.
- **Adjudicating authority:** The Provider governs its filter signal; I governs applicable policy and authorization; B governs domain classification of any resulting candidate content. C records the integration outcome and does not override the refusal.

### FS-05 — Validation failure

- **Record ID:** TR1C-FS-005
- **Classification:** A response, event stream, Tool result, or integration envelope fails an applicable schema, structural, integrity, or semantic validation check.
- **Determination:** Identify the exact validation layer and rule. A parse failure, schema mismatch, signature failure, domain validation failure, and missing optional metadata are not interchangeable. Missing data must use the applicable unavailable/unknown/not-reported semantics rather than being fabricated.
- **Retry:** Do not retry unchanged invalid data merely to seek a pass. A corrected request or a new response may be attempted only when its cause is understood and the original Attempt's side-effect status is resolved.
- **Duplicate side-effect risk:** Possible if validation occurs after Provider invocation or Tool execution. Validation failure does not roll back an earlier effect.
- **State placement:** `FAILED` if the relevant stage definitively failed and no unresolved side effect remains; `PARTIAL` if earlier independent stages completed; `INDETERMINATE` if execution or external effects remain unknown.
- **Adjudicating authority:** C owns C-envelope and adapter validation; H owns applicable wire/schema validation; I owns cryptographic trust and authorization evidence; B owns domain meaning and claim validation.

### FS-06 — Authorization failure

- **Record ID:** TR1C-FS-006
- **Classification:** An authoritative denial, missing required permission, invalid Principal, invalid delegation, tenant/scope mismatch, or failed authorization evidence check.
- **Determination:** The denial must be attributable to the authoritative authorization boundary. An Agent payload, Session identifier, Provider response, or local C policy guess is not an authorization decision.
- **Retry:** No retry under unchanged identity, delegation, policy, and scope. A later request may be considered only after the authoritative permission or context has legitimately changed and is re-evaluated.
- **Duplicate side-effect risk:** None for a denial proven to occur before dispatch or resource access. If denial is discovered after an external side effect, classify that effect separately and reconcile it.
- **State placement:** `FAILED` for a definitive pre-execution denial; `INDETERMINATE` if an earlier side effect may have occurred; `PARTIAL` if independent authorized stages already completed.
- **Adjudicating authority:** I alone owns Principal resolution, delegation, permission decisions, and authorization evidence. D owns lifecycle/Forget fences where relevant. C records the denial and MUST NOT issue substitute authorization.

### FS-07 — Side effect uncertain

- **Record ID:** TR1C-FS-007
- **Classification:** A Tool, Provider, or Brain operation may have caused an external or durable side effect, but the caller lacks an authoritative terminal result. Examples include a Tool response lost after execution, a timeout after dispatch, or an acknowledgement lost after a possible commit.
- **Determination:** If the available evidence cannot prove either non-execution or the authoritative terminal result, the operation is `INDETERMINATE`. A caller timeout, missing ACK, cancelled wait, or local process crash does not resolve the uncertainty.
- **Retry:** No blind retry. First query or reconcile the same Operation/Attempt using the original idempotency scope and the authoritative target's evidence. A further attempt is permitted only after reconciliation establishes a safe disposition.
- **Duplicate side-effect risk:** High or critical until reconciliation. Repeating a non-idempotent operation may duplicate an external effect.
- **State placement:** `INDETERMINATE` is mandatory while the effect is unknown. If reconciliation proves completion, record the authoritative completion as a later observation. If it proves non-execution, record the proven failure. If only some effects completed, use `PARTIAL`.
- **Adjudicating authority:** The target system or operation owner adjudicates its side effect; I governs Tool authorization; D/Storage govern applicable Brain lifecycle and durable commit evidence; G alone adjudicates Applied. C coordinates reconciliation but cannot manufacture the result.

### FS-08 — Timeout

- **Record ID:** TR1C-FS-008
- **Classification:** A configured deadline expires while waiting for dispatch, Provider response, Tool result, Brain acknowledgement, or another stage.
- **Determination:** Record which deadline expired and the last positively observed stage. Timeout is an observation about waiting, not proof of failure, cancellation, non-invocation, or rollback.
- **Retry:** Conditional. Resume or reconcile the same Attempt first when the request may have crossed the handoff boundary. A new Attempt is allowed only under established idempotency and retry rules.
- **Duplicate side-effect risk:** Possible after dispatch; high for non-idempotent Tool or external operations. It is low only when non-invocation is positively established.
- **State placement:** `FAILED` only when the timed-out stage is definitively known to have failed without unresolved side effects; otherwise `INDETERMINATE`. Use `PARTIAL` when independently completed stages remain valid but the overall operation did not complete.
- **Adjudicating authority:** C owns deadline observation and orchestration; H/Provider adjudicate Provider execution; the Tool target adjudicates Tool effects; D/Storage adjudicate commit; G adjudicates Applied.

### FS-09 — Partial success

- **Record ID:** TR1C-FS-009
- **Classification:** One or more identifiable stages or independent sub-operations completed, while another required stage failed, was refused, or remains unresolved.
- **Determination:** Identify completed, failed, and unresolved components separately. Do not infer whole-operation success from one successful stage. In particular, `Tool Success ≠ Brain Commit` and `HANDOFF_ACCEPTED ≠ Inference Completed`.
- **Retry:** Retry only the failed or unresolved component after checking its own idempotency and authority rules. Do not replay completed non-idempotent components merely because a later stage failed.
- **Duplicate side-effect risk:** Depends on the component. Replaying a completed Tool action or committed Brain operation can duplicate effects; preserve each component's operation identity and evidence.
- **State placement:** `PARTIAL` when completed work is established and the overall requested operation is incomplete. Use `INDETERMINATE` for any component whose side-effect status remains unknown. Use `FAILED` only for a component whose failure is established.
- **Adjudicating authority:** Each stage's authoritative Owner adjudicates its own result: C for integration observations, H/Provider for handoff and inference evidence, I for authorization, Tool target for Tool effects, D/Storage for lifecycle and commit, and G for Applied.

## 3. First-class indeterminacy and evidence requirements

`INDETERMINATE` is a first-class state, not a failure variant, retry hint, or temporary synonym for `FAILED`.

When a side effect may have occurred but its result is unknown:

1. Set the relevant operation or component state to `INDETERMINATE`.
2. Preserve the original Request, Attempt, Operation, and idempotency identifiers.
3. Preserve the last known stage, timestamps, response/acknowledgement evidence, and source references.
4. Query or reconcile against the authoritative target using the same operation identity and applicable idempotency scope.
5. Append reconciliation findings as new observations; do not rewrite the original attempt history.
6. Do not report success until the relevant authority supplies evidence of success.
7. Do not report confirmed failure until non-execution or terminal failure is established.
8. Do not create a fresh non-idempotent operation to escape an unresolved result.

If reconciliation cannot establish the outcome, retain `INDETERMINATE` and record the limitation. Where a measurement or authoritative lookup has not been performed, use `NOT YET MEASURED`.

## 4. Cross-stage invariants

- `HANDOFF_ACCEPTED` means only that the handoff was accepted under the applicable handoff contract; it does not mean `Inference Completed`.
- `Inference Completed` does not by itself prove that a complete response was received, parsed, or validated.
- `Tool Success ≠ Brain Commit`.
- A successful retry does not mean the first attempt succeeded.
- HTTP success, Provider acceptance, output parsing, and Tool success are not interchangeable with domain acceptance, Canonical Commit, or G Applied.
- A cancellation request is not proof of cancellation completion or rollback.
- Missing acknowledgement is not proof of non-execution or non-commit.
- A late or duplicate response is a new observation of the original Attempt, not permission to invent a new successful history.
- Forget/revocation races must be resolved under the applicable authoritative fence; a late result cannot bypass invalidation.
- Historical Applied evidence MUST NOT be relabeled merely because later Context or permission state changes.

## 5. Ownership and implementation status

This document defines C-side classification and orchestration responsibilities. It does not transfer authority:

- H owns applicable inference-artifact authenticity and protocol evidence.
- B owns domain meaning and epistemic classification.
- I owns identity, authorization, delegation, and trust evidence.
- D owns lifecycle and Forget semantics/fences.
- B / Storage own canonical meaning and durable Commit/Visibility according to their respective contracts.
- G owns ContextVersion and the authoritative Applied decision/evidence.
- The relevant Provider or Tool target owns evidence of its own execution and side effects.
- C owns integration observations, correlation, and safe orchestration at its boundary.

No runtime-wide implementation or end-to-end conformance is asserted here. Unmeasured behavior remains `NOT YET MEASURED`.
