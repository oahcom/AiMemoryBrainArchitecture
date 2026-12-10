---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "ce6b07e3e312ca97783060b6d2eb1e85402eb269f292f9a714f6e0da23531a25"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Owner-authorized classification direction for AID-2026-11-26-GOV-DOC-01; this is not a formal approval record. Pre-metadata content blob: 1b70c270cb0107219e71bbdb47cd95da51907bfe. Phase 1 semantic freeze does not authorize runtime implementation or deployment. Approval remains Draft; evidence verification remains Unverified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Phase 1 domain model freeze"
    canonical_scope_id: domain-model/phase-1-domain-model-freeze
    canonical_scope_keywords:
      - phase-1
      - domain-freeze
      - domain-semantics
      - implementation-binding
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/phase-1-domain-model-freeze.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/phase-1-domain-model-freeze.md"
---
# Phase 1 Domain Model Freeze

**Status:** Draft (aligned with frontmatter `decision_status: Draft`; Phase 1 implementation scope semantically converged, formal Owner approval pending; global unresolved decisions remain OPEN/CANDIDATE/TO_VALIDATE).  
**Document:** DOMAIN-MODEL-001 Phase 1 implementation freeze  
**Owner:** Memory Domain Model (MB-01)

## 1. Freeze boundary

Phase 1 freezes only the minimum domain semantics required for:

`Event -> Memory -> MemoryVersion -> Claim -> ScopeRef -> Provenance reference -> Queryable canonical state`.

This document does not freeze ID-generation algorithms, BMCP wire format, SQLite DDL, vector/graph indexes, LLM/embedding providers, physical Forget semantics, permission-policy language, or distributed deployment.

## 2. Canonical objects

The canonical source defines seven Phase 1 object sections (2.1–2.7). This mirror restores those sections and their object names. Sections 2.8–2.9 below are explanatory groupings of additional Evidence, Provenance, Scope, Actor, and Temporal references mentioned by this guide; they do not add objects to or expand the canonical Phase 1 freeze. The canonical source remains authoritative.

Phase 1 uses Event, Memory, MemoryVersion, Claim, ClaimRevision, Fact, FactRevision, Entity, Relation, Evidence, Provenance, MemorySource, MemoryContext, ContextEntry, ScopeRef, ActorRef, and TemporalRef.

Claim represents proposition identity and immutable ClaimRevision history.

Fact is an independent governed Attestation object referencing exact ClaimRevision values.

Fact is not equivalent to objective truth, Confidence, or Verified Claim status.

The convergence decision supersedes conflicting semantic descriptions in earlier Phase 1 documentation.

This is a semantic direction decision only. It does not approve physical Schema, DDL, public API, wire contract, production security material, or implementation conformance.

### 2.1 OpaqueId

All domain identifiers are opaque: they carry no business semantics, are not derived from display names, and are not reused during their defined lifecycle. Their serialization form is provisionally a string. The concrete generation algorithm remains CANDIDATE. Phase 1 does not permit business meaning to be inferred from an identifier's lexical order, prefix, or string contents.

### 2.2 ScopeRef

`ScopeRef` identifies the namespace and applicability of an object.

| Field | Constraint |
|---|---|
| `scope_id` | Required; an `OpaqueId` |
| `scope_kind` | Required; a controlled enumeration |
| `namespace_key` | Required; not derived from a display name |

Phase 1 supports these scope kinds: `user`, `project`, `agent`, `agent_instance`, `task`, `session`, `environment`, and `system`.

**DECIDED:** Scope and Permission are separate. The Domain Model expresses scope ownership/applicability and does not embed permission or grants in Memory data structures.

### 2.3 Event

Event records a captured or received occurrence, observation, report, transition, or governed input. It is not proof that the represented content is true. Event acceptance does not equal Memory truth.

### 2.4 Memory

Memory is a stable addressable retained-knowledge asset. Memory identity remains stable across versions. Lifecycle is independent from Claim epistemic status. ContextEntry does not own Memory and Context Remove is not Forget.

### 2.5 MemoryVersion

MemoryVersion is an immutable semantic snapshot. Updates create successor versions. The current-version pointer and new canonical version commit must share the canonical transaction boundary. Concurrent updates require an expected current/parent version; stale writes return conflict.

### 2.6 Claim

Claim is the canonical proposition. Epistemic states are Observed, Reported, Inferred, Verified, Disputed, and Retracted. Confidence is not truth. Conflicts and retractions preserve history and evidence.

**Identity boundary:** Proposition identity uses a stable ClaimRef across Memory versions; immutable assertion states use exact ClaimRevisionRef values under DOMAIN-MODEL-001 §2.4. This semantic classification is DECIDED FOR CONVERGENCE. ID-generation algorithms remain CANDIDATE and are not frozen here.

### 2.7 ProvenanceRef

Phase 1 does not redefine the complete Provenance DAG. MemoryVersion stores immutable provenance references.

Each derived MemoryVersion must:

- reference at least one valid source/provenance; or
- explicitly record why provenance is unavailable;
- never fabricate a missing source;
- never treat model/method identity as proof of truth.

The complete Provenance graph is deferred to later Compiler / Governance work.

### 2.8 Evidence and Provenance concepts

Evidence supports, refutes, or qualifies a Claim. Provenance records origin and derivation lineage. Missing source material is represented as unavailable rather than fabricated. Model or method identity is not proof of truth.

### 2.9 Scope / Actor / Temporal references

Scope identifies the namespace/applicability of an object and is distinct from Permission. Actor identifies the principal responsible for an operation/source and is not a permission grant. TemporalRef preserves event/recorded/valid-time distinctions; unknown time is not timeless.

## 3. Required invariants

1. Event and Memory are distinct concepts.
2. Memory identity is stable across versions.
3. MemoryVersion is immutable.
4. Version numbers are monotonic and stale writes cannot overwrite newer versions.
5. Scope is explicit and not inferred from display names.
6. Different scopes are not implicitly merged.
7. Permission is not derived from ScopeRef.
8. Planned/predicted/attempted states do not automatically become completed outcomes.
9. Claim epistemic status and Memory lifecycle are independent.
10. Missing provenance is explicit, never fabricated.
11. Context operations do not directly mutate Canonical Memory.
12. Domain validation is deterministic and has no LLM/network/storage dependency.

## 4. Scope isolation

Canonical reads/writes carry resolved Scope. Different scopes are not implicitly visible. Ambiguous or missing scope for scoped objects is rejected. Cross-scope references require explicit sharing authorization.

Same Scope is not a Permission grant; Governance remains authoritative for authorization.

## 5. Domain API boundary

The future domain crate provides pure domain types and validation, including Event, Memory, MemoryVersion, Claim, ScopeRef and ProvenanceRef plus deterministic validation and version/scope compatibility checks. It does not directly operate Storage, HTTP, LLMs, or external frameworks.

## 6. Acceptance criteria

DM-01 Object separation; DM-02 Version immutability; DM-03 Version concurrency; DM-04 Claim semantics; DM-05 Scope isolation; DM-06 Provenance; DM-07 Outcome boundary; DM-08 Deterministic validation; DM-09 Dependency boundary; DM-10 Open-decision hygiene.

## 7. Decision status

**DECIDED for Phase 1:** Event/Memory/MemoryVersion/Claim boundaries, stable Memory identity, immutable MemoryVersion, expected-parent version transition, Scope/Permission separation, Phase 1 scope isolation, Claim epistemic/lifecycle separation, and deterministic dependency-free domain validation.

**DECIDED FOR CONVERGENCE:** Stable ClaimRef proposition identity across Memory versions and the CI-01..CI-13 classification in DOMAIN-MODEL-001 §2.4.

**Unchanged:** ID generation CANDIDATE; Relation vocabulary OPEN; Evidence strength TO_VALIDATE; Scope algebra OPEN; Permission policy language OPEN; physical Forget semantics OPEN; Vector/Graph technology outside Phase 1.

## 8. Engineering handoff — deferred, not authorized

This section records a possible future engineering handoff. It is not a current implementation instruction or authorization.

- `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE` is controlling (see Issues #7 and #1197).
- Phase 1 DECIDED means only that the domain semantics listed here are frozen as an architecture baseline. It does not authorize creating or extending a Rust workspace/crate now, nor Brain runtime, storage integration, production implementation, or deployment.
- The bounded Phase 1 Rust types/tests already present in the repository are historical work (see the bounded work recorded in Issue #200); they do not authorize new or expanded work.
- A future engineering phase may reassess a Cargo workspace, `crates/memory-domain`, Rust types, and DM-01..DM-10 tests. Work may start only after engineering-entry prerequisites are met and a separate explicit Owner implementation authorization is recorded.
- This Freeze does not freeze crate, process, service, or deployment boundaries, and does not authorize Storage, SQLite, Vector DB, or model integration.

> This English document is the normative bilingual counterpart of `02-domain-model/phase-1-domain-model-freeze.md`.

## 2.8 Fact, Claim, Evidence and Phase 1 Provenance closure (Bug-03)

This normative section clarifies §§2.6–2.7 and adopts Option A+I1. A Claim is an attributed proposition under evaluation; a Fact is a separately governed, accepted domain attestation. A Claim, including a verified or high-confidence Claim, MUST NOT be stored, exposed, or projected as a Fact without explicit authorized admission. Admission requires a Resolution with outcome ACCEPTED, exact ClaimRevisionRef, stable target FactRef, pre-commit expected_revision, resolved Scope, authorized Attestor, rationale, supporting EvidenceLink references, and AuthorizationDecisionRef. The immutable FactRevision retains source ClaimRevision and decision. Repetition, ingestion, confidence, or Evidence presence alone never admits a Claim.
**A2-1 concurrent Resolution arbitration and authorized FactRevision creation (domain contract).** Concurrent Resolution attempts for the same exact `ClaimRevisionRef` and stable target `FactRef` MUST be serialized by the authoritative single-writer arbitration boundary. The request MUST carry the stable `FactRef` and the `expected_revision` of that Fact committed immediately before submission. The `expected_revision` is the pre-commit concurrency condition and MUST NOT be replaced by the identity of the newly generated `FactRevision`. A successful transaction MUST create a new immutable `FactRevision`; that generated identity is exclusively the successful result identity, not a pre-commit input or version condition. An `ACCEPTED` Resolution is necessary but not sufficient to authorize canonical FactRevision creation: the transition MUST independently validate a complete V3 Attestation, including the exact immutable Attestation Method identifier/version, applicable Scope, exact supporting EvidenceLink references, and an independently authorized Attestor. The I boundary MUST validate the Attestor's authorization and the exact `AuthorizationDecisionRef`; the D boundary MUST validate and persist that authorization reference without creating, inferring, or granting authorization. Missing, invalid, expired, or unverifiable Attestation or authorization MUST result in rejection and MUST NOT create a FactRevision. Authorization of the `ACCEPTED` Resolution, validation of the Attestation and authorization references, and creation of the new target `FactRevision` MUST commit atomically as one domain transition; either all become canonical or none does. A stale `expected_revision`, a decision based on a stale target revision, or a later competing write MUST receive a stale-write rejection and produce an auditable conflict outcome; it MUST NOT silently overwrite or replace the Resolution that won arbitration.

**Canonical digest input set (A2-1; identical across all three language versions):** The decision digest MUST cover exactly these canonical inputs: the exact `ClaimRevisionRef`; stable target `FactRef`; pre-commit `expected_revision`; `outcome`; Attestor identity; exact immutable Attestation Method identifier/version; exact `AuthorizationDecisionRef`; applicable `Scope`; `rationale`; and all supporting `EvidenceLink` refs. Together these fields identify the complete submitted decision intent, its authorization, evidence, and applicability. The newly generated `FactRevision` is exclusively the successful result identity and MUST NOT be included as a substitute for the pre-commit `expected_revision` or treated as a pre-commit concurrency condition. Missing, ambiguous, or mismatched input fields MUST cause admission rejection. An exact replay of the same request identity and canonical digest MUST return the original Resolution/FactRevision outcome without repeating the mutation. Reuse of the same idempotency key with a different digest MUST be rejected as a conflicting-digest conflict and recorded for audit. This is a domain-level atomicity, authorization, and arbitration contract; it does not prescribe a storage engine or implementation language.

Evidence (source-level) owns evidence_id, source identity/reference, kind, payload/locator, acquisition/recording times, integrity digest, collector, Scope, and source availability/revocation state. EvidenceLink (association-level) owns unique evidence_link_id, exact evidence_ref, exact target revision, supporting/contradicting/contextual role, optional assessment reference, creation time, active/retracted/invalidated lifecycle, and termination reason/time. Provenance (causal lineage) owns provenance_id, target_ref, direct source edges, derivation kind, method/version, derived time, input digests, parent Provenance references, and unavailable_reason when incomplete. Their identities, fields, and lifecycles MUST NOT be mixed.

Phase 1 freezes bounded direct causality: each Provenance declares target and direct inputs; self-parent and self-source edges are forbidden; declared Phase 1 lineage MUST be acyclic. The former DAG-versus-bounded-cycles OPEN item is CLOSED. Cycles, unresolved targets, or out-of-boundary causal edges fail closed. Full graph persistence and traversal are deferred to Phase 2; no Phase 1 graph database is required.

Deterministic Evidence withdrawal state transitions (Phase 1; exhaustive): (1) On Evidence withdrawal, every effective EvidenceLink referencing that Evidence transitions to `INVALIDATED`. The original Evidence record is not mutated by link invalidation; withdrawal is recorded in source-availability metadata. (2) If a Fact has zero remaining independent, effective supporting EvidenceLinks after rule (1) (contradicting and contextual EvidenceLinks do not count as support), it immediately leaves valid-Fact visibility and transitions to `UNSUPPORTED`; it MUST NOT be exposed as a valid Fact. Only a separate, explicit governance withdrawal/invalidation decision may transition `UNSUPPORTED` to terminal `INVALIDATED`. (3) If a Fact retains at least one other independent, effective supporting EvidenceLink (contradicting and contextual EvidenceLinks do not count as support), preserve all remaining effective links and Fact history, deterministically set `REASSESSMENT_REQUIRED`, and trigger reassessment; invalidated links MUST NOT be exposed during reassessment. (4) If target identity is missing/illegal, a self-reference exists, or propagation crosses the Phase 1 direct-causality boundary/introduces a cycle, deterministically execute `FAIL_CLOSED`: reject publication, record the conflict, and commit zero partial writes. The source-side Evidence withdrawal (including source-side fail-closed protection marker, durable propagation intent, and source-side idempotency record) MUST commit first as an independent atomic transaction and MUST NOT enlist downstream EvidenceLink, Fact, or Claim aggregates; downstream propagation MUST execute in separate, independent, idempotent, all-or-nothing durable transactions per affected Fact aggregate (covering that Fact's EvidenceLink invalidations, aggregate state/revision, visibility/fencing, and per-aggregate audit/idempotency record), aligned with the superseding source-first contract in `02-domain-model/core-entities.md` §8; concurrent reads MUST honor the latest committed Evidence withdrawal and source-side fail-closed protection. These four state names are normative outputs and MUST NOT be replaced by vague unsupported, review, invalidated, or fail-closed descriptions. For A2-4, an independent, effective supporting EvidenceLink MUST be in `ACTIVE` state with role `supporting` and reference an effective source-level Evidence whose `availability_state` is `ACTIVE`. Independence is source-level and pairwise: qualifying links count as independent support only when they reference distinct `evidence_id` values and distinct `source_identity` values; multiple links to the same Evidence, or to Evidence records sharing one `source_identity` (including duplicate or derived copies), MUST NOT count as independent of one another.
**Fact aggregate lifecycle, withdrawal protection, and concurrency arbitration (Phase 1 normative contract).** Fact lifecycle state belongs exclusively to the mutable Fact aggregate and MUST be exactly one of `ACTIVE`, `UNSUPPORTED`, `REASSESSMENT_REQUIRED`, or `INVALIDATED`. The aggregate MUST separately persist a monotonically increasing `aggregate_revision` and `current_fact_revision_ref`; FactRevision records remain immutable. Every aggregate mutation MUST advance `aggregate_revision`. CAS `expected_revision` MUST correspond to `aggregate_revision`; FactRevisionRef MUST NOT be used as a CAS token. Visibility MUST derive exclusively from the aggregate and carry a fencing generation. Readers and projections MUST fail closed if they cannot validate the current aggregate revision and fencing generation. Committing a source withdrawal MUST immediately activate a protection marker for every potentially affected Fact. Protection MUST NOT be released until the complete latest withdrawal set has been recomputed and EvidenceLink invalidations, aggregate state, and visibility have been committed atomically per affected Fact aggregate. New support MUST NOT automatically restore `UNSUPPORTED` to `ACTIVE`; it MUST first enter `REASSESSMENT_REQUIRED`, followed by completed reassessment, independent authorization, V3 Attestation, and a successful aggregate CAS before restoration to `ACTIVE`.
**A2-4 independence floor; cumulative application of §6.** The distinct-`evidence_id` AND distinct-`source_identity` test above is a necessary minimum condition only. It is cumulative with, and MUST NOT replace or relax, the existing §6 Evidence Strength, source-version, and Provenance-ancestry independence rules. Evidence sharing a source-version identity or a common Provenance ancestor MUST NOT be counted as independent support, even when both A2-4 identifiers differ. If source identity, source-version identity, or Provenance ancestry cannot be verified, independence MUST remain `UNKNOWN`; it MUST NOT be inferred or promoted to independent support.

**CandidateEnvelope first-time candidate-domain-content admission hard-rejection requirements (Phase 1; six exhaustive conditions).** These conditions apply exclusively when a new Fact, Claim, or Evidence candidate is first admitted into the canonical store. CandidateEnvelope MUST hard-reject that admission if any of the following conditions holds:
1. Source identity is missing, invalid, or unverifiable. A locator, URL, evidence_id, or other record identity MUST NOT substitute for source identity.
2. A valid Evidence or EvidenceLink binding is missing, or the EvidenceLink does not bind the exact target and immutable target revision. Missing bindings MUST NOT be inferred or fabricated.
3. **Fact candidates only:** Claim-to-Fact admission is bypassed by declaring a Claim or an unadmitted assertion to be an accepted Fact. An explicitly authorized Resolution bound to the exact ClaimRevisionRef, FactRef, and relevant evidence MUST have outcome `ACCEPTED`. An ACCEPTED Resolution alone is necessary but insufficient for Fact admission.
4. **Fact candidates only:** The independent V3 Attestation is missing, invalid, expired, stale, unverifiable, or unauthorized. Any such failure MUST cause hard rejection even when the Resolution is `ACCEPTED`. The Attestation MUST independently validate its exact Method identifier/version, applicable Scope, Attestor authorization, and supporting EvidenceLink references. Its exact `AuthorizationDecisionRef` MUST be independently verifiable. Missing, invalid, unverifiable, or mismatched authorization MUST cause rejection; authority MUST NOT be inferred, manufactured, or inherited.
5. The domain Schema version is invalid, unsupported, unparseable, or undeclared. Default-version substitution, implicit version conversion, and guessed compatibility MUST NOT bypass validation.
6. A required field is missing, a field type is invalid, a reference is absent or mismatched, an integrity check fails, or field/dependency completeness cannot be established.

**Candidate-type admission differentiation (normative).** All candidate types MUST pass the common CandidateEnvelope gates applicable to their type: declared/supported schema, required fields and types, source and provenance identity/integrity verification, exact references and bindings required for that type, completeness, and applicable admission-policy authorization. (1) **Fact candidate:** MUST satisfy all six hard-rejection conditions above; the explicitly authorized `ACCEPTED` Resolution bound to the exact ClaimRevisionRef and FactRef AND the independent V3 Attestation (including exact Method identifier/version, Scope, authorized Attestor, supporting EvidenceLink refs, and independently verifiable AuthorizationDecisionRef) are both mandatory specifically for Fact admission. (2) **Claim candidate:** is admitted as an unverified proposition; MUST satisfy the common schema, identity, provenance, integrity, completeness, and policy gates, but MUST NOT be required to have a Fact-specific `ACCEPTED` Resolution or V3 Attestation. (3) **Evidence candidate:** is admitted as a source-level object; MUST satisfy source-identity, source-integrity, schema, completeness, and policy admission gates, but MUST NOT be required to have a Fact-specific `ACCEPTED` Resolution or V3 Attestation.

The six conditions and CandidateEnvelope admission boundary apply exclusively to first-time candidate-domain-content admission (the first insertion of a new Fact, Claim, or Evidence candidate into the canonical store). They MUST NOT govern lifecycle transitions of previously admitted canonical content, Evidence withdrawal, EvidenceLink invalidation propagation, Fact support reassessment or recovery, visibility restoration, historical replay, migration, or recovery. Those operations MUST follow their respective independent operation-specific authorization, validation, CAS/fencing, idempotency, atomicity, and provenance/integrity invariants. Replaying or migrating previously admitted records MUST NOT reclassify them as new candidate admissions merely because replay or migration occurs. Only newly introduced candidate-domain content MUST independently satisfy the applicable first-time admission requirements.

For first-time candidate-domain-content admission only, admission validation, independent V3 Attestation verification, Attestor authorization and independent `AuthorizationDecisionRef` verification, idempotency identity/digest conflict checks, and canonical persistence MUST execute as one atomic transaction. All required records MUST commit together only after every validation succeeds; otherwise the entire operation MUST be rejected without partial canonical records, partial FactRevisions, dangling bindings, or prematurely visible results. Rejection MUST be atomic and idempotent. The same idempotency identity and canonical digest returns the original outcome; reuse of that identity with a different digest MUST be rejected as an auditable conflict.
