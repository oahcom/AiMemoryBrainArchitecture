# C Canonical Agent Integration Contract

**Document ID:** TECH-REALITY-001-C-CANONICAL  
**Owner:** C — Agent Integration  
**Status:** C-OWNED SEMANTIC REQUIREMENTS PROPOSED; NOT CROSS-OWNER WIRE-FROZEN  
**Normative scope:** Agent integration, inference request/attempt semantics, Provider handoff evidence, Tool integration evidence requirements, and telemetry correlation requirements.  
**Architecture reference:** `13-engineering-decisions/architecture-freeze-v3-contract.md`  
**Compatibility:** No historical or candidate protocol is modified, approved, or frozen by this document.

---

## 1. Purpose and Normative Authority

This document defines the C-owned semantic requirements for integrating Agents, inference Providers, Tools, and the Memory Brain.

It establishes the requirements that C-controlled integration components must satisfy while preserving the authority boundaries established by the V3 architecture contract.

This document is a C-owned normative proposal. It does not independently approve cross-Owner interfaces, schemas, wire formats, persistence semantics, authorization policies, or deployment decisions.

### 1.1 Normative language

The terms MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY express requirements within this document's explicitly stated authority.

A requirement using MUST or MUST NOT is enforceable only within C's ownership or as a requirement that C preserve and respect an explicitly identified external Owner decision.

C cannot use this document to impose new implementation obligations on another Owner.

### 1.2 Authority references

The following V3 sections are the controlling architecture references:

| Reference | Relevant authority |
|---|---|
| V3 §1.2 — Authority and Dependency Principles | Single authority, evidence trust, controlled dependencies |
| V3 §1.3 — Applicable Phases | Phase 1 and Phase 2 separation |
| V3 §1.4 — Freeze and Acceptance Distinction | Approval is not implementation or verification |
| V3 §2.5 — OD-04 | Minimal Phase 1 time semantics and read-only BMCP |
| V3 §3.1 — #2180 | Workspace DAG, `agent-integration` dependency boundary |
| V3 §3.2 — #2181 | D Authority, anti-forgery Evidence, Watermark boundaries |
| V3 §3.4 — #2183 | Semantic Regions, Provider Wire Adapter, ToolCall/ToolResult pairing, CacheBreakpoint |
| V3 §3.6 — #2185 | Temporal semantics, revision separation, commit-time CAS/Lease revalidation |
| V3 §3.7 — #2186 | BMCP caller authentication, Phase boundaries, continuous Taint, Tool Catalog |
| V3 Appendix A BR-02 | Anti-forgery Evidence |
| V3 Appendix A BR-05 | Trusted caller authentication |
| V3 Appendix A BR-05b | Verified Read does not establish Content Trust |
| V3 Appendix B NT-03 | Structural CacheBreakpoint metadata |
| V3 Appendix B NT-07 / NT-08 | Single-source Tool Catalog and catalog/runtime parity |

If this document and the V3 contract appear inconsistent, the V3 architecture decision governs unless the authorized Owner explicitly approves a subsequent change.

A C-owned requirement cannot override an external Owner's authority merely because it is expressed as MUST.

---

## 2. Ownership and Responsibility Boundaries

### 2.1 C-owned responsibilities

C owns the following integration semantics:

1. Agent and Agent Runtime integration boundaries.
2. Inference Request and Attempt identity requirements.
3. Provider handoff and response-observation semantics.
4. Provider outcome evidence requirements within the C integration boundary.
5. Tool integration and side-effect observation requirements.
6. Correlation between inference, Provider, Tool, and Agent execution observations.
7. Failure classification and recovery requirements for C-owned orchestration.
8. Preservation of external authorization, trust, lifecycle, commit, and Applied decisions.
9. Provider adapter requirements that do not redefine external domain or wire contracts.

### 2.2 External authority

The following authorities remain external to C:

| Owner | Exclusive or controlling responsibility | C's obligation |
|---|---|---|
| A | System integration, architecture composition, deployment decisions | Respect approved system topology and deployment boundaries |
| B | Typed domain meaning and canonical domain semantics | Preserve domain meaning; do not create competing types or epistemic authority |
| D | Canonical lifecycle, Forget authority, and associated lifecycle decisions | Respect lifecycle invalidation and Forget decisions |
| E | Derived-memory production | Do not claim derived-memory authority |
| F | Retrieval and activation | Respect retrieval and activation contracts |
| G | ContextVersion and Applied determination | Preserve delivery evidence; never decide Applied |
| H | BMCP schema, Wire Contract, ACK and protocol acceptance | Consume only explicitly accepted H contracts |
| I | Identity, authentication, authorization, trust and privacy governance | Obtain and preserve I-controlled authorization and trust decisions |
| Storage | Durable commit, storage visibility and persistence mechanics | Do not implement an independent canonical persistence path |

**C-MUSTNOT-01.** C MUST NOT redefine any responsibility in this table.

**C-MUSTNOT-02.** C MUST NOT claim another Owner's approval from a schema, test fixture, branch snapshot, discussion, or successful integration experiment.

### 2.3 V3 dependency boundary

The V3 §3.1 #2180 dependency decision governs `agent-integration`.

The architecture contract identifies `agent-integration` as an integration-layer component with dependencies on:

- `memory-domain`
- `memory-runtime`

Validated context boundaries from `memory-context` may be used as permitted by the approved architecture.

**C-MUSTNOT-03.** C MUST NOT introduce a dependency or integration path that bypasses the approved architecture.

In particular, C MUST NOT introduce direct SQLite access, an independent canonical storage implementation, or an alternative Forget authority.

**C-MUSTNOT-04.** C MUST NOT introduce direct SQLite access from Agent integration.

**C-MUSTNOT-05.** C MUST NOT introduce an independent canonical storage implementation or an alternative Forget authority.

The exact dependency graph remains governed by V3 and its implementation-level architecture controls, not by an independently invented C dependency matrix.

---

## 3. Concept and Identity Separation

### 3.1 Distinct concepts

Within C-owned integration semantics, the following concepts MUST remain distinct:

- Agent
- Agent Runtime
- Model
- Provider
- Tool
- Session
- Principal
- Inference Request
- Inference Attempt
- Operation
- Provider Response
- Tool Execution
- Brain Candidate
- Canonical Commit
- ContextVersion
- G Applied

**C-MUST-01.** C MUST keep Agent, Agent Runtime, Model, Provider, Tool, Session, Principal, Inference Request, Inference Attempt, Operation, Provider Response, Tool Execution, Brain Candidate, Canonical Commit, ContextVersion, and G Applied as distinct concepts.

**C-MUSTNOT-06.** C MUST NOT collapse these concepts into a single generic execution status or identity.

### 3.2 Identifier separation

The following identifiers MUST NOT be substituted for one another:

- Trace ID
- Correlation ID
- Request ID
- Attempt ID
- Operation ID
- Session ID
- Principal ID
- Tool Execution ID
- Provider-specific request ID
- Idempotency Key

**C-MUSTNOT-07.** C MUST NOT substitute a Trace ID for a Correlation ID, Request ID, Attempt ID, Operation ID, Session ID, Principal ID, Tool Execution ID, Provider-specific request ID, or Idempotency Key.

**C-MUST-02.** C MUST preserve the identifier's originating authority and scope.

An identifier's existence does not establish authentication, authorization, ownership, successful execution, or durable commit.

### 3.3 Principal identity

**C-MUST-03.** C MUST consume authenticated Principal identity only through an approved I-controlled authentication and authorization boundary.

**C-MUSTNOT-08.** C MUST NOT accept Agent-supplied identity fields as proof of an authenticated Principal.

**C-MUSTNOT-09.** C MUST NOT create, elevate, or silently replace Principal authority based on Provider output, Tool parameters, Session metadata, or client-controlled context.

The trusted BMCP caller identity rules in V3 §3.7 #2186 and Appendix A BR-05 remain controlling.

---

## 4. Inference Request and Attempt Semantics

### 4.1 Request identity

**C-MUST-04.** Every C-owned logical inference Request MUST have a stable Request identity.

**C-MUST-05.** The Request identity MUST distinguish the logical request from individual execution attempts.

### 4.2 Attempt identity

**C-MUST-06.** Every execution Attempt MUST have a distinct, stable Attempt identity.

**C-MUST-07.** An Attempt MUST be associated with its parent Request.

**C-MUST-08.** An Attempt MUST preserve its applicable Provider identity, submission boundary, idempotency scope, and observable lifecycle evidence.

### 4.3 Idempotency

**C-MUST-09.** C MUST define the idempotency scope for each operation that it controls.

**C-MUSTNOT-10.** C MUST NOT assume that two requests are idempotent merely because their payloads are identical.

**C-MUSTNOT-11.** C MUST NOT assume that a Provider request identifier is globally unique or interchangeable with a C-owned Attempt identity.

### 4.4 Attempt creation

**C-MUSTNOT-12.** A new Attempt MUST NOT be created merely because an acknowledgement was lost or a timeout occurred.

**C-MUST-10.** When a handoff may already have occurred, C MUST reconcile the existing Attempt and its applicable Provider idempotency evidence before deciding whether another Attempt is permissible.

This requirement concerns C-owned retry orchestration. It does not establish Provider-side exactly-once execution.

---

## 5. Provider Handoff and Outcome Semantics

### 5.1 Distinct execution stages

**C-MUST-11.** C MUST preserve the following stages as separate observations:

1. Request creation.
2. Attempt creation.
3. Request transformation.
4. Submission preparation.
5. Provider handoff.
6. Provider execution observation.
7. Response receipt.
8. Response parsing.
9. Response validation.
10. Tool invocation, where applicable.
11. Tool outcome observation.
12. Brain candidate submission, where applicable.
13. External canonical commit decision.
14. External ContextVersion and Applied decision.

**C-MUSTNOT-13.** These stages MUST NOT be collapsed into a single success indicator.

### 5.2 Handoff is not execution completion

**C-MUSTNOT-14.** A successful transport handoff or Provider acceptance MUST NOT be interpreted as proof that inference execution completed.

**C-MUSTNOT-15.** A Provider acknowledgement MUST NOT be interpreted as proof that a usable response was generated.

**C-MUSTNOT-16.** A received response MUST NOT be interpreted as proof that the response passed validation.

**C-MUSTNOT-17.** A parsed response MUST NOT be interpreted as proof that a downstream operation succeeded.

### 5.3 Provider-native metadata

**C-SHOULD-01.** Where Provider-native response metadata is available and relevant to the C-owned evidence boundary, C SHOULD preserve it without changing its meaning.

When metadata is absent, C MUST preserve an explicit distinction between:

- Unavailable
- Not Reported
- Unknown
- Not Applicable

**C-MUST-12.** C MUST preserve the distinction between Unavailable, Not Reported, Unknown, and Not Applicable when Provider metadata is absent.

**C-MUSTNOT-18.** C MUST NOT silently synthesize missing Provider facts.

### 5.4 Final request evidence

**C-MUST-13.** C-owned final-request evidence MUST bind the actual immutable request after all applicable transformations.

**C-MUST-14.** Final-request evidence MUST identify the actual submission boundary rather than merely an earlier draft or logical request.

This requirement does not establish Provider acceptance, Provider execution completion, or an external commit.

### 5.5 Historical and candidate outcome contracts

Historical `CSubmitOutcome 1.0.1` and H Unified `1.2.15` artifacts remain historical or candidate artifacts unless their respective Owners explicitly accept a successor contract.

This document MUST NOT:

- **C-MUSTNOT-19.** Modify their schemas.
- **C-MUSTNOT-20.** Approve their fields.
- **C-MUSTNOT-21.** Change their signature profiles.
- **C-MUSTNOT-22.** Change their wire versions.
- **C-MUSTNOT-23.** Claim their cross-Owner acceptance.
- **C-MUSTNOT-24.** Claim their production deployment.
- **C-MUSTNOT-25.** Infer H or I registration from schema presence.

Any normative field-level change requires the relevant Owner review and an explicitly identified immutable successor version.

---

## 6. Model Output, Evidence, and Trust Boundaries

### 6.1 Model output

Model-generated content is untrusted output until it passes the applicable external verification and acceptance boundaries.

**C-MUSTNOT-26.** C MUST NOT promote Model output to a Verified Claim, Canonical Memory, or authoritative domain fact solely because a Model or Provider returned it.

### 6.2 Evidence provenance

**C-MUST-15.** C MUST preserve the provenance and originating authority of evidence it carries.

**C-MUSTNOT-27.** C MUST NOT manufacture external authorization evidence, verified-read evidence, commit evidence, or Applied evidence.

**C-MUSTNOT-28.** C MUST NOT treat an Agent assertion, Provider signature, Tool response, Trace, or ordinary application log as a substitute for the authority responsible for the corresponding decision.

### 6.3 Verified Read and Content Trust

C MUST preserve the distinction established by V3 §3.7 #2186 and Appendix A BR-05b:

- Verified Read establishes the applicable read authorization and verification result.
- Verified Read does not independently establish that the returned content is trustworthy.

**C-MUSTNOT-29.** C MUST NOT equate successful authorization with content trust.

**C-MUST-16.** C MUST preserve the applicable trust and Taint information across Agent, Provider, Tool, compression, projection, and context transformations.

The detailed verification and trust semantics remain controlled by the relevant V3 and Owner contracts.

### 6.4 Taint preservation

**C-MUSTNOT-30.** C MUST NOT silently remove, downgrade, or replace an existing Taint state during integration transformations.

**C-MUST-17.** C MUST preserve the association between content and its applicable provenance and trust metadata.

**C-MUSTNOT-31.** C MUST NOT treat successful parsing, serialization, compression, caching, or Provider handoff as evidence that content has become trusted.

### 6.5 Forget and revocation

**C-MUST-18.** C MUST respect external Forget, lifecycle invalidation, and authorization revocation decisions.

**C-MUSTNOT-32.** C MUST NOT continue using stale Context or Memory references after the applicable invalidation has taken effect.

**C-MUSTNOT-33.** C MUST NOT create an independent Forget implementation or determine the authoritative lifecycle state.

---

## 7. Tool Integration and Side Effects

### 7.1 Tool identity and capability

**C-MUST-19.** C MUST keep Tool identity separate from Agent, Provider, Principal, and Session identity.

A declared Tool capability describes an available operation. It does not independently grant authorization.

**C-MUSTNOT-34.** C MUST NOT infer authorization from Tool registration, Tool visibility, Agent configuration, or a successful previous invocation.

### 7.2 Authorization boundary

**C-MUST-20.** Tool invocation MUST respect the approved I-controlled authentication and authorization boundary.

For BMCP, caller identity MUST derive from the trusted transport boundary specified by V3 §3.7 #2186 and Appendix A BR-05.

**C-MUSTNOT-35.** C MUST NOT treat client-supplied `principal_id`, namespace, or equivalent identity parameters as authenticated caller evidence.

### 7.3 Tool Catalog

C MUST consume the approved Tool Catalog and dispatch semantics.

**C-MUST-21.** C MUST use the approved Tool Catalog and dispatch semantics.

**C-MUSTNOT-36.** C MUST NOT introduce an independent competing catalog as an alternative authority for BMCP Tool registration or authorization.

The single-source Tool Catalog and catalog/runtime parity requirements remain governed by V3 §3.7 #2186 and Appendix B NT-07 / NT-08.

### 7.4 Side-effect evidence

**C-MUST-22.** C MUST distinguish:

- Invocation requested.
- Invocation authorized.
- Invocation dispatched.
- Execution observed.
- Side effect observed.
- Outcome acknowledged.
- Outcome reconciled.

**C-MUSTNOT-37.** A successful Tool response MUST NOT automatically establish the actual external side effect or a successful canonical Memory operation.

### 7.5 Cancellation

**C-MUSTNOT-38.** Cancellation MUST NOT be interpreted as rollback.

**C-MUST-23.** C MUST preserve uncertainty when cancellation races with dispatch, execution, or external side effects.

### 7.6 Retry

**C-MUSTNOT-39.** C MUST NOT blindly retry non-idempotent side effects.

When the side-effect outcome is ambiguous, C MUST reconcile the applicable execution evidence and idempotency scope before issuing another operation.

**C-MUST-24.** C MUST reconcile the applicable execution evidence and idempotency scope before issuing another operation when the side-effect outcome is ambiguous.

**C-MUSTNOT-40.** C MUST NOT claim exactly-once Tool execution without an explicit, verified external guarantee.

### 7.7 Phase 1 BMCP restriction

**C-MUST-25.** C MUST respect the Phase 1 read-only BMCP restriction in V3 §2.5 and §3.7 #2186.

**C-MUSTNOT-41.** C MUST NOT expose or enable Phase 2 BMCP write operations through Phase 1 registration, dispatch, configuration, or fallback behavior.

Phase 2 capabilities require their designated architecture boundaries and authorization controls.

---

## 8. Failure and Recovery Semantics

### 8.1 Unknown outcomes

**C-MUST-26.** C MUST preserve UNKNOWN or equivalent uncertainty when available evidence cannot establish whether a boundary was crossed.

**C-MUSTNOT-42.** A timeout, connection reset, lost acknowledgement, process interruption, or missing response MUST NOT independently prove that an operation was never invoked.

### 8.2 Handoff ambiguity

**C-MUST-27.** When Provider handoff status is ambiguous, C MUST retain the original Attempt and reconcile its evidence before creating a replacement Attempt.

### 8.3 Late results

**C-MUST-28.** Late results MUST be associated with their original Request and Attempt.

**C-MUSTNOT-43.** C MUST NOT silently overwrite earlier observations with a late response.

**C-MUST-29.** Where contradictory observations exist, C MUST preserve the conflict for reconciliation.

### 8.4 Duplicate results

**C-MUSTNOT-44.** Duplicate results MUST NOT be interpreted as independent successful business operations merely because they were received more than once.

**C-MUST-30.** C MUST preserve the applicable idempotency and reconciliation context.

### 8.5 Partial execution

**C-MUST-31.** C MUST represent partial completion and uncertain side effects explicitly.

**C-MUSTNOT-45.** C MUST NOT convert partial execution into full success through a generic success status.

### 8.6 Commit boundary

**C-MUSTNOT-46.** C MUST NOT assume that a previously valid authorization, lifecycle check, revision, or lease remains valid at commit time.

Where C submits a candidate or write operation, the applicable authoritative runtime and lifecycle boundaries MUST perform their required current-state validation.

**C-MUST-32.** The applicable authoritative runtime and lifecycle boundaries MUST perform their required current-state validation when C submits a candidate or write operation.

V3 §3.6 #2185 governs the relevant CAS/Lease and commit-time revalidation requirements.

**C-MUSTNOT-47.** C MUST NOT implement a parallel commit authority.

---

## 9. Temporal and Ordering Semantics

C MUST preserve the time and ordering distinctions approved in V3 §3.6 #2185.

At minimum, C integration evidence MUST NOT conflate:

- Event Time.
- Recorded Time.
- Logical Commit Order.

**C-MUST-33.** C MUST preserve the time and ordering distinctions approved in V3 §3.6 #2185.

**C-MUSTNOT-48.** C MUST NOT conflate Event Time, Recorded Time, and Logical Commit Order.

**C-MUSTNOT-49.** C MUST NOT infer a canonical ordering from wall-clock timestamps alone.

**C-MUSTNOT-50.** C MUST NOT substitute Provider response time for canonical commit order.

**C-MUST-34.** C MUST preserve source timezone and uncertainty information where applicable.

Full `valid-time` and `system-time` bitemporal query semantics remain Phase 2 capabilities under V3 §2.5 and §3.6 #2185.

**C-MUSTNOT-51.** C MUST NOT silently introduce full bitemporal semantics as a Phase 1 requirement or claim that the Phase 2 capability is implemented.

---

## 10. Telemetry and Correlation

### 10.1 Identifier integrity

**C-MUST-35.** C MUST preserve the distinct meanings of Trace, Correlation, Request, Attempt, Operation, Session, and Principal identifiers.

**C-MUSTNOT-52.** C MUST NOT use one identifier as a substitute for another merely because the values can be propagated through the same telemetry context.

### 10.2 Telemetry data minimization

**C-MUST-36.** C MUST minimize sensitive content in ordinary telemetry.

**C-MUSTNOT-53.** C MUST NOT assume that prompts, Model output, Tool payloads, Memory contents, or Principal attributes are safe for unrestricted logging.

### 10.3 Audit boundary

**C-MUSTNOT-54.** Ordinary application logs, metrics, and distributed traces MUST NOT be represented as immutable audit proof.

**C-MUSTNOT-55.** C MUST NOT claim that an observability backend provides I-controlled audit guarantees unless I explicitly approves that use.

### 10.4 Privacy governance

**C-MUST-37.** C MUST respect I-owned privacy and data-retention requirements.

**C-MUSTNOT-56.** C MUST NOT independently establish retention periods, data-export permissions, identity disclosure rules, or production audit guarantees.

Where the applicable I decision is unavailable, C MUST preserve the decision as OPEN and MUST NOT claim approval.

**C-MUST-38.** C MUST preserve the decision as OPEN when the applicable I decision is unavailable.

**C-MUSTNOT-57.** C MUST NOT claim approval when the applicable I decision is unavailable.

---

## 11. Compatibility and Change Control

### 11.1 External contracts

**C-MUST-39.** C MUST preserve the version and acceptance status of external contracts.

**C-MUSTNOT-58.** C MUST NOT silently reinterpret an H schema, B domain type, I authorization artifact, D lifecycle contract, G Applied contract, or Storage persistence contract.

### 11.2 Candidate compatibility

A candidate interface is not a frozen interface.

**C-MUSTNOT-59.** A successful local test, schema validator, mock callback, branch-local CI result, or research review MUST NOT independently establish cross-Owner acceptance.

### 11.3 Successor versions

A change that affects another Owner's fields, semantics, acceptance conditions, or compatibility requirements MUST be reviewed by that Owner.

**C-MUST-40.** A change that affects another Owner's fields, semantics, acceptance conditions, or compatibility requirements MUST be reviewed by that Owner.

**C-MUST-41.** A normative change MUST identify the applicable successor version and preserve the previous version as historical evidence.

### 11.4 Conflict resolution

When C research conflicts with an approved external contract:

1. Preserve the conflicting observations.
2. Identify the controlling Owner.
3. Mark the proposed C behavior as BLOCKED or OPEN.
4. Request an explicit Owner decision.
5. Update C documentation only after the decision is verifiable.

**C-MUSTNOT-60.** C MUST NOT resolve another Owner's conflict unilaterally.

---

## 12. Acceptance and Verification Status

This document defines proposed normative integration requirements. It does not claim that they have been implemented or tested.

The following statuses MUST remain distinct:

| Status | Meaning |
|---|---|
| PROPOSED | C has documented a requirement or candidate |
| OWNER REVIEW PENDING | An external Owner decision is required |
| OWNER ACCEPTED | The responsible Owner has explicitly accepted the relevant contract |
| IMPLEMENTED | The relevant implementation exists |
| TESTED | The required tests have actually executed |
| VERIFIED | The required evidence has been independently checked |
| FROZEN | The authorized decision and version are explicitly frozen |

**C-MUST-42.** The statuses PROPOSED, OWNER REVIEW PENDING, OWNER ACCEPTED, IMPLEMENTED, TESTED, VERIFIED, and FROZEN MUST remain distinct.

**C-MUSTNOT-61.** No status may be inferred solely from documentation completeness.

**C-MUSTNOT-62.** A test plan MUST NOT be represented as a test result.

**C-MUSTNOT-63.** A local test MUST NOT be represented as cross-Owner acceptance.

**C-MUSTNOT-64.** A branch-local CI result MUST NOT be represented as production deployment evidence.

**C-MUSTNOT-65.** No successful Provider or Tool response may be represented as canonical Memory success.

**C-MUSTNOT-66.** No C document may declare G Applied.

### 12.1 Current C contract status

**C-owned semantic requirements proposed; not cross-owner wire-frozen.**

The historical C Provider Outcome and H BMCP artifacts remain subject to their respective Owner acceptance and compatibility boundaries.

The current Gate status is recorded in the package README and is not upgraded by this contract's revision.

---

## 13. Explicit Prohibitions Summary

The following prohibitions are mandatory within C's authority and integration behavior:

1. **C-MUSTNOT-67.** C MUST NOT claim authority over B, D, E, F, G, H, I, Storage, or A.
2. **C-MUSTNOT-68.** C MUST NOT create a competing canonical Memory or lifecycle authority.
3. **C-MUSTNOT-69.** C MUST NOT introduce direct SQLite access from Agent integration.
4. **C-MUSTNOT-70.** C MUST NOT accept Agent-controlled identity as authenticated Principal evidence.
5. **C-MUSTNOT-71.** C MUST NOT treat Tool capability declaration or visibility as authorization.
6. **C-MUSTNOT-72.** C MUST NOT expose Phase 2 BMCP writes through Phase 1.
7. **C-MUSTNOT-73.** C MUST NOT equate Provider handoff with completed inference.
8. **C-MUSTNOT-74.** C MUST NOT equate HTTP success, Provider acceptance, response parsing, or Tool success with canonical operation success.
9. **C-MUSTNOT-75.** C MUST NOT claim NOT_INVOKED solely from timeout or lost acknowledgement.
10. **C-MUSTNOT-76.** C MUST NOT blindly retry non-idempotent side effects.
11. **C-MUSTNOT-77.** C MUST NOT promote Model output directly to Verified Claim or Canonical Memory.
12. **C-MUSTNOT-78.** C MUST NOT treat Verified Read as proof of Content Trust.
13. **C-MUSTNOT-79.** C MUST NOT discard or downgrade applicable Taint information.
14. **C-MUSTNOT-80.** C MUST NOT reuse invalidated Context or Memory references after Forget or revocation.
15. **C-MUSTNOT-81.** C MUST NOT claim canonical Commit or G Applied from C-owned observations.
16. **C-MUSTNOT-82.** C MUST NOT substitute Trace, Correlation, Request, Attempt, Operation, Session, or Principal identifiers.
17. **C-MUSTNOT-83.** C MUST NOT treat ordinary telemetry as immutable audit proof.
18. **C-MUSTNOT-84.** C MUST NOT invent Provider metadata, execution facts, authorization evidence, commit evidence, or verification results.
19. **C-MUSTNOT-85.** C MUST NOT claim exactly-once execution without an explicit verified external guarantee.
20. **C-MUSTNOT-86.** C MUST NOT convert a candidate schema, test fixture, or historical CI result into a frozen cross-Owner contract.
21. **C-MUSTNOT-87.** C MUST NOT introduce unmeasured runtime thresholds or performance guarantees as verified constants.
22. **C-MUSTNOT-88.** C MUST NOT weaken authorization, Forget, canonical-data, or trust invariants to optimize latency, cache behavior, or Provider compatibility.

---
