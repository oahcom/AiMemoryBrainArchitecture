# Agent Integration Decision Record

## 1. Purpose and authority

This document records decisions and decision candidates concerning C (Agent Integration). It is a decision register, not an architecture constitution, implementation specification, approval record, or substitute for the V3 canonical contract.

Each decision uses the following fields:

- **Decision:** the bounded proposition being recorded.
- **Status:** `PROPOSED`, `ACCEPTED`, or `DEFERRED`.
- **Decision Owner:** the role or pillar with authority to adjudicate the proposition.
- **Basis:** the existing source, constraint, or observed rationale.
- **Effective condition:** what must be true before the decision can be treated as operative.

`ACCEPTED` requires an attributable decision by the named Owner. A proposal in this file, a prior draft, a passing local test, a schema's existence, or an assistant-generated statement is not Owner approval. Where the available record does not establish Owner adjudication, the status MUST NOT be `ACCEPTED`.

## 2. Decision register

### DR-01 — Keep Agent Runtime outside Brain domain

- **Record ID:** TR1C-DR-001
- **Decision:** Agent Runtime is an execution client/integration participant, not the authority for canonical Memory, Brain domain semantics, or governed Context.
- **Status:** `PROPOSED`
- **Decision Owner:** A owns system architecture governance; C owns the Agent Integration boundary proposal. Relevant domain Owners retain their respective authorities.
- **Basis:** The earlier C decision record labels this boundary principle `DECIDED`, and the existing responsibility model places canonical Memory and governed Context under Brain-owned authorities. That historical label is not, by itself, evidence of an attributable Owner approval.
- **Effective condition:** A and C must confirm the system-boundary placement, and the relevant domain Owners must confirm that the proposal does not transfer their authority to C or an Agent Runtime.
- **Consequence if accepted:** Agent frameworks remain replaceable clients/adapters. Brain-owned operations remain subject to Brain authorization, lifecycle, persistence, and evidence rules.

### DR-02 — Model-generated output remains untrusted candidate data

- **Record ID:** TR1C-DR-002
- **Decision:** Generation or Provider response alone MUST NOT promote content to verified truth, a Verified Claim, or Canonical Memory. Provenance, validation, domain classification, authorization, and lifecycle controls remain separate requirements.
- **Status:** `PROPOSED`
- **Decision Owner:** B owns domain meaning and epistemic classification; C owns the integration-side handling of generated output and its evidence. H retains its authority over inference-artifact authenticity and applicable protocol evidence.
- **Basis:** The earlier C decision record identifies this as a decided boundary principle, while the V3 contract separates generation, response receipt, validation, and canonical operations. The available record does not establish a new attributable B/C Owner approval for this entry.
- **Effective condition:** B must confirm the domain and epistemic distinctions; C must preserve those distinctions in integration behavior; H's relevant authenticity and delivery semantics must be applied without treating them as domain-truth approval.
- **Consequence if accepted:** C may transport, correlate, and submit candidate output with provenance. C may not declare the output true or canonical.

### DR-03 — Preserve Provider Handoff outcome distinctions

- **Record ID:** TR1C-DR-003
- **Decision:** Retain the historical C Provider Handoff outcome distinctions as a C-owned candidate model: `HANDOFF_ACCEPTED`, `HANDOFF_REJECTED`, `NOT_INVOKED`, `UNKNOWN`, and `IN_DOUBT`. Do not collapse ambiguous or materially different outcomes into generic success/failure.
- **Status:** `PROPOSED`
- **Decision Owner:** C owns the integration outcome model. H owns the applicable protocol and acknowledgement semantics; I owns trust and authorization evidence; A owns system-level integration acceptance.
- **Basis:** Historical C Phase 3.8.4 records these five outcomes. Their exact cross-owner mapping and adoption are not established as frozen by that historical record.
- **Effective condition:** C, H, and I must reconcile the exact version, definitions, evidence requirements, and trust assumptions. A must confirm system-level compatibility before the model is treated as an accepted cross-system contract.
- **Consequence if accepted:** Timeout, lost acknowledgement, or an ambiguous transport result MUST NOT be interpreted as proof that invocation did not occur. Recovery must reconcile the same Attempt and applicable idempotency scope.

### DR-04 — Use explicit Provider capabilities and adapter boundaries

- **Record ID:** TR1C-DR-004
- **Decision:** The candidate integration shape is a narrow normalized C-owned port, Provider-specific adapters, and explicit capability declarations. A normalized interface MUST NOT conceal provider-specific differences or claim unsupported compatibility.
- **Status:** `PROPOSED`
- **Decision Owner:** C owns the integration design. A owns architecture-level topology and integration acceptance. Provider-specific facts must be supported by the relevant Provider evidence.
- **Basis:** The earlier C decision record lists a capability registry plus native extensions as a candidate, not an accepted implementation decision.
- **Effective condition:** A representative prototype and conformance evidence must demonstrate that the abstraction preserves required Provider distinctions. C Owner acceptance and any required A architecture approval must be recorded.
- **Consequence if accepted:** Provider adapters may expose native extensions while the shared port remains deliberately narrow. Capability claims must be explicit and evidence-backed.

### DR-05 — Keep the integration layer modular before adopting distributed services

- **Record ID:** TR1C-DR-005
- **Decision:** A modular logical integration layer within a local-first deployment is a candidate topology. An optional isolated inference process may be evaluated separately. This record does not approve a distributed-services architecture.
- **Status:** `DEFERRED`
- **Decision Owner:** A owns system topology and deployment decisions; C contributes integration requirements and evidence.
- **Basis:** The earlier C decision record explicitly leaves A topology unapproved. A research preference is not an architecture decision.
- **Effective condition:** A must decide the deployment topology after considering transaction boundaries, operational constraints, isolation needs, and evidence from representative implementation work.
- **Consequence if accepted by A:** C may implement within the approved module/process boundaries. C cannot independently turn this proposal into an approved deployment topology.

### DR-06 — Use trace context for correlation, not audit authority

- **Record ID:** TR1C-DR-006
- **Decision:** W3C trace context may be used for causal observability and correlation. Trace context and telemetry MUST NOT be treated as authorization evidence, immutable audit proof, or proof of a canonical operation.
- **Status:** `PROPOSED`
- **Decision Owner:** C owns integration telemetry requirements; I owns security audit, authorization evidence, and applicable privacy governance.
- **Basis:** The earlier C decision record identifies this as a candidate. The V3 authority split assigns authorization and trust evidence to I, not to trace identifiers or C telemetry.
- **Effective condition:** I must approve the applicable privacy, redaction, sampling, retention, and audit-boundary requirements; C must implement correlation without elevating telemetry to authority.
- **Consequence if accepted:** Trace identifiers can connect observations across components but cannot substitute for signed, authorized, immutable, or domain-specific evidence.

### DR-07 — Keep Agent, Model, Provider, Tool, Session, and Principal distinct

- **Record ID:** TR1C-DR-007
- **Decision:** These terms identify different actors, resources, or scopes and MUST NOT be substituted for one another. An Agent label or payload identifier MUST NOT establish an authenticated Principal or delegated authority.
- **Status:** `PROPOSED`
- **Decision Owner:** B owns typed domain meaning; I owns authentication, Principal resolution, delegation, and authorization; C owns integration-side preservation of the distinctions.
- **Basis:** The existing boundary document and V3 contract require these concepts to remain distinct. B's typed references and I's identity policy remain authoritative.
- **Effective condition:** B must confirm the relevant typed references and cardinalities; I must confirm Principal, delegation, and scope-resolution rules; C must preserve those distinctions at integration boundaries.
- **Consequence if accepted:** C may carry authenticated identity context and typed references, but cannot manufacture identity or authority from Agent-supplied claims.

### DR-08 — No decision record entry substitutes for V3 or Owner approval

- **Record ID:** TR1C-DR-008
- **Decision:** This register records C-related decisions and their status. It does not amend, supersede, or independently interpret conflicting V3 canonical requirements. A conflict is resolved by the relevant canonical authority and governance process, not by this document.
- **Status:** `PROPOSED`
- **Decision Owner:** The Owner of the affected V3 authority governs the substantive matter; A governs architecture-level reconciliation; C maintains this decision register.
- **Basis:** TECH-REALITY-001-C is research and a C-owned integration requirement proposal. The canonical contract states that C-owned proposals do not freeze other Owners' schemas, fields, trust profiles, or acceptance states.
- **Effective condition:** Any change to a canonical requirement must be made through the applicable Owner-controlled decision and versioning process. This register may then reference that decision without replacing it.
- **Consequence if accepted:** C research remains subordinate to V3 authority boundaries. A decision entry is not a waiver, approval, implementation result, or canonical contract revision.

## 3. Unresolved matters

The following matters remain unresolved unless and until the relevant Owner records an attributable decision:

1. Exact C/H Provider Outcome and wire-envelope mapping, including the applicable acknowledgement and authenticity evidence.
2. C/I trust registration, cryptographic profile, and authorization evidence requirements.
3. B confirmation of Agent, Principal, Session, and Scope typed references and cardinalities.
4. I approval of Tool permissions, delegated authority, tenant isolation, and privacy policy.
5. D confirmation of lifecycle and Forget enforcement at every applicable Brain operation.
6. Storage confirmation of durable Canonical Commit and visibility semantics.
7. G confirmation of the exact Applied predicate and its authoritative evidence.
8. A decision on deployment topology and the accountable system integration boundary.
9. Provider API/SDK version and license pins, based on current source evidence.
10. Runtime repository and accountable engineering ownership.

An unresolved item MUST NOT be represented as accepted merely because a proposal, schema, test plan, or implementation candidate exists. Where no measured result is available, use `NOT YET MEASURED`.

## 4. Relationship to the V3 canonical contract

The V3 canonical contract remains authoritative for the relevant domain and cross-pillar requirements. This decision record is limited to C's decision history and proposals.

C may define integration requirements for Agent execution, inference Request/Attempt handling, Provider handoff observations, Tool integration evidence, and telemetry correlation. C cannot use this register to take over H inference-artifact authenticity, B domain meaning, I authorization, D lifecycle/Forget, Storage commit/visibility, or G Applied authority.

Where this file and V3 appear inconsistent:

1. Do not resolve the conflict by silently changing the V3 meaning.
2. Identify the affected authority and the exact conflicting requirement.
3. Obtain the relevant Owner decision through the applicable governance process.
4. Update this register only after the authoritative decision is identifiable.
5. Preserve the distinction between a proposal, an Owner decision, implementation evidence, and operational acceptance.

**Decision record ≠ approval evidence.** The existence of this file, a `DR-nn` entry, or a status label does not itself prove that an Owner approved the decision.
