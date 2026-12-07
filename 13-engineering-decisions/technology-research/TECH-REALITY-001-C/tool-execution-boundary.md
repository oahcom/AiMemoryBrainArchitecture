# Tool Execution Boundary / Tool 执行边界

**Owner:** C — Agent Integration
**Status:** C-owned integration semantics proposed; NOT CROSS-OWNER WIRE-FROZEN.
**Evidence layer:** PROPOSED; REPOSITORY_OBSERVED for document existence only.
**Decision Owner:** C for integration semantics; I for authorization; authoritative Tool Catalog owner for Tool definitions; H for BMCP/MCP protocol; D for lifecycle; Storage for persistence.

## 1. Purpose and authority

This document defines Tool identity, discovery, authorization, dispatch, execution, side effects, results, retries and Brain submission.

It constrains C integration behavior. It does not freeze I authorization policy, H BMCP/MCP wire contract, Tool-host implementation, D canonical Memory lifecycle or Storage guarantees.

A Tool may be an in-process function, sandboxed process, remote service, MCP Server Tool or hosted Provider Tool.

## 2. Identity separation

The following identities remain distinct:

- Agent identity: Agent requesting/proposing the operation.
- Provider identity: Provider that may generate or transport a Tool Call Proposal.
- Principal identity: authorization subject recognized by I.
- Tool identity: independently registered Tool identity.
- Execution identity: identity under which Tool host/runtime performs the operation.
- Authenticated Caller: identity established by trusted transport/authentication boundary for the current request.

## 3. Authority and ownership split

| Participant | Responsibility | Cannot decide |
|---|---|---|
| Agent | Requests a Tool and interprets its result | Authorization |
| I | Principal/action/resource/scope authorization, grants, delegation and revocation | Tool execution result |
| C | Agent/Inference Attempt correlation and Provider/Tool handoff evidence | Authorization or canonical Memory |
| Tool Catalog owner | Authoritative Tool definitions and catalog lifecycle | Other Owners' authority |
| H | BMCP/MCP protocol and wire decisions within its authority | C integration implementation |
| D | Canonical lifecycle and Forget | C Tool execution |
| Storage | Durable persistence and visibility | Tool authorization |

The exact Tool Catalog Owner remains governed by repository Owner assignment. This document does not transfer catalog ownership to C.

## 4. Tool Catalog and discovery

The Tool Catalog is the authoritative source for registered Tool identity, definition and version.

Each dispatch binds to the specific catalog identity and definition/version selected for that dispatch.

Agent prompts, Provider responses, client parameters and untrusted descriptions cannot create a competing authoritative Tool definition.

Discovery or listing is not authorization.

## 5. Capability is not authorization

Capability declarations describe available operations. They do not grant permission.

A Tool listing, annotation, manifest entry, Agent configuration or Provider capability negotiation is not an authorization decision.

Grants do not automatically transfer across Tool versions or delegated Agents; applicable I policy governs grant scope and validity.

## 6. Authenticated Caller and trusted transport

Authenticated Caller derives only from the trusted `TransportContext` established for the current request.

C passes that context to the authorization boundary without replacing it with ordinary request-parameter identity claims.

Client parameters, Tool arguments, Agent messages and Provider output cannot establish, override or impersonate Authenticated Caller.

## 7. Per-dispatch authorization

Authorization is evaluated for every dispatch using current trusted caller/Principal context and the concrete action, resource and scope.

The Tool host/runtime enforces the applicable authorization decision at the execution boundary before the protected operation.

A prior authorization result is not a blanket grant for later dispatch unless I's controlling policy explicitly defines the reuse scope and validity.

`tools/list` visibility, catalog discovery, Tool possession, Provider negotiation and prior successful `tools/call` do not establish authorization.

## 8. Unknown Tool and fail-closed behavior

When Tool identity is unknown, ambiguous, unavailable in the authoritative catalog or cannot be bound to the requested definition/version, C fails closed.

Do not execute an unknown Tool, silently substitute a similarly named Tool or accept a client/Agent/Provider definition as fallback authority.

## 9. Execution result and side-effect state

Invocation outcome is separate from observed/inferred side-effect state.

Preserve `UNKNOWN` or partial side-effect state when evidence cannot establish whether an external effect occurred.

Record a side-effect state only when Tool host or other applicable evidence substantiates the assigned meaning.

A timeout, transport failure, cancellation request or missing response alone does not prove that no side effect occurred.

Compensation is not confirmed rollback unless the external system confirms resulting state.

## 10. Retry, idempotency and reconciliation

Retry safety is evaluated against the same Attempt's recorded dispatch, execution and side-effect evidence.

A retry of an idempotent write uses the same stable Tool operation key and receiver semantics documented for that operation.

After timeout or response loss for a non-idempotent write, reconciliation is required before another execution attempt is treated as safe.

Partial/unknown side effects remain explicit; do not report atomic success while unresolved.

Cancellation does not undo an external effect that has already completed.

## 11. Brain and Canonical Memory boundary

Tool result observation, candidate submission, Brain Commit and G Applied remain separate outcomes.

A Tool-derived candidate preserves available source references, execution identity, result digest, event time and observed/recorded time.

The Brain-owned boundary revalidates applicable authorization and current Forget/scope predicates at submission and Commit under controlling Owner contracts.

A Tool cannot directly modify Canonical Memory rows, advance canonical lifecycle state, fabricate Evidence/Applied attestations or claim Forget completion.

Tool success or Tool result is not proof of Brain Commit or G Applied.

## 12. MCP-specific boundary

Tool descriptions and annotations from an untrusted Server remain untrusted input when passed to an Agent or authorization evaluator.

The Host obtains applicable explicit user consent before Tool invocation where controlling MCP/Host requirements require consent.

MCP capability negotiation, `tools/list` or Tool description is not an authorization grant.

## 13. BMCP phase boundary

During Phase 1, BMCP integration remains read-only.

Phase 2 write behavior and multi-Agent Principal Registry behavior remain gated to Phase 2 and applicable Owner-controlled authorization/protocol decisions.

Phase 1 read access, Tool capability or Agent configuration does not establish Phase 2 write permission or Principal Registry availability.

The controlling architecture reference is `13-engineering-decisions/architecture-freeze-v3-contract.md`.

## 14. Observability and Audit boundary

Operational Traces/Logs are distinct from evidence covered by an applicable immutable Audit guarantee.

Ordinary Trace, application Log or Correlation record is not immutable Audit evidence unless the applicable Owner and Storage guarantees establish that property.

## 15. Normative requirements

The following are C-owned integration requirements. They do not transfer I, H, D, Storage or Tool Catalog authority to C.

### MUST

- **[TR1C-MUST-01]** Tool Identity is independently identifiable and distinct from Agent, Provider, Principal and execution identity.
- **[TR1C-MUST-02]** Preserve proposed invocation, authorized dispatch, execution attempt, side effect and observed result as distinct.
- **[TR1C-MUST-03]** The Tool Catalog is the single authoritative source for registered Tool identity, definition and version.
- **[TR1C-MUST-04]** Bind each dispatch to the specific Tool Catalog identity and definition/version.
- **[TR1C-MUST-05]** Capability declarations are descriptive; obtain applicable authorization from I.
- **[TR1C-MUST-06]** Authenticated Caller derives only from trusted `TransportContext` for the current request.
- **[TR1C-MUST-07]** Pass authenticated caller context to authorization without replacing it with ordinary request identity claims.
- **[TR1C-MUST-08]** Evaluate authorization for every dispatch using current trusted caller/Principal, action, resource and scope.
- **[TR1C-MUST-09]** Tool host/runtime enforces authorization at the execution boundary before the protected operation.
- **[TR1C-MUST-10]** Fail closed for unknown, ambiguous, unavailable or incorrectly bound Tool identity.
- **[TR1C-MUST-11]** Record Tool invocation outcome separately from observed/inferred side-effect state.
- **[TR1C-MUST-12]** Preserve `UNKNOWN` or partial side-effect state when evidence cannot establish the external effect.
- **[TR1C-MUST-13]** Record side-effect state only when applicable evidence substantiates its meaning.
- **[TR1C-MUST-14]** Evaluate retry safety against the same Attempt's dispatch, execution and side-effect evidence.
- **[TR1C-MUST-15]** Retry of an idempotent write uses the same stable Tool operation key and documented receiver semantics.
- **[TR1C-MUST-16]** After timeout/response loss for non-idempotent write, reconcile before treating another attempt as safe.
- **[TR1C-MUST-17]** Retain partial/unknown side-effect state; do not report atomic success while unresolved.
- **[TR1C-MUST-18]** Keep Tool result, candidate submission, Brain Commit and G Applied separate.
- **[TR1C-MUST-19]** Preserve available source references, execution identity, result digest, event time and observed/recorded time for Tool-derived candidates.
- **[TR1C-MUST-20]** Brain-owned boundary revalidates applicable authorization and current Forget/scope predicates at submission and Commit.
- **[TR1C-MUST-21]** Treat descriptions and annotations from untrusted Servers as untrusted input.
- **[TR1C-MUST-22]** Obtain applicable explicit user consent where controlling MCP/Host requirements require it.
- **[TR1C-MUST-23]** Phase 1 BMCP integration remains read-only.
- **[TR1C-MUST-24]** Phase 2 write and multi-Agent Principal Registry behavior remain gated to Phase 2 and applicable Owner decisions.
- **[TR1C-MUST-25]** Distinguish operational traces/logs from evidence covered by an immutable Audit guarantee.

### MUST NOT

- **[TR1C-MUSTNOT-01]** Do not infer Tool Identity from Agent, Provider or Principal identity or treat identities as interchangeable.
- **[TR1C-MUSTNOT-02]** Do not create competing authoritative Tool definitions from prompts, Provider responses, client parameters or untrusted descriptions.
- **[TR1C-MUSTNOT-03]** Capability declaration, Tool listing, annotation or manifest entry is not permission to execute.
- **[TR1C-MUSTNOT-04]** Do not automatically inherit grants across Tool versions or delegated Agents.
- **[TR1C-MUSTNOT-05]** Client parameters, Tool arguments, Agent messages and Provider output cannot establish, override or impersonate Authenticated Caller.
- **[TR1C-MUSTNOT-06]** Do not reuse prior authorization as a blanket later grant unless I policy explicitly defines scope and validity.
- **[TR1C-MUSTNOT-07]** Do not infer authorization from `tools/list`, discovery, Tool possession, Provider negotiation or prior successful invocation.
- **[TR1C-MUSTNOT-08]** Do not execute unknown Tool, silently substitute a similarly named Tool or accept client/Agent/Provider definition as fallback authority.
- **[TR1C-MUSTNOT-09]** Do not infer no side effect solely from timeout, transport failure, cancellation request or missing response.
- **[TR1C-MUSTNOT-10]** Do not treat compensation as confirmed rollback without external confirmation.
- **[TR1C-MUSTNOT-11]** Do not blindly retry a non-idempotent write after timeout, response loss or ambiguous execution.
- **[TR1C-MUSTNOT-12]** Do not treat cancellation as undoing an external effect that already completed.
- **[TR1C-MUSTNOT-13]** Tool must not directly modify Canonical Memory rows, advance canonical lifecycle, fabricate Evidence/Applied attestations or claim Forget completion.
- **[TR1C-MUSTNOT-14]** Do not treat Tool success/result as proof of Brain Commit or G Applied.
- **[TR1C-MUSTNOT-15]** MCP capability negotiation, `tools/list` or Tool description is not authorization to invoke.
- **[TR1C-MUSTNOT-16]** Do not infer Phase 2 write permission or Principal Registry availability from Phase 1 read access, Tool capability or Agent configuration.
- **[TR1C-MUSTNOT-17]** Do not describe ordinary Trace, application Log or Correlation record as immutable Audit evidence without applicable Owner and Storage guarantees.

## 16. 中文要点

Tool Identity、Agent Identity、Provider Identity、Principal Identity、Execution Identity 和 Authenticated Caller 必须分离。

Tool Catalog 是权威定义来源，但发现、列举、Capability、Annotation 和 Prompt 均不授予授权。I 负责授权；每次 Dispatch 必须基于当前可信调用方、操作、资源和作用域进行授权检查，并在执行边界强制执行。

未知 Tool 必须 fail closed。超时、取消和响应丢失不能证明无副作用。非幂等操作必须先对账，不得盲目重试。补偿不等于确认回滚。

Tool Result、Candidate、Brain Commit 和 G Applied 是不同结果。Tool 不得直接修改规范 Memory、推进生命周期或伪造 Evidence/Applied。Phase 1 BMCP 只读。

证据层：PROPOSED / REPOSITORY_OBSERVED（仅文档存在）。
裁决 Owner：C 负责集成；I 负责授权；Tool Catalog owner 负责目录；H、D、Storage 保留各自权威。
不能证明：生产授权、实际副作用、回滚、持久提交或 Applied。

## 17. Removed clauses

| Clause ID | Reason |
|---|---|
| None | TR1C-MUST-01–25 and MUSTNOT-01–17 all retained. |

## 18. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Full session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
