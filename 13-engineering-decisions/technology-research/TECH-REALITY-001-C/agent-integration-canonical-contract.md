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

## 完整中文版本

# C 规范 Agent 集成合同

**文档 ID：** TECH-REALITY-001-C-CANONICAL  
**Owner：** C — Agent Integration  
**状态：** C 自有语义要求提案；尚未冻结为跨 Owner Wire Contract。  
**规范范围：** Agent 集成、推理 Request/Attempt 语义、Provider Handoff 证据、Tool 集成证据要求及遥测关联要求。  
**架构依据：** `13-engineering-decisions/architecture-freeze-v3-contract.md`  
**兼容性：** 本文件不修改、批准或冻结任何历史或候选协议。

---

## 1. 目的与规范权威

本文件定义 C 负责的 Agent、推理 Provider、Tool 与 Memory Brain 集成语义要求。

本文件规定 C 控制的集成组件必须满足的要求，同时保持 V3 架构合同规定的权威边界。

本文件属于 C 自有规范提案。它不独立批准跨 Owner 接口、Schema、Wire Format、持久化语义、授权策略或部署决策。

### 1.1 规范用语

MUST、MUST NOT、SHOULD、SHOULD NOT 和 MAY 表示本文件明确授权范围内的要求。

使用 MUST 或 MUST NOT 的要求，只有在 C 自有职责范围内，或者要求 C 保留并遵守明确指定的外部 Owner 决策时，才具有可执行性。

C 不得通过本文件向其他 Owner 强加新的实现义务。

### 1.2 权威依据

以下 V3 章节是控制性架构依据：

| 依据 | 相关权威 |
|---|---|
| V3 §1.2 — 权威与依赖原则 | 单一权威、Evidence 信任、受控依赖 |
| V3 §1.3 — 适用阶段 | Phase 1 与 Phase 2 分离 |
| V3 §1.4 — 冻结与验收区别 | 批准不等于实现或验证 |
| V3 §2.5 — OD-04 | Phase 1 最小时间语义和只读 BMCP |
| V3 §3.1 — #2180 | Workspace DAG、`agent-integration` 依赖边界 |
| V3 §3.2 — #2181 | D Authority、防伪 Evidence、Watermark 边界 |
| V3 §3.4 — #2183 | Semantic Regions、Provider Wire Adapter、ToolCall/ToolResult 配对、CacheBreakpoint |
| V3 §3.6 — #2185 | 时间语义、Revision 分离、提交时 CAS/Lease 重新验证 |
| V3 §3.7 — #2186 | BMCP 调用方认证、Phase 边界、连续 Taint、Tool Catalog |
| V3 附录 A BR-02 | 防伪 Evidence |
| V3 附录 A BR-05 | 可信调用方认证 |
| V3 附录 A BR-05b | Verified Read 不建立 Content Trust |
| V3 附录 B NT-03 | 结构化 CacheBreakpoint 元数据 |
| V3 附录 B NT-07 / NT-08 | 单一事实来源 Tool Catalog 和 Catalog/Runtime 一致性 |

当本文件与 V3 合同出现不一致时，除非授权 Owner 明确批准后续变更，否则以 V3 架构决策为准。

C 自有要求不得仅仅因为使用了 MUST，就覆盖其他 Owner 的权威。

---

## 2. 所有权与职责边界

### 2.1 C 自有职责

C 负责以下集成语义：

1. Agent 与 Agent Runtime 集成边界。
2. Inference Request 和 Attempt 身份要求。
3. Provider Handoff 与响应观察语义。
4. C 集成边界内的 Provider Outcome 证据要求。
5. Tool 集成和副作用观察要求。
6. Inference、Provider、Tool 和 Agent 执行观察之间的关联。
7. C 自有编排的失败分类和恢复要求。
8. 保留外部授权、信任、生命周期、Commit 和 Applied 决策。
9. 不重新定义外部领域语义或 Wire Contract 的 Provider Adapter 要求。

### 2.2 外部权威

以下权威始终属于 C 以外的 Owner：

| Owner | 专属或控制性职责 | C 的义务 |
|---|---|---|
| A | 系统集成、架构组合、部署决策 | 遵守已批准的系统拓扑和部署边界 |
| B | 类型化领域含义和规范领域语义 | 保留领域含义，不创建竞争类型或认识论权威 |
| D | 规范生命周期、Forget 权威及相关生命周期决策 | 遵守生命周期失效和 Forget 决策 |
| E | 派生记忆生产 | 不声明派生记忆权威 |
| F | 检索和激活 | 遵守检索和激活合同 |
| G | ContextVersion 和 Applied 判定 | 保留交付证据，永不决定 Applied |
| H | BMCP Schema、Wire Contract、ACK 和协议验收 | 只消费明确接受的 H 合同 |
| I | 身份、认证、授权、信任和隐私治理 | 获取并保留 I 控制的授权与信任决策 |
| Storage | 持久化 Commit、存储可见性和持久化机制 | 不建立独立规范持久化路径 |

**C-MUSTNOT-01.** C 不得重新定义此表中的任何职责。

**C-MUSTNOT-02.** C 不得根据 Schema、测试夹具、分支快照、讨论记录或成功的集成实验，宣称已经获得其他 Owner 的批准。

### 2.3 V3 依赖边界

V3 §3.1 #2180 的依赖决策控制 `agent-integration`。

架构合同规定 `agent-integration` 是集成层组件，其依赖包括：

- `memory-domain`
- `memory-runtime`

在已批准架构允许的范围内，可以使用来自 `memory-context` 的已验证上下文边界。

**C-MUSTNOT-03.** C 不得引入绕过已批准架构的依赖或集成路径。

特别是，C 不得引入直接 SQLite 访问、独立规范存储实现或替代 Forget 权威。

**C-MUSTNOT-04.** C 不得在 Agent 集成中引入直接 SQLite 访问。

**C-MUSTNOT-05.** C 不得引入独立规范存储实现或替代 Forget 权威。

具体依赖图由 V3 及其实现级架构控制，不由 C 自行编造依赖矩阵。

---

## 3. 概念与身份分离

### 3.1 不同概念

在 C 自有集成语义中，以下概念 MUST 保持独立：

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

**C-MUST-01.** C 必须将 Agent、Agent Runtime、Model、Provider、Tool、Session、Principal、Inference Request、Inference Attempt、Operation、Provider Response、Tool Execution、Brain Candidate、Canonical Commit、ContextVersion 和 G Applied 保持为不同概念。

**C-MUSTNOT-06.** C 不得将这些概念合并为单一通用执行状态或身份。

### 3.2 标识符分离

以下标识符 MUST NOT 相互替代：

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

**C-MUSTNOT-07.** C 不得使用 Trace ID 替代 Correlation ID、Request ID、Attempt ID、Operation ID、Session ID、Principal ID、Tool Execution ID、Provider-specific request ID 或 Idempotency Key。

**C-MUST-02.** C 必须保留标识符的来源权威和作用域。

标识符存在不代表身份已认证、授权已完成、所有权已确定、执行已成功或提交已持久化。

### 3.3 Principal 身份

**C-MUST-03.** C 必须仅通过经过批准的 I 控制认证和授权边界，消费已经认证的 Principal 身份。

**C-MUSTNOT-08.** C 不得将 Agent 提供的身份字段作为 Principal 已认证的证明。

**C-MUSTNOT-09.** C 不得根据 Provider 输出、Tool 参数、Session 元数据或客户端控制的上下文创建、提升或静默替换 Principal 权限。

V3 §3.7 #2186 和附录 A BR-05 的 BMCP 可信调用方身份规则继续具有控制性。

---

## 4. Inference Request 与 Attempt 语义

### 4.1 Request 身份

**C-MUST-04.** 每个由 C 管理的逻辑 Inference Request 必须具有稳定的 Request 身份。

**C-MUST-05.** Request 身份必须将逻辑请求与单独的执行尝试区分开。

### 4.2 Attempt 身份

**C-MUST-06.** 每次执行 Attempt 必须具有独立且稳定的 Attempt 身份。

**C-MUST-07.** Attempt 必须关联其父 Request。

**C-MUST-08.** Attempt 必须保留适用的 Provider 身份、提交边界、幂等作用域及可观察生命周期证据。

### 4.3 幂等性

**C-MUST-09.** C 必须为其控制的每种操作定义幂等作用域。

**C-MUSTNOT-10.** C 不得仅因为两个请求的载荷相同，就假定它们具有幂等性。

**C-MUSTNOT-11.** C 不得假定 Provider Request ID 具有全局唯一性，或可以替代 C 自有 Attempt 身份。

### 4.4 Attempt 创建

**C-MUSTNOT-12.** 不得仅因为 ACK 丢失或发生超时就创建新的 Attempt。

**C-MUST-10.** 当 Handoff 可能已经发生时，C 必须先对原 Attempt 及其适用的 Provider 幂等证据进行对账，再决定是否允许另一个 Attempt。

此要求约束 C 自有重试编排，不构成对 Provider 端恰好一次执行的保证。

---

## 5. Provider Handoff 与 Outcome 语义

### 5.1 独立执行阶段

**C-MUST-11.** C 必须将以下阶段保留为独立观察：

1. Request 创建。
2. Attempt 创建。
3. Request 转换。
4. 提交准备。
5. Provider Handoff。
6. Provider 执行观察。
7. Response 接收。
8. Response 解析。
9. Response 验证。
10. Tool 调用（如适用）。
11. Tool Outcome 观察。
12. Brain Candidate 提交（如适用）。
13. 外部规范 Commit 决策。
14. 外部 ContextVersion 和 Applied 决策。

**C-MUSTNOT-13.** 不得将这些阶段合并为单一成功指标。

### 5.2 Handoff 不等于执行完成

**C-MUSTNOT-14.** 不得将成功的传输 Handoff 或 Provider 接受解释为推理执行已完成的证明。

**C-MUSTNOT-15.** 不得将 Provider ACK 解释为已经生成可用响应的证明。

**C-MUSTNOT-16.** 不得将收到 Response 解释为 Response 已通过验证的证明。

**C-MUSTNOT-17.** 不得将完成解析解释为下游操作已成功的证明。

### 5.3 Provider 原生元数据

**C-SHOULD-01.** 当 Provider 原生响应元数据存在且与 C 自有证据边界相关时，C 应保留这些元数据及其原有含义。

元数据缺失时，C 必须保留以下状态之间的明确区别：

- Unavailable
- Not Reported
- Unknown
- Not Applicable

**C-MUST-12.** Provider 元数据缺失时，C 必须保留 Unavailable、Not Reported、Unknown 和 Not Applicable 之间的区别。

**C-MUSTNOT-18.** C 不得静默合成缺失的 Provider 事实。

### 5.4 最终请求证据

**C-MUST-13.** C 自有最终请求证据必须绑定经过所有适用转换后的实际不可变请求。

**C-MUST-14.** 最终请求证据必须标识真实提交边界，而不只是较早的草稿或逻辑请求。

此要求不证明 Provider 已接受、Provider 执行已完成或外部 Commit 已发生。

### 5.5 历史与候选 Outcome 合同

历史 `CSubmitOutcome 1.0.1` 和 H Unified `1.2.15` 产物继续属于历史或候选产物，除非各自 Owner 明确接受后继合同。

本文件不得：

- **C-MUSTNOT-19.** 修改其 Schema。
- **C-MUSTNOT-20.** 批准其字段。
- **C-MUSTNOT-21.** 修改其签名配置。
- **C-MUSTNOT-22.** 修改其 Wire Version。
- **C-MUSTNOT-23.** 声称其已获得跨 Owner 接受。
- **C-MUSTNOT-24.** 声称其已经生产部署。
- **C-MUSTNOT-25.** 根据 Schema 存在推断 H 或 I 已注册。

任何规范性字段级变更都必须由相关 Owner 审查，并明确标识不可变的后继版本。

---

## 6. Model Output、Evidence 与信任边界

### 6.1 Model Output

Model 生成内容在通过适用的外部验证和接受边界之前，均属于不可信输出。

**C-MUSTNOT-26.** C 不得仅因为 Model 或 Provider 返回内容，就将 Model Output 升级为 Verified Claim、Canonical Memory 或权威领域事实。

### 6.2 Evidence 来源

**C-MUST-15.** C 必须保留其传递的 Evidence 来源及其原始权威。

**C-MUSTNOT-27.** C 不得伪造外部授权证据、Verified Read 证据、Commit 证据或 Applied 证据。

**C-MUSTNOT-28.** C 不得将 Agent 声明、Provider 签名、Tool 响应、Trace 或普通应用日志当成相应决策权威的替代品。

### 6.3 Verified Read 与 Content Trust

C 必须保留 V3 §3.7 #2186 和附录 A BR-05b 确立的区别：

- Verified Read 建立适用的读取授权和验证结果。
- Verified Read 本身不能独立证明返回内容可信。

**C-MUSTNOT-29.** C 不得将授权成功等同于内容可信。

**C-MUST-16.** C 必须在 Agent、Provider、Tool、压缩、投影和上下文转换过程中保留适用的信任及 Taint 信息。

详细验证和信任语义仍由相关 V3 和 Owner 合同控制。

### 6.4 Taint 保留

**C-MUSTNOT-30.** C 不得在集成转换过程中静默移除、降低或替换已有 Taint 状态。

**C-MUST-17.** C 必须保留内容与其适用来源及信任元数据之间的关联。

**C-MUSTNOT-31.** C 不得将成功解析、序列化、压缩、缓存或 Provider Handoff 视为内容已经可信的证据。

### 6.5 Forget 与撤权

**C-MUST-18.** C 必须遵守外部 Forget、生命周期失效和授权撤销决策。

**C-MUSTNOT-32.** 适用失效已经生效后，C 不得继续使用过期 Context 或 Memory Reference。

**C-MUSTNOT-33.** C 不得建立独立 Forget 实现或自行决定权威生命周期状态。

---

## 7. Tool 集成与副作用

### 7.1 Tool 身份与能力

**C-MUST-19.** C 必须将 Tool 身份与 Agent、Provider、Principal 和 Session 身份保持分离。

已声明的 Tool Capability 描述可用操作，不会独立授予授权。

**C-MUSTNOT-34.** C 不得根据 Tool 注册、Tool 可见性、Agent 配置或先前成功调用推断授权。

### 7.2 授权边界

**C-MUST-20.** Tool 调用必须遵守已批准的 I 控制认证和授权边界。

对于 BMCP，调用方身份必须来源于 V3 §3.7 #2186 和附录 A BR-05 指定的可信传输边界。

**C-MUSTNOT-35.** C 不得将客户端提供的 `principal_id`、namespace 或等价身份参数视为已认证调用方证据。

### 7.3 Tool Catalog

C 必须使用已批准的 Tool Catalog 和 Dispatch 语义。

**C-MUST-21.** C 必须使用已批准的 Tool Catalog 和 Dispatch 语义。

**C-MUSTNOT-36.** C 不得引入独立竞争 Catalog，作为 BMCP Tool 注册或授权的替代权威。

单一事实来源 Tool Catalog 和 Catalog/Runtime 一致性要求继续由 V3 §3.7 #2186 及附录 B NT-07 / NT-08 控制。

### 7.4 副作用证据

**C-MUST-22.** C 必须区分：

- Invocation requested。
- Invocation authorized。
- Invocation dispatched。
- Execution observed。
- Side effect observed。
- Outcome acknowledged。
- Outcome reconciled。

**C-MUSTNOT-37.** Tool 响应成功不得自动证明真实外部副作用已经发生，也不得自动证明规范 Memory 操作成功。

### 7.5 取消

**C-MUSTNOT-38.** 不得将取消解释为回滚。

**C-MUST-23.** 当取消与 Dispatch、执行或外部副作用发生竞争时，C 必须保留不确定性。

### 7.6 重试

**C-MUSTNOT-39.** C 不得盲目重试非幂等副作用。

当副作用结果不明确时，C 必须在再次发出操作前，对适用的执行证据和幂等作用域进行对账。

**C-MUST-24.** 当副作用结果不明确时，C 必须在再次发出操作前，对适用的执行证据和幂等作用域进行对账。

**C-MUSTNOT-40.** C 不得在没有明确且经过验证的外部保证时声称 Tool 执行恰好一次。

### 7.7 Phase 1 BMCP 限制

**C-MUST-25.** C 必须遵守 V3 §2.5 和 §3.7 #2186 的 Phase 1 只读 BMCP 限制。

**C-MUSTNOT-41.** C 不得通过 Phase 1 注册、Dispatch、配置或回退行为暴露或启用 Phase 2 BMCP 写操作。

Phase 2 能力必须使用其指定的架构边界和授权控制。

---

## 8. 失败与恢复语义

### 8.1 未知结果

**C-MUST-26.** 当现有证据无法确定某个边界是否已经跨越时，C 必须保留 UNKNOWN 或等价的不确定状态。

**C-MUSTNOT-42.** 超时、连接重置、ACK 丢失、进程中断或响应缺失，不得单独证明操作从未被调用。

### 8.2 Handoff 不确定性

**C-MUST-27.** 当 Provider Handoff 状态不明确时，C 必须保留原 Attempt 并先对账其证据，再创建替代 Attempt。

### 8.3 迟到结果

**C-MUST-28.** 迟到结果必须关联原始 Request 和 Attempt。

**C-MUSTNOT-43.** C 不得使用迟到响应静默覆盖先前观察。

**C-MUST-29.** 当存在相互矛盾的观察时，C 必须保留冲突并进入对账。

### 8.4 重复结果

**C-MUSTNOT-44.** C 不得仅因为结果被接收多次，就将重复结果解释为独立成功的业务操作。

**C-MUST-30.** C 必须保留适用的幂等性和对账上下文。

### 8.5 部分执行

**C-MUST-31.** C 必须明确表示部分完成和不确定副作用。

**C-MUSTNOT-45.** C 不得通过通用成功状态将部分执行转换为完全成功。

### 8.6 Commit 边界

**C-MUSTNOT-46.** C 不得假定先前有效的授权、生命周期检查、Revision 或 Lease 在 Commit 时仍然有效。

当 C 提交 Candidate 或写操作时，适用的权威 Runtime 和生命周期边界必须执行必要的当前状态验证。

**C-MUST-32.** 当 C 提交 Candidate 或写操作时，适用的权威 Runtime 和生命周期边界必须执行必要的当前状态验证。

相关 CAS/Lease 和提交时重新验证要求由 V3 §3.6 #2185 控制。

**C-MUSTNOT-47.** C 不得实现平行 Commit 权威。

---

## 9. 时间与顺序语义

C 必须保留 V3 §3.6 #2185 批准的时间和顺序区别。

至少，C 集成证据不得混淆：

- Event Time。
- Recorded Time。
- Logical Commit Order。

**C-MUST-33.** C 必须保留 V3 §3.6 #2185 批准的时间和顺序区别。

**C-MUSTNOT-48.** C 不得混淆 Event Time、Recorded Time 和 Logical Commit Order。

**C-MUSTNOT-49.** C 不得仅根据墙上时钟时间戳推断规范顺序。

**C-MUSTNOT-50.** C 不得使用 Provider Response 时间替代规范 Commit 顺序。

**C-MUST-34.** 在适用时，C 必须保留来源时区和不确定性信息。

完整 `valid-time` 和 `system-time` 双时态查询语义仍属于 V3 §2.5 和 §3.6 #2185 规定的 Phase 2 能力。

**C-MUSTNOT-51.** C 不得静默引入完整双时态语义作为 Phase 1 要求，也不得声称 Phase 2 能力已经实现。

---

## 10. 遥测与关联

### 10.1 标识符完整性

**C-MUST-35.** C 必须保留 Trace、Correlation、Request、Attempt、Operation、Session 和 Principal 标识符各自不同的含义。

**C-MUSTNOT-52.** C 不得仅因为这些标识符可以在相同遥测上下文中传播，就使用一个标识符替代另一个。

### 10.2 遥测数据最小化

**C-MUST-36.** C 必须最小化普通遥测中的敏感内容。

**C-MUSTNOT-53.** C 不得假定 Prompt、Model Output、Tool Payload、Memory 内容或 Principal 属性可以不受限制地记录。

### 10.3 审计边界

**C-MUSTNOT-54.** 普通应用日志、Metrics 和分布式 Trace 不得被描述为不可变审计证明。

**C-MUSTNOT-55.** 除非 I 明确批准相应用途，否则 C 不得声称可观测性后端提供 I 控制的审计保证。

### 10.4 隐私治理

**C-MUST-37.** C 必须遵守 I 所有的隐私和数据保留要求。

**C-MUSTNOT-56.** C 不得自行确定保留期限、数据导出权限、身份披露规则或生产审计保证。

当适用的 I 决策不可获得时，C 必须保留 OPEN 状态，并且不得声称已经获得批准。

**C-MUST-38.** 当适用的 I 决策不可获得时，C 必须保留 OPEN 状态。

**C-MUSTNOT-57.** 当适用的 I 决策不可获得时，C 不得声称已经获得批准。

---

## 11. 兼容性与变更控制

### 11.1 外部合同

**C-MUST-39.** C 必须保留外部合同的版本和接受状态。

**C-MUSTNOT-58.** C 不得静默重新解释 H Schema、B 领域类型、I 授权产物、D 生命周期合同、G Applied 合同或 Storage 持久化合同。

### 11.2 候选兼容性

候选接口不等于冻结接口。

**C-MUSTNOT-59.** 本地测试成功、Schema Validator 成功、Mock Callback、分支级 CI 结果或研究审查，不得独立证明跨 Owner 接受。

### 11.3 后继版本

影响其他 Owner 字段、语义、接受条件或兼容要求的变更必须由该 Owner 审查。

**C-MUST-40.** 影响其他 Owner 字段、语义、接受条件或兼容要求的变更必须由该 Owner 审查。

**C-MUST-41.** 规范性变更必须标识适用的后继版本，并将此前版本保留为历史证据。

### 11.4 冲突解决

当 C 研究与已批准的外部合同冲突时：

1. 保留冲突观察。
2. 识别控制该事项的 Owner。
3. 将 C 提议行为标记为 BLOCKED 或 OPEN。
4. 请求明确的 Owner 决策。
5. 仅在决策可验证后更新 C 文档。

**C-MUSTNOT-60.** C 不得单方面解决其他 Owner 的冲突。

---

## 12. 接受与验证状态

本文件定义拟议的规范集成要求，不声称这些要求已经实现或测试。

以下状态必须保持区分：

| 状态 | 含义 |
|---|---|
| PROPOSED | C 已记录要求或候选方案 |
| OWNER REVIEW PENDING | 等待外部 Owner 决策 |
| OWNER ACCEPTED | 相关 Owner 已明确接受合同 |
| IMPLEMENTED | 对应实现已经存在 |
| TESTED | 所需测试已经实际执行 |
| VERIFIED | 所需证据已经独立核验 |
| FROZEN | 授权决策及版本已明确冻结 |

**C-MUST-42.** PROPOSED、OWNER REVIEW PENDING、OWNER ACCEPTED、IMPLEMENTED、TESTED、VERIFIED 和 FROZEN 状态必须保持区分。

**C-MUSTNOT-61.** 不得仅凭文档完整性推断任何状态。

**C-MUSTNOT-62.** 不得将测试计划描述为测试结果。

**C-MUSTNOT-63.** 不得将本地测试描述为跨 Owner 接受。

**C-MUSTNOT-64.** 不得将分支级 CI 结果描述为生产部署证据。

**C-MUSTNOT-65.** 不得将 Provider 或 Tool 响应成功描述为规范 Memory 成功。

**C-MUSTNOT-66.** 任何 C 文档都不得声明 G Applied。

### 12.1 当前 C 合同状态

**C 自有语义要求提案；尚未冻结为跨 Owner Wire Contract。**

历史 C Provider Outcome 和 H BMCP 产物仍受各自 Owner 接受及兼容性边界约束。

当前 Gate 状态记录在本研究包 README 中，不因本合同修订而升级。

---

## 13. 明确禁止事项汇总

以下禁止事项在 C 的权威和集成行为范围内均为强制要求：

1. **C-MUSTNOT-67.** C 不得声称拥有 B、D、E、F、G、H、I、Storage 或 A 的权威。
2. **C-MUSTNOT-68.** C 不得创建竞争性的规范 Memory 或生命周期权威。
3. **C-MUSTNOT-69.** C 不得在 Agent 集成中引入直接 SQLite 访问。
4. **C-MUSTNOT-70.** C 不得接受 Agent 控制的身份作为已认证 Principal 证据。
5. **C-MUSTNOT-71.** C 不得将 Tool Capability 声明或可见性视为授权。
6. **C-MUSTNOT-72.** C 不得通过 Phase 1 暴露 Phase 2 BMCP 写操作。
7. **C-MUSTNOT-73.** C 不得将 Provider Handoff 等同于推理完成。
8. **C-MUSTNOT-74.** C 不得将 HTTP 成功、Provider 接受、响应解析或 Tool 成功等同于规范操作成功。
9. **C-MUSTNOT-75.** C 不得仅凭超时或 ACK 丢失认定 NOT_INVOKED。
10. **C-MUSTNOT-76.** C 不得盲目重试非幂等副作用。
11. **C-MUSTNOT-77.** C 不得直接将 Model Output 升级为 Verified Claim 或 Canonical Memory。
12. **C-MUSTNOT-78.** C 不得将 Verified Read 视为 Content Trust 的证明。
13. **C-MUSTNOT-79.** C 不得丢弃或降低适用的 Taint 信息。
14. **C-MUSTNOT-80.** Forget 或撤权后，C 不得复用已失效的 Context 或 Memory Reference。
15. **C-MUSTNOT-81.** C 不得根据 C 自有观察声称规范 Commit 或 G Applied。
16. **C-MUSTNOT-82.** C 不得互换 Trace、Correlation、Request、Attempt、Operation、Session 或 Principal 标识符。
17. **C-MUSTNOT-83.** C 不得将普通遥测视为不可变审计证明。
18. **C-MUSTNOT-84.** C 不得编造 Provider 元数据、执行事实、授权证据、Commit 证据或验证结果。
19. **C-MUSTNOT-85.** C 不得在没有明确且经过验证的外部保证时声称恰好一次执行。
20. **C-MUSTNOT-86.** C 不得将候选 Schema、测试夹具或历史 CI 结果转化为已冻结的跨 Owner 合同。
21. **C-MUSTNOT-87.** C 不得将未经测量的运行时阈值或性能保证作为已验证常量。
22. **C-MUSTNOT-88.** C 不得为优化延迟、缓存行为或 Provider 兼容性而削弱授权、Forget、规范数据或信任不变量。

