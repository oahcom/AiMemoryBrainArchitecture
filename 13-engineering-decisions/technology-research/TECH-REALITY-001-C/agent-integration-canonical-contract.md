# C Canonical Agent Integration Contract

**Document ID:** TECH-REALITY-001-C-CANONICAL
**Owner:** C — Agent Integration
**Status:** C-OWNED SEMANTIC REQUIREMENTS PROPOSED; NOT CROSS-OWNER WIRE-FROZEN
**Evidence layer:** PROPOSED; REPOSITORY_OBSERVED for document existence only.
**Normative scope:** Agent integration, inference Request/Attempt, Provider handoff, Tool evidence and telemetry correlation.
**Architecture reference:** `13-engineering-decisions/architecture-freeze-v3-contract.md`

This document is a C-owned normative proposal. It does not approve cross-Owner interfaces, schemas, wire formats, persistence, authorization policies or deployment decisions. Historical and candidate protocols are not modified or approved here.

## 1. Authority and ownership

C owns:
- Agent and Agent Runtime integration.
- Inference Request and Attempt semantics.
- Provider handoff and response-observation semantics.
- Provider outcome evidence within C's boundary.
- Tool integration and side-effect observation.
- Cross-stage correlation and C-owned failure/recovery semantics.
- Preservation of external authorization, trust, lifecycle, commit and Applied decisions.

| Owner | Controlling responsibility | C boundary |
|---|---|---|
| A | System integration and deployment | Respect approved topology |
| B | Typed domain meaning and canonical domain semantics | Do not create competing types or epistemic authority |
| D | Canonical lifecycle and Forget | Respect invalidation and Forget decisions |
| E | Derived-memory production | Do not claim derived-memory authority |
| F | Retrieval and activation | Respect retrieval and activation contracts |
| G | ContextVersion and Applied | Preserve delivery evidence; never decide Applied |
| H | BMCP schema, Wire Contract and ACK | Consume only explicitly accepted H contracts |
| I | Identity, authentication, authorization, trust and privacy | Preserve I-controlled decisions |
| Storage | Durable commit and persistence | Do not create independent canonical persistence |
 
V3 dependency authority: `13-engineering-decisions/architecture-freeze-v3-contract.md`, especially the approved `agent-integration` dependency boundary.

**C-MUSTNOT-01.** C MUST NOT redefine another Owner's responsibility.
**C-MUSTNOT-02.** C MUST NOT claim another Owner's approval from a schema, fixture, branch snapshot, discussion or successful experiment.
**C-MUSTNOT-03.** C MUST NOT bypass the approved architecture dependency or integration path.
**C-MUSTNOT-04.** C MUST NOT introduce direct SQLite access from Agent integration.
**C-MUSTNOT-05.** C MUST NOT introduce independent canonical storage or alternative Forget authority.

## 2. Normative clauses

The following clauses retain their original identifiers and meanings. Their authority is C's integration boundary; external decisions remain with the named external Owner.

### 2.1 Concepts, identity and inference

- **C-MUST-01:** Keep Agent, Agent Runtime, Model, Provider, Tool, Session, Principal, Inference Request, Inference Attempt, Operation, Provider Response, Tool Execution, Brain Candidate, Canonical Commit, ContextVersion and G Applied distinct.
- **C-MUSTNOT-06:** Do not collapse those concepts into one generic execution status or identity.
- **C-MUSTNOT-07:** Do not substitute Trace ID for Correlation ID, Request ID, Attempt ID, Operation ID, Session ID, Principal ID, Tool Execution ID, Provider request ID or Idempotency Key.
- **C-MUST-02:** Preserve each identifier's originating authority and scope.
- **C-MUST-03:** Consume authenticated Principal identity only through an approved I-controlled authentication and authorization boundary.
- **C-MUSTNOT-08:** Agent-supplied identity fields are not proof of an authenticated Principal.
- **C-MUSTNOT-09:** Do not create, elevate or silently replace Principal authority from Provider output, Tool parameters, Session metadata or client-controlled context.
- **C-MUST-04:** Every C-owned logical inference Request has a stable Request identity.
- **C-MUST-05:** Request identity distinguishes the logical request from individual execution Attempts.
- **C-MUST-06:** Every execution Attempt has a distinct, stable identity.
- **C-MUST-07:** Every Attempt is associated with its parent Request.
- **C-MUST-08:** Every Attempt preserves applicable Provider identity, submission boundary, idempotency scope and observable lifecycle evidence.
- **C-MUST-09:** Define idempotency scope for each C-controlled operation.
- **C-MUSTNOT-10:** Identical payloads do not establish idempotency.
- **C-MUSTNOT-11:** A Provider request identifier is not assumed globally unique or interchangeable with C's Attempt identity.
- **C-MUSTNOT-12:** Do not create a new Attempt merely because an acknowledgement was lost or a timeout occurred.
- **C-MUST-10:** If handoff may have occurred, reconcile the existing Attempt and applicable Provider idempotency evidence before deciding whether another Attempt is permissible.

### 2.2 Provider handoff and outcome

- **C-MUST-11:** Preserve these separate observations: Request creation; Attempt creation; request transformation; submission preparation; Provider handoff; Provider execution observation; response receipt; response parsing; response validation; Tool invocation; Tool outcome; Brain candidate submission; external canonical Commit decision; external ContextVersion/Applied decision.
- **C-MUSTNOT-13:** Do not collapse these stages into one success indicator.
- **C-MUSTNOT-14:** Transport handoff or Provider acceptance does not prove inference execution completed.
- **C-MUSTNOT-15:** Provider acknowledgement does not prove a usable response was generated.
- **C-MUSTNOT-16:** Response receipt does not prove validation passed.
- **C-MUSTNOT-17:** Response parsing does not prove a downstream operation succeeded.
- **C-SHOULD-01:** Preserve available relevant Provider-native response metadata without changing its meaning.
- **C-MUST-12:** When Provider metadata is absent, distinguish Unavailable, Not Reported, Unknown and Not Applicable.
- **C-MUSTNOT-18:** Do not silently synthesize missing Provider facts.
- **C-MUST-13:** C-owned final-request evidence binds the actual immutable request after all applicable transformations.
- **C-MUST-14:** Final-request evidence identifies the actual submission boundary, not an earlier draft or logical request.
- **C-MUSTNOT-19–25:** Do not modify historical/candidate `CSubmitOutcome 1.0.1` or H Unified `1.2.15` schemas, approve their fields, change signatures or wire versions, claim cross-Owner acceptance or production deployment, or infer H/I registration from schema presence.

### 2.3 Model output, evidence and trust

- **C-MUSTNOT-26:** Do not promote Model output to Verified Claim, Canonical Memory or authoritative domain fact solely because a Model or Provider returned it.
- **C-MUST-15:** Preserve evidence provenance and originating authority.
- **C-MUSTNOT-27:** Do not manufacture external authorization, Verified Read, Commit or Applied evidence.
- **C-MUSTNOT-28:** Agent assertion, Provider signature, Tool response, Trace or ordinary application log cannot substitute for the authority responsible for a decision.
- **C-MUSTNOT-29:** Successful authorization is not Content Trust.
- **C-MUST-16:** Preserve applicable trust and Taint information across Agent, Provider, Tool, compression, projection and context transformations.
- **C-MUSTNOT-30:** Do not silently remove, downgrade or replace an existing Taint state.
- **C-MUST-17:** Preserve the association between content and applicable provenance/trust metadata.
- **C-MUSTNOT-31:** Parsing, serialization, compression, caching or Provider handoff does not make content trusted.
- **C-MUST-18:** Respect external Forget, lifecycle invalidation and authorization revocation.
- **C-MUSTNOT-32:** Do not continue using stale Context or Memory references after applicable invalidation takes effect.
- **C-MUSTNOT-33:** Do not create an independent Forget implementation or determine authoritative lifecycle state.

### 2.4 Tool integration and side effects

- **C-MUST-19:** Keep Tool identity distinct from Agent, Provider, Principal and Session identity.
- **C-MUSTNOT-34:** Do not infer authorization from Tool registration, visibility, Agent configuration or previous successful invocation.
- **C-MUST-20:** Tool invocation respects the approved I-controlled authentication and authorization boundary.
- **C-MUSTNOT-35:** Client-supplied `principal_id`, namespace or equivalent identity parameters are not authenticated caller evidence.
- **C-MUST-21:** Use the approved Tool Catalog and dispatch semantics.
- **C-MUSTNOT-36:** Do not introduce an independent competing catalog for BMCP registration or authorization.
- **C-MUST-22:** Distinguish invocation requested, authorized, dispatched, execution observed, side effect observed, outcome acknowledged and outcome reconciled.
- **C-MUSTNOT-37:** A successful Tool response does not establish an actual external side effect or successful canonical Memory operation.
- **C-MUSTNOT-38:** Cancellation is not rollback.
- **C-MUST-23:** Preserve uncertainty when cancellation races with dispatch, execution or external side effects.
- **C-MUSTNOT-39:** Do not blindly retry non-idempotent side effects.
- **C-MUST-24:** When side-effect outcome is ambiguous, reconcile execution evidence and idempotency scope before issuing another operation.
- **C-MUSTNOT-40:** Do not claim exactly-once Tool execution without an explicit, verified external guarantee.
- **C-MUST-25:** Respect the Phase 1 read-only BMCP restriction.
- **C-MUSTNOT-41:** Do not expose or enable Phase 2 BMCP writes through Phase 1 registration, dispatch, configuration or fallback.

### 2.5 Failure, recovery and transaction boundary

- **C-MUST-26:** Preserve UNKNOWN or equivalent uncertainty when evidence cannot establish whether a boundary was crossed.
- **C-MUSTNOT-42:** Timeout, connection reset, lost acknowledgement, process interruption or missing response alone does not prove an operation was never invoked.
- **C-MUST-27:** For ambiguous Provider handoff, retain the original Attempt and reconcile its evidence before creating a replacement.
- **C-MUST-28:** Associate late results with their original Request and Attempt.
- **C-MUSTNOT-43:** Do not silently overwrite earlier observations with a late response.
- **C-MUST-29:** Preserve contradictory observations for reconciliation.
- **C-MUSTNOT-44:** Duplicate results are not independent successful business operations merely because received more than once.
- **C-MUST-30:** Preserve applicable idempotency and reconciliation context.
- **C-MUST-31:** Represent partial completion and uncertain side effects explicitly.
- **C-MUSTNOT-45:** Do not convert partial execution into full success through a generic status.
- **C-MUSTNOT-46:** Do not assume authorization, lifecycle check, revision or lease remains valid at Commit time.
- **C-MUST-32:** Applicable authoritative Runtime and lifecycle boundaries perform required current-state validation when C submits a candidate or write operation.
- **C-MUSTNOT-47:** Do not implement a parallel Commit authority.

### 2.6 Time, telemetry and privacy

- **C-MUST-33:** Preserve the time and ordering distinctions approved in V3 §3.6 #2185.
- **C-MUSTNOT-48:** Do not conflate Event Time, Recorded Time and Logical Commit Order.
- **C-MUSTNOT-49:** Do not infer canonical ordering from wall-clock timestamps alone.
- **C-MUSTNOT-50:** Do not substitute Provider response time for canonical Commit order.
- **C-MUST-34:** Preserve source timezone and uncertainty information where applicable.
- **C-MUSTNOT-51:** Do not silently introduce full bitemporal semantics as a Phase 1 requirement or claim Phase 2 implementation.
- **C-MUST-35:** Preserve distinct meanings of Trace, Correlation, Request, Attempt, Operation, Session and Principal identifiers.
- **C-MUSTNOT-52:** Do not substitute identifiers merely because they propagate through the same telemetry context.
- **C-MUST-36:** Minimize sensitive content in ordinary telemetry.
- **C-MUSTNOT-53:** Do not assume prompts, Model output, Tool payloads, Memory content or Principal attributes are safe for unrestricted logging.
- **C-MUSTNOT-54:** Ordinary logs, metrics and distributed traces are not immutable audit proof.
- **C-MUSTNOT-55:** Do not claim I-controlled audit guarantees from an observability backend unless I explicitly approves that use.
- **C-MUST-37:** Respect I-owned privacy and data-retention requirements.
- **C-MUSTNOT-56:** C does not independently establish retention periods, export permissions, identity disclosure rules or production audit guarantees.
- **C-MUST-38:** Preserve OPEN when an applicable I decision is unavailable.
- **C-MUSTNOT-57:** Do not claim approval when that I decision is unavailable.

### 2.7 Compatibility, change and acceptance

- **C-MUST-39:** Preserve version and acceptance status of external contracts.
- **C-MUSTNOT-58:** Do not silently reinterpret H schemas, B domain types, I authorization artifacts, D lifecycle contracts, G Applied contracts or Storage persistence contracts.
- **C-MUSTNOT-59:** Local tests, schema validators, mock callbacks, branch CI or research reviews do not independently establish cross-Owner acceptance.
- **C-MUST-40:** Changes affecting another Owner's fields, semantics, acceptance conditions or compatibility require that Owner's review.
- **C-MUST-41:** Normative changes identify the applicable successor version and preserve the previous version as historical evidence.
- **C-MUSTNOT-60:** C does not resolve another Owner's conflict unilaterally.
- **C-MUST-42:** PROPOSED, OWNER REVIEW PENDING, OWNER ACCEPTED, IMPLEMENTED, TESTED, VERIFIED and FROZEN remain distinct.
- **C-MUSTNOT-61:** Do not infer status solely from documentation completeness.
- **C-MUSTNOT-62:** A test plan is not a test result.
- **C-MUSTNOT-63:** A local test is not cross-Owner acceptance.
- **C-MUSTNOT-64:** Branch CI is not production deployment evidence.
- **C-MUSTNOT-65:** Provider or Tool response success is not canonical Memory success.
- **C-MUSTNOT-66:** No C document declares G Applied.

### 2.8 Original consolidated prohibition identifiers

These original summary identifiers are retained; their semantic counterparts are in the clauses above.

- **C-MUSTNOT-67:** No claim of authority over B, D, E, F, G, H, I, Storage or A. (01–02)
- **C-MUSTNOT-68:** No competing canonical Memory or lifecycle authority. (05, 33)
- **C-MUSTNOT-69:** No direct SQLite access. (04)
- **C-MUSTNOT-70:** No Agent-controlled authenticated Principal identity. (08)
- **C-MUSTNOT-71:** Tool capability or visibility is not authorization. (34)
- **C-MUSTNOT-72:** No Phase 2 BMCP writes through Phase 1. (41)
- **C-MUSTNOT-73:** Provider handoff is not completed inference. (14)
- **C-MUSTNOT-74:** HTTP, Provider, parsing or Tool success is not canonical operation success. (37, 65)
- **C-MUSTNOT-75:** No `NOT_INVOKED` claim from timeout or lost ACK alone. (42)
- **C-MUSTNOT-76:** No blind retry of non-idempotent side effects. (39)
- **C-MUSTNOT-77:** No direct promotion of Model output to Verified Claim or Canonical Memory. (26)
- **C-MUSTNOT-78:** Verified Read is not Content Trust. (29)
- **C-MUSTNOT-79:** Do not discard or downgrade applicable Taint. (30)
- **C-MUSTNOT-80:** Do not reuse invalidated Context or Memory references. (32)
- **C-MUSTNOT-81:** C observations do not establish Commit or G Applied. (27, 66)
- **C-MUSTNOT-82:** Do not substitute Trace, Correlation, Request, Attempt, Operation, Session or Principal identifiers. (07, 52)
- **C-MUSTNOT-83:** Ordinary telemetry is not immutable audit proof. (54)
- **C-MUSTNOT-84:** Do not invent Provider metadata, execution, authorization, Commit or verification facts. (18, 27–28)
- **C-MUSTNOT-85:** No exactly-once claim without verified external guarantee. (40)
- **C-MUSTNOT-86:** Candidate schemas, fixtures and historical CI do not create a frozen cross-Owner contract. (02, 59)
- **C-MUSTNOT-87:** Do not present unmeasured runtime thresholds or performance guarantees as verified constants.
- **C-MUSTNOT-88:** Do not weaken authorization, Forget, canonical-data or trust invariants for latency, caching or Provider compatibility.

## 3. Evidence, status and limitations

**Evidence layer:** PROPOSED; repository presence is REPOSITORY_OBSERVED only.  
**Implementation:** NOT ESTABLISHED.  
**Cross-Owner acceptance:** OPEN / NOT ESTABLISHED.  
**Wire freeze:** NOT FROZEN.

The controlling architecture reference is `13-engineering-decisions/architecture-freeze-v3-contract.md`. It is referenced, not reproduced here.

This document cannot prove:
- Provider execution or production deployment.
- Cross-Owner approval or wire freeze.
- I authorization or privacy approval.
- D lifecycle/Forget completion.
- Storage durable Commit.
- G Applied.
- Runtime, security, performance or conformance test results.

**Decision Owner:** C for C-owned integration requirements. A, B, D, E, F, G, H, I and Storage retain their respective decisions as mapped in §1.

## 4. 中文要点

C 负责 Agent 集成、Request/Attempt、Provider Handoff、Tool 集成证据、关联及自身失败恢复语义；不接管任何外部 Owner 权威。

必须保持 Request、Attempt、Handoff、Provider Execution、Output Receipt、Validation、Tool Execution、Brain Commit 和 G Applied 分离。超时、ACK 丢失、取消、迟到结果、重复结果和不确定副作用均不得被错误转化为成功或未执行。

身份、授权、Taint、Forget、CAS/Lease、Commit、Applied、Telemetry 和隐私边界必须保持原有裁决权。Phase 1 BMCP 只读。不得声称 exactly-once、生产部署、跨 Owner 接受或未测量的性能保证。

全部 C-MUST、C-MUSTNOT 和 C-SHOULD 编号均在英文规范部分保留，编号不重排。

证据层：PROPOSED / REPOSITORY_OBSERVED（仅文档存在）。  
裁决 Owner：C；外部领域由 §1 所列 Owner 决定。  
不能证明：实现、跨 Owner 批准、生产安全或运行时正确性。

## 5. Removed clauses

| Clause ID | Reason |
|---|---|
| None | No numbered normative clause removed. Duplicate explanatory prose only. |

## 6. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Detailed authoring and session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
