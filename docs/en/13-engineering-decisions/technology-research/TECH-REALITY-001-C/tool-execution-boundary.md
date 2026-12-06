# Tool Execution Boundary / Tool 执行边界

## 1. Purpose and status

This document defines the integration boundary for Tool identity, discovery, authorization, dispatch, execution, side effects, results, retries, and Brain submission.

**Status:** C-owned integration semantics proposed; not cross-owner wire-frozen.

This document constrains C's integration behavior. It does not freeze I's authorization policy, H's BMCP/MCP wire contract, Tool-host implementation details, D's canonical Memory lifecycle, or Storage guarantees.

## 2. Definition and identity

A Tool is an independently identifiable capability invoked by an Agent. It may be an in-process function, sandboxed process, remote service, MCP Server Tool, or hosted Provider Tool.

The following identities are distinct:

- **Agent identity:** the Agent requesting or proposing the operation.
- **Provider identity:** the Provider that may have generated or transported a Tool Call Proposal.
- **Principal identity:** the authorization subject recognized by I.
- **Tool identity:** the independently registered identity of the Tool being invoked.
- **Execution identity:** the identity under which the Tool host/runtime actually performs the operation.
- **Authenticated Caller:** the caller identity established by the trusted transport/authentication boundary for the current request.

**[TR1C-MUST-01]** Tool Identity MUST be independently identifiable and MUST remain distinct from Agent Identity, Provider Identity, Principal Identity, and execution identity.

**[TR1C-MUST-02]** C MUST preserve the distinction between a proposed Tool invocation, an authorized dispatch, an execution attempt, a side effect, and an observed result.

**[TR1C-MUSTNOT-01]** C MUST NOT infer Tool Identity from the Agent, Provider, or Principal identity, or treat those identities as interchangeable.

## 3. Authority and ownership split

- **Agent:** chooses whether to request a Tool and interprets the returned result. An Agent request is not authorization.
- **I:** owns principal/action/resource/scope authorization, capability grants, delegation, and revocation. I's decision is authoritative for authorization.
- **C:** records invocation correlation with Agent/Inference Attempt and Provider/Tool handoff evidence. C does not authorize the operation.
- **Tool Catalog owner:** owns the authoritative Tool definitions and catalog lifecycle. The exact owner and implementation remain governed by the repository's Owner assignment; this document does not transfer catalog ownership to C.
- **Tool host/runtime:** enforces the execution boundary, including applicable sandbox, credentials, network/filesystem limits, and result capture.
- **D:** owns canonical Memory mutation and lifecycle. A Tool cannot bypass D by writing canonical storage directly.
- **H:** owns BMCP wire and Adapter protocol. C's dispatch model does not freeze H's protocol.
- **Storage:** owns persistence mechanics and guarantees.

These are references to controlling Owners. This document states the constraints C must observe and does not decide another Owner's implementation or policy.

## 4. Tool Catalog and discovery

Tool discovery and execution require a consistent identity and definition source. A catalog entry describes the Tool identity and the definition/version that a dispatch intends to invoke. Tool descriptions and annotations are data, not authorization evidence.

**[TR1C-MUST-03]** The Tool Catalog MUST be the single authoritative source for registered Tool identity, definition, and version used by the integration boundary.

**[TR1C-MUST-04]** C MUST bind each dispatch to the specific Tool Catalog identity and definition/version selected for that dispatch.

**[TR1C-MUSTNOT-02]** C MUST NOT create a competing authoritative Tool definition from an Agent prompt, Provider response, client parameter, or untrusted Tool description.

## 5. Capability declaration is not authorization

A versioned Tool manifest SHOULD describe the Tool's declared capabilities, including:

- Tool identity and version.
- Input and output schema.
- Read/write resource classes.
- External side-effect classes.
- Network destinations and filesystem roots.
- Memory/context access requested.
- Execution environment.
- Timeout and cancellation behavior.
- Idempotency support.
- Evidence/reporting capability.
- Secret requirements.

The manifest describes what the Tool claims or is designed to do. I decides which capabilities, if any, are granted to a Principal for a particular action, resource, and scope.

**[TR1C-SHOULD-01]** A versioned Tool manifest SHOULD declare the capability and execution attributes listed in this section so that catalog review and authorization evaluation have an explicit input.

**[TR1C-MUST-05]** C MUST treat capability declarations as descriptive inputs and MUST obtain the applicable authorization decision from I.

**[TR1C-MUSTNOT-03]** C MUST NOT treat a declared capability, Tool listing, Tool annotation, or manifest entry as permission to execute.

**[TR1C-MUSTNOT-04]** C MUST NOT automatically inherit grants across Tool versions or delegated Agents; applicable grants remain subject to I's authorization rules.

## 6. Authenticated Caller and trusted transport context

The caller identity used for authorization must be established at the trusted transport/authentication boundary. A client may carry request data, but client-provided fields are not proof of caller identity.

`TransportContext` is the trusted context established by the transport/authentication layer for the current request. The exact structure and verification mechanism are controlled by the relevant transport and authorization Owners.

**[TR1C-MUST-06]** The Authenticated Caller MUST be derived only from the trusted `TransportContext` established for the current request.

**[TR1C-MUST-07]** C MUST pass the authenticated caller context to the authorization boundary without replacing it with caller identity claims supplied in ordinary request parameters.

**[TR1C-MUSTNOT-05]** Client-supplied parameters, Tool arguments, Agent messages, and Provider output MUST NOT establish, override, or impersonate `AuthenticatedCaller`.

## 7. Per-dispatch authorization

A Tool Call Proposal is a request to perform an operation, not a permission grant. Authorization is evaluated for the concrete dispatch using the applicable Principal, action, resource, scope, policy state, and current authorization evidence.

Authorization must be checked at the execution boundary, not inferred from earlier discovery, a prior dispatch, or the Agent's possession of a Tool reference.

**[TR1C-MUST-08]** C MUST cause authorization to be evaluated for every dispatch using the current trusted caller/principal context and the concrete action, resource, and scope.

**[TR1C-MUST-09]** The Tool host/runtime MUST enforce the applicable authorization decision at the execution boundary before performing the protected operation.

**[TR1C-MUSTNOT-06]** C MUST NOT reuse a prior authorization result as a blanket grant for a later dispatch unless I's controlling policy explicitly defines that reuse scope and validity.

**[TR1C-MUSTNOT-07]** C MUST NOT infer authorization from `tools/list` visibility, catalog discovery, Tool possession, Provider capability negotiation, or a prior successful `tools/call`.

## 8. Unknown Tool and fail-closed behavior

A dispatch must resolve to a known Tool Catalog identity and definition/version before execution. Failure to resolve the identity, definition, or applicable authorization state is not permission to guess or execute an alternative.

**[TR1C-MUST-10]** C MUST fail closed when a requested Tool identity is unknown, ambiguous, unavailable in the authoritative catalog, or cannot be bound to the requested definition/version.

**[TR1C-MUSTNOT-08]** C MUST NOT execute an unknown Tool, silently substitute a similarly named Tool, or accept a client/Agent/Provider-supplied definition as a fallback authority.

## 9. Execution result and side-effect state

A Tool invocation result and the external side-effect state are separate records. A Tool may return an error after a side effect occurred, return success before an external effect is independently confirmed, or lose its response after the target system accepted an operation.

Track side-effect labels only where the Tool host can substantiate their semantics:

- `NOT_STARTED`
- `ADMITTED`
- `EXECUTING`
- `EFFECT_POSSIBLE`
- `EFFECT_CONFIRMED`
- `EFFECT_REJECTED`
- `UNKNOWN`
- `COMPENSATION_REQUESTED`
- `COMPENSATED`

These are C research labels, not H wire enums. Compensation is not rollback unless the external system confirms that the intended state was restored.

**[TR1C-MUST-11]** C MUST record the Tool invocation outcome separately from the observed or inferred side-effect state.

**[TR1C-MUST-12]** C MUST preserve `UNKNOWN` or partial side-effect state when available evidence cannot establish whether the external effect occurred.

**[TR1C-MUST-13]** C MUST record a side-effect state only when the Tool host or other applicable evidence can substantiate the meaning assigned to that state.

**[TR1C-MUSTNOT-09]** C MUST NOT infer that no side effect occurred solely from a timeout, transport failure, cancellation request, or missing Tool response.

**[TR1C-MUSTNOT-10]** C MUST NOT treat compensation as confirmed rollback unless the external system confirms the resulting state.

## 10. Retry, idempotency, and reconciliation

Retry behavior depends on the operation's side-effect class and the evidence available for the same Attempt:

- A read-only deterministic Tool may be retried under a bounded policy after verifying that no side effect is possible for that operation.
- An idempotent write may be retried only with the same stable operation key and documented receiver semantics.
- A non-idempotent write requires reconciliation after timeout or response loss, using the external system or human intervention as applicable.
- A partial or unknown side effect remains partial or unknown until reconciled.
- Cancellation does not undo an external effect that has already completed.

**[TR1C-MUST-14]** C MUST evaluate retry safety against the same Attempt's recorded dispatch, execution, and side-effect evidence before issuing a retry.

**[TR1C-MUST-15]** A retry of an idempotent write MUST use the same stable Tool operation key and the receiver semantics documented for that operation.

**[TR1C-MUST-16]** After timeout or response loss for a non-idempotent write, C MUST require reconciliation before another execution attempt is treated as safe.

**[TR1C-MUST-17]** C MUST retain partial or unknown side-effect state and MUST NOT report atomic success while the side-effect outcome remains unresolved.

**[TR1C-MUSTNOT-11]** C MUST NOT blindly retry a non-idempotent write after timeout, response loss, or ambiguous execution outcome.

**[TR1C-MUSTNOT-12]** C MUST NOT treat cancellation as undoing an external effect that has already completed.

**[TR1C-SHOULD-02]** For a read-only deterministic Tool, C SHOULD use a bounded retry policy and verify the operation's read-only side-effect classification before retrying.

## 11. Brain and Canonical Memory boundary

A Tool may submit a candidate containing source references, execution identity, result digest, event time, and observed/recorded time. Candidate submission does not grant the Tool authority to mutate canonical Memory.

D owns canonical Memory mutation and lifecycle. Brain revalidates applicable authorization and current Forget/scope predicates at submission and commit time under the controlling D/I contracts.

**[TR1C-MUST-18]** C MUST keep Tool result observation, candidate submission, Brain Commit, and G Applied as separate outcomes.

**[TR1C-MUST-19]** C MUST preserve available source references, execution identity, result digest, event time, and observed/recorded time when submitting a Tool-derived candidate.

**[TR1C-MUST-20]** The Brain-owned boundary MUST revalidate applicable authorization and current Forget/scope predicates at submission and commit time under the controlling Owner contracts.

**[TR1C-MUSTNOT-13]** A Tool MUST NOT directly modify Canonical Memory rows, advance canonical lifecycle state, fabricate Evidence/Applied attestations, or claim Forget completion.

**[TR1C-MUSTNOT-14]** C MUST NOT treat Tool success or a Tool result as proof of Brain Commit or G Applied.

## 12. MCP-specific boundary

MCP defines Host, Client, and Server roles and a protocol for discovering and invoking Tools. Tool descriptions and annotations received from an untrusted Server remain untrusted data. A Tool may represent arbitrary code execution; the Host's consent and authorization responsibilities are not replaced by protocol discovery or capability negotiation.

The exact MCP version and wire behavior remain subject to H's protocol ownership. The statements here constrain C's integration mapping and do not redefine MCP or H's protocol.

**[TR1C-MUST-21]** C MUST treat Tool descriptions and annotations from an untrusted Server as untrusted input and preserve that trust limitation when passing them to an Agent or authorization evaluator.

**[TR1C-MUST-22]** The Host MUST obtain the applicable explicit user consent before invoking a Tool where the controlling MCP/Host requirements require that consent.

**[TR1C-MUSTNOT-15]** C MUST NOT treat MCP capability negotiation, `tools/list`, or a Tool description as a grant of authorization to invoke the Tool.

## 13. BMCP phase boundary

The BMCP phase distinction constrains integration behavior and remains subject to H's controlling protocol contract.

**[TR1C-MUST-23]** During Phase 1, BMCP integration MUST remain read-only.

**[TR1C-MUST-24]** Phase 2 write behavior and multi-Agent Principal Registry behavior MUST remain gated to Phase 2 and to the applicable Owner-controlled authorization and protocol decisions.

**[TR1C-MUSTNOT-16]** C MUST NOT infer Phase 2 write permission or multi-Agent Principal Registry availability from Phase 1 read access, Tool capability, or Agent configuration.

## 14. Observability and audit boundary

Trace data and ordinary application logs support diagnosis and correlation. Their presence does not by itself make them immutable audit evidence. The authoritative audit and retention guarantees remain with the applicable Owner and Storage contract.

**[TR1C-MUST-25]** C MUST distinguish operational traces/logs from evidence explicitly covered by an applicable immutable audit guarantee.

**[TR1C-MUSTNOT-17]** C MUST NOT describe an ordinary trace, application log, or correlation record as immutable audit evidence unless the applicable Owner and Storage guarantees establish that property.

## 15. Explicit non-equivalence summary

The following distinctions are normative:

- Tool Identity is independent of Agent, Provider, and Principal identity.
- Capability describes what a Tool can do; it does not authorize execution.
- Authenticated Caller comes only from trusted `TransportContext`.
- Tool Catalog is the single authoritative source for Tool identity and definition.
- Every dispatch is subject to current authorization evaluation.
- Unknown Tool resolution fails closed.
- Tool invocation outcome and side-effect state are separate records.
- Retry safety depends on the same Attempt's side-effect evidence and idempotency semantics.
- `tools/list` visibility does not authorize `tools/call`.
- `Tool Success ≠ Brain Commit`.
- Phase 1 BMCP is read-only; Phase 2 write and multi-Agent Principal Registry behavior remain phase-gated.
- Trace/ordinary logs are not immutable audit evidence by default.
