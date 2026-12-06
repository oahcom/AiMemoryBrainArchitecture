# Agent Integration Boundary

## 1. Purpose and boundary principle

C (Agent Integration) defines the integration boundary between Agent execution actors, Models, Providers, Tools, and Memory Brain operations. C owns integration requirements and the evidence needed to describe what happened at its integration boundary.

**C's boundary is an interface boundary, not an implementation boundary.** It defines responsibilities, authority handoffs, required distinctions, and evidence relationships. It does not prescribe that every responsibility must be implemented in one process, one repository, one service, or one specific framework. It does not grant C authority over the internal implementation or decisions of another pillar.

An Agent is an execution actor/runtime composition that plans, reasons, chooses actions, and coordinates tools. It is not identical to a Model, Provider, Tool, Process, Session, or authenticated Principal.

## 2. What C is responsible for

### 2.1 Agent and execution integration

C is responsible for:

- Defining integration requirements for Agent Host, Agent Client, Agent Gateway, and Agent Runtime interactions.
- Preserving distinctions among Agent, Model, Provider, Tool, Session, Request, Attempt, Operation, and Principal references.
- Defining how Agent execution requests are represented and correlated at the C boundary.
- Coordinating inference and tool handoffs without claiming ownership of the downstream authority.
- Keeping Agent frameworks and Provider implementations replaceable through explicit adapter boundaries.

C may define the integration contract for how an Agent asks Brain to perform an operation. C does not thereby own the Brain operation's domain meaning, authorization, lifecycle, durable commit, or Applied state.

### 2.2 Provider and inference integration

C is responsible for:

- Defining C-side inference Request and Attempt handling requirements.
- Preserving Provider-native response metadata where available and representing absent metadata explicitly.
- Recording and correlating Provider handoff observations and their available evidence.
- Defining safe reconciliation requirements for ambiguous handoffs, retries, late responses, and duplicate observations.
- Keeping Provider capability declarations explicit rather than assuming uniform behavior.

C's record of a Provider response is an integration observation. It is not proof that the inference artifact is authentic, that generated content is true, or that Brain accepted a domain operation.

### 2.3 Tool integration

C is responsible for:

- Defining how Agent-originated Tool proposals and dispatch requests cross the integration boundary.
- Preserving Tool identity, operation identity, authorization context references, and execution observations.
- Requiring Tool side effects to be separately authorized, identified, and evidenced by the authoritative execution boundary.
- Distinguishing Tool dispatch, Tool execution, Tool result receipt, and any subsequent Brain operation.
- Requiring ambiguous side effects to be reconciled rather than blindly retried.

C may orchestrate a Tool handoff and correlate the returned evidence. C cannot authorize the Tool action merely by initiating it, and cancellation does not establish rollback.

### 2.4 Integration evidence and observability

C is responsible for:

- Correlating C-owned Request, Attempt, handoff, and Tool integration observations.
- Preserving stage distinctions and the available source references.
- Recording unavailable, unknown, or unreported information without inventing a successful outcome.
- Minimizing sensitive content in telemetry and keeping telemetry separate from immutable audit evidence.
- Binding C's final-request evidence to the actual immutable post-transformation request and actual submit boundary when such evidence is required by the applicable contract.

C evidence describes what C observed or submitted. It does not independently prove H authenticity, I authorization, Storage commit, or G Applied.

## 3. What C is not responsible for

C does not own the following decisions or authoritative results:

| Concern | Authoritative owner | C boundary |
|---|---|---|
| Inference artifact authenticity and the authority to establish whether an inference artifact is genuine under the applicable inference evidence contract | H | C preserves and correlates available inference evidence; C MUST NOT self-certify authenticity or replace H's verification. |
| Domain meaning, typed domain references, and epistemic classification of claims | B | C carries typed references and candidate content; C MUST NOT decide that generated content is domain truth. |
| Authentication, Principal resolution, delegated authority, permission decisions, and authorization evidence | I | C supplies the request and authenticated context references; C MUST NOT infer authorization from payload claims or issue authorization evidence. |
| Canonical lifecycle semantics, Forget semantics, and enforcement of Forget/revocation fences | D | C invokes the governed operation and preserves its result; C MUST NOT define, bypass, or declare completion of Forget. |
| Canonical Commit and durable persistence/visibility mechanics | B / Storage | C submits through the authorized Brain path and correlates receipts; C MUST NOT write canonical storage directly or declare that Canonical Commit occurred. |
| ContextVersion and the authoritative G Applied decision/evidence | G | C supplies the required final-request evidence and consumes the authoritative result; C MUST NOT create, forge, or independently declare G Applied. |
| Derived-memory production | E | C may submit eligible candidates through governed interfaces; C MUST NOT claim ownership of derived-memory production. |
| Retrieval and activation semantics | F | C may request and consume governed retrieval results; C MUST NOT redefine retrieval authority or freshness semantics. |
| System architecture and deployment topology | A | C supplies integration constraints and evidence; C MUST NOT unilaterally approve system topology or deployment boundaries. |
| BMCP schema, wire protocol, and acknowledgement authority | H | C implements against an accepted contract; C MUST NOT freeze H schemas or claim H acceptance from local implementation. |

The H boundary in this table concerns inference-artifact authenticity and the applicable inference evidence contract. B remains authoritative for domain meaning and epistemic classification. A technically authentic inference artifact is not automatically a true domain claim.

## 4. Dependencies and consumers

### 4.1 What C depends on

C depends on the following authorities and contracts:

- **A — Architecture:** system-level component boundaries, deployment topology, and integration governance.
- **B — Domain semantics:** typed domain references, meaning, and epistemic classification.
- **D — Lifecycle:** canonical lifecycle and Forget rules, including invalidation and enforcement fences.
- **E — Derived memory:** governed derived-memory production semantics.
- **F — Retrieval:** retrieval and activation semantics, including applicable scope and freshness constraints.
- **G — Context:** ContextVersion, final application conditions, and authoritative Applied evidence.
- **H — Protocol and inference evidence:** BMCP schema, wire and acknowledgement semantics, and applicable inference-artifact authenticity evidence.
- **I — Identity and authorization:** authenticated Principal resolution, delegation, permission, trust, privacy, and authorization evidence.
- **B / Storage — Canonical persistence:** domain authorization of canonical meaning and durable Commit/Visibility mechanics.

A dependency does not transfer the dependency owner's authority to C. C must consume the applicable contract and preserve the resulting evidence boundary.

### 4.2 Who depends on C

The following consumers may depend on C's integration requirements and interfaces:

- Agent Hosts and Agent Clients that need to submit governed Brain requests.
- Agent Gateways and Agent Runtimes that coordinate Model, Provider, and Tool interactions.
- Provider adapters that need explicit capability and handoff semantics.
- Tool adapters that need dispatch, execution, and evidence-correlation requirements.
- Brain-side integration entry points that consume C-shaped requests and final-request evidence.
- Observability and reconciliation processes that need C-owned correlation across execution stages.

A consumer's dependency on C does not make C the authority for that consumer's identity, domain semantics, authorization, persistence, or Applied state.

## 5. Mandatory semantic distinctions

C MUST preserve the following distinctions in contracts, records, and operational claims:

1. `HANDOFF_ACCEPTED` is not `Inference Completed`.
2. `Inference Completed` is not `Output Received`.
3. `Output Received` is not `Validated`.
4. `Validated` is not `Brain Commit`.
5. `Brain Commit` is not `G Applied`.
6. `Verified Read` is not `Content Trusted`.
7. `Tool Success` is not `Provider Outcome`.
8. `Tool Success` is not `Brain Commit`.
9. HTTP success is not domain acceptance or canonical commit.
10. Trace, Correlation, Request, Attempt, Operation, Session, and Principal identifiers are not interchangeable.

A status may be asserted only by the authority and evidence appropriate to that status. C may record an observation at its own boundary; it may not promote that observation into a downstream authoritative result.

## 6. Concrete forms of boundary violation

The following are C boundary violations:

- **Self-certifying inference truth or authenticity:** C treats a Provider response, generated text, local parse, or C telemetry as proof that an inference artifact is genuine or that its content is true. H owns applicable inference-artifact authenticity; B owns domain meaning and epistemic classification.
- **Issuing authorization evidence:** C treats an Agent payload, Session identifier, Tool request, or successful handoff as proof of Principal authority, or signs/declares an authorization result without I authority. I owns identity, delegation, and authorization evidence.
- **Declaring Forget complete:** C marks data as forgotten, invalidated, or no longer usable without the authoritative D lifecycle operation and its enforcement evidence. D owns Forget semantics and fences.
- **Declaring Canonical Commit:** C treats request submission, Provider success, Tool success, HTTP success, or a receipt without the required authoritative persistence semantics as proof of Canonical Commit. B owns domain meaning; Storage owns durable commit and visibility mechanics.
- **Declaring G Applied:** C creates an Applied assertion, forges an attestation, or infers Applied from delivery, acknowledgement, or request receipt. G alone owns the Applied decision and its authoritative evidence.
- **Bypassing the authorized Brain path:** C or an Agent writes directly to canonical storage or performs a lifecycle mutation outside the authorized D/Brain operation.
- **Collapsing execution stages:** C merges handoff, invocation, completion, response receipt, validation, Tool execution, Brain commit, and Applied into one generic success state.
- **Retrying ambiguous side effects blindly:** C creates a new execution or repeats a non-idempotent Tool side effect without reconciling the original Attempt and applicable idempotency scope.

These violations are authority violations even if the implementation is technically located inside a C-owned repository or process. Repository ownership and process placement do not change the authority boundary.

## 7. Normative integration requirements

1. All state-changing Brain requests MUST be resolved through the authoritative boundary for authenticated Principal, Scope, authorization, idempotency, and applicable lifecycle checks.
2. Agent, Provider, and Tool payload identifiers MUST be treated as references or claims, never as authentication credentials.
3. Canonical writes MUST use the authorized Brain path and the applicable D and Storage controls. Agent and Tool execution MUST NOT create a direct canonical-storage path.
4. C MUST preserve Request and Attempt identity and the applicable idempotency scope across ambiguous handoff and recovery.
5. Late and duplicate results MUST be represented as additional observations; conflicts MUST be reconciled rather than silently overwritten.
6. Tool side effects MUST have their own authorization, operation identity, and execution evidence. Cancellation MUST NOT be interpreted as rollback.
7. C's final-request evidence MUST bind the actual immutable post-transformation request and actual submit boundary where required. This evidence does not decide G Applied.
8. Stale Context or Memory references MUST NOT be reused after authoritative Forget or revocation invalidation.
9. Telemetry MUST minimize sensitive content and MUST NOT substitute for immutable audit, authorization, commit, or Applied evidence.
10. Where an authoritative result or measurement is unavailable, C MUST preserve that uncertainty. Use `NOT YET MEASURED` for an unmeasured result; do not describe it as passed or expected to pass.

## 8. Relationship to implementation and acceptance

This document defines responsibility and interface boundaries. It does not mandate a specific programming language, Agent framework, Provider SDK, process topology, repository layout, or deployment model.

Implementation choices remain subject to A's architecture decisions and the applicable pillar Owners' contracts. A C adapter may be implemented in the same process as another component or in a separate process, but that placement does not transfer the other component's authority to C.

A passing C-local test demonstrates only the tested C-local behavior and scope. It does not establish H authenticity, I authorization, D Forget enforcement, B domain correctness, Storage durability, or G Applied. Cross-pillar and end-to-end claims require the corresponding authoritative evidence.
