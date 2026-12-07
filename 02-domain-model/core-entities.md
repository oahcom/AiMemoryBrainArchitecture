---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "8ce2d93b80cc44d6b21de8692193cd935e91e06c40ada50c6d26a238ccba9ec9"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a normative root that carried no front-matter: records domain, role and the status the document states in its own body (Status: DECIDED semantics unless marked otherwise). The Phase 3.6 / 3.8.18 / 3.8 constraint sections that issue #1988 (squash 8492044f7) delivered into the two mirrors only are backfilled here from the English mirror, so this file is the normative source for those sections and the mirrors are its translations. Pre-metadata content blob: 06a914699813e36d8bfd69e96c46debb3c3e0cf3."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Canonical
    canonical_scope: "Domain model core entities: object schemas, field constraints, and the consolidated Phase 3.6 / 3.8 domain constraints"
    canonical_scope_id: "domain-model/core-entities"
    canonical_scope_keywords:
      - core-entities
      - domain-model
      - entity-schema
      - phase3-domain-constraints
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/02-domain-model/core-entities.md"
    zh-CN: "docs/zh-CN/02-domain-model/core-entities.md"
---
# Core Domain Entities
**Status:** DECIDED semantics unless marked otherwise.  
**Owner:** Memory Domain Model (MB-01).  
**Purpose:** Logical schema and field constraints, not database DDL or wire-format specification.
## 1. Schema conventions
IDs are opaque and non-semantic. **CANDIDATE:** UUIDv7 or another sortable opaque identifier; algorithm is not normative. Timestamps are UTC instants with source precision/timezone retained when relevant. Intervals default to half-open [start, end). Required means required for a valid persisted object. Unknown is explicit; it is not fabricated. Canonical versions are immutable. Enum evolution requires schema/version compatibility.

## 2. Event

An Event is a captured occurrence, observation, report, or state transition.

| Field | Type / nullable | Meaning and constraint |
|---|---|---|
| event_id | OpaqueId, required | Stable unique identity |
| event_kind | String/enum, required | Versioned event vocabulary |
| source_type | Enum, required | user, agent, environment_adapter, external_system, document, system |
| source_id | OpaqueId/String, required | Origin identity; not an auth credential |
| payload_ref | ContentRef, required | Retained payload or declared external source |
| event_time | TimeValue, nullable | When occurrence happened; null if unknown |
| recorded_at | Instant, required | Durable acceptance time, immutable |
| scope_refs | ScopeRef[], required | Resolved scopes |
| environment_scope_id | OpaqueId, nullable | Required if environment-dependent |
| idempotency_key | String, conditionally required | Retryable ingress uniqueness within source/operation |
| classification | Enum, required | observed, reported, planned, predicted, attempted, outcome, administrative, unknown |
| schema_version | String, required | Envelope version |
| retention_class | String, required | Governance policy selector |
| integrity_digest | String, nullable | Payload integrity reference |

Acceptance does not verify truth. Planned/predicted are not outcomes. Same idempotency key with different payload digest is a conflict.

## 3. Memory

| Field | Type / nullable | Meaning and constraint |
|---|---|---|
| memory_id | OpaqueId, required | Stable across versions; never reused |
| memory_kind | String/enum, required | preference, episodic, procedural-description, semantic, environment-state, etc. |
| label | String, nullable | Display label, not identity |
| scope_refs | ScopeRef[], required | Ownership/applicability boundary |
| primary_environment_scope_id | OpaqueId, nullable | Explicit environment anchor where relevant |
| current_version_id | OpaqueId, required after first commit | Current immutable version |
| lifecycle_state | Enum, required | Candidate, Consolidated, Active, Superseded, Archived, Forgotten |
| created_at / updated_at | Instant, required | Canonical creation/current pointer update |
| retention_class | String, required | Retention policy |
| sensitivity | Enum, required | public-within-scope, internal, sensitive, restricted |
| supersedes_memory_id | OpaqueId, nullable | Explicit predecessor |
| forget_operation_id | OpaqueId, nullable | Governance workflow reference |

A Memory may contain multiple Claims. Empty Claim sets require a declared non-propositional memory kind. Lifecycle is not truth status.

## 4. Memory Version

| Field | Type / nullable | Meaning and constraint |
|---|---|---|
| memory_version_id | OpaqueId, required | Immutable version identity |
| memory_id | OpaqueId, required | Parent Memory |
| version_number | PositiveInteger, required | Monotonic per Memory; never reused |
| parent_version_id | OpaqueId, nullable | Null only for initial version |
| created_at | Instant, required | Commit time |
| author_kind / author_ref | Enum + ActorRef, required | compiler, lifecycle_manager, authorized_user, governance, migration |
| change_reason | Enum/string, required | extraction, consolidation, correction, verification, retraction, migration |
| claims | ClaimSnapshot[], required | Immutable claim set |
| entity_refs / relation_refs | OpaqueId[], required | Explicit typed references |
| provenance_refs | OpaqueId[], required | Lineage or explicit unavailable reason |
| content_digest | String, required | Canonical semantic content digest |
| schema_version | String, required | Domain schema version |

No in-place edit. Current pointer advancement and version commit are atomic. Competing writes use expected parent/current version.

## 5. Claim

A Claim is the canonical proposition identity.

A Claim uses a stable ClaimRef and has immutable ClaimRevision records.

A ClaimRevision identifies one exact assertion state and preserves its parent, proposition, epistemic status, valid time, Evidence references, Provenance references and Scope.

Claim identity classification follows DOMAIN-MODEL-001 §2.4.

## 5A. Fact and FactRevision

Fact is an independent governed Attestation object.

FactRevision is immutable and references exact ClaimRevisionRef, Evidence, Provenance, Scope, Attestor, Method/Version and I AuthorizationDecisionRef values.

FactRevision binds one or more exact immutable `ClaimRevisionRef` values; the V3 relationship is `FactRevision -> ClaimRevision 1:N`.

A Fact is not a Verified Claim alias or an objective-truth flag.

This logical entity definition does not approve DDL or physical Schema.
## 6. Entity

| Field | Type / nullable | Meaning and constraint |
|---|---|---|
| entity_id | OpaqueId, required | Stable, never reused |
| entity_type | String/enum, required | person, organization, project, agent, device, place, artifact, environment, concept |
| canonical_label | String, required | Preferred display label |
| aliases | AliasRecord[], required | Time- and scope-qualified names |
| identity_status | Enum, required | provisional, resolved, merged, split, retired |
| scope_refs | ScopeRef[], required | Namespace |
| external_identifiers | ExternalId[], required | Namespaced identifiers; uniqueness is scoped |
| created_at | Instant, required | Creation time |
| current_version_id | OpaqueId, required | Current identity/profile version |
| merged_into_entity_id | OpaqueId, nullable | Required when merged |
| identity_evidence_refs | OpaqueId[], required | Resolution evidence or provisional reason |

**Normative Entity identity, conflict and lifecycle contract.** The unique external-identity key MUST be the four-tuple `(identity_namespace, scope_ref, normalized_external_key, normalization_profile_version)`. `entity_id` MUST be an immutable, never-reused surrogate key and MUST NOT be derived from any external identifier. The authoritative identity registry MUST normalize and classify the complete tuple; writers MUST NOT choose merge, isolation or coexistence outcomes. For the same four-tuple and equivalent profiles, differing profile/content records MUST NOT be automatically merged: both records and their evidence MUST be retained in an explicit `QUARANTINED`/`PENDING_CONFLICT` state with an auditable conflict record until an authorized merge decision. Different normalization-profile versions are incomparable: records MUST NOT be merged or overwritten, and the profile/mapping version MUST be recorded. Retired external identifiers MUST be re-evaluated against the same four-tuple conflict rule on reappearance and MUST NOT silently bind to a new Entity. Entity lifecycle MUST be an explicit state machine `active → merged | split | retired`; merge/split MUST atomically persist successor mappings and all migrated references in one transaction, with no partial migration. A single authoritative writer MUST arbitrate merge/split and commit by CAS; retries MUST be idempotent. Reuse of merged or retired `entity_id` is forbidden. If equivalence cannot be established or a conflict cannot be resolved, processing MUST fail closed and retain an audit record; guessing or writer-selected outcomes are forbidden.

## 7. Relation

| Field | Type / nullable | Meaning and constraint |
|---|---|---|
| relation_id | OpaqueId, required | Stable relation identity |
| relation_type | String, required | Controlled typed vocabulary |
| subject_ref / object_ref | TypedObjectRef, required | Typed endpoints |
| directionality | Enum, required | directed, symmetric, inverse-paired |
| qualifiers | TypedMap, required | Role, modality, environment, source |
| valid_time | TimeInterval, nullable | Asserted validity interval |
| epistemic_status | Enum, required | Epistemic vocabulary |
| evidence_refs | OpaqueId[], required | Support/refutation references |
| scope_refs | ScopeRef[], required | Applicability/visibility |
| lifecycle_state | Enum, required | proposed, active, superseded, retracted |
| created_at | Instant, required | Record creation |

Relation type declares allowed endpoint kinds, inverse/symmetry semantics, and uniqueness constraints. Co-occurrence is not a Relation.

**Normative Relation endpoint lifecycle and referential-integrity contract.** When either endpoint of an active Relation is merged or split, every affected active Relation MUST be transitioned to `superseded` in one atomic transaction and MUST record explicit successor references to the replacement Relation record(s) and the successor Entity endpoint(s), including an unambiguous endpoint-to-successor mapping. The old Relation MUST NOT remain `active`, and its endpoint MUST NOT be silently rewritten in place. A split MAY require multiple successor Relations; each successor and mapping MUST be explicit. When either endpoint is retired or logically deleted (excluding physical Forget), every affected active Relation MUST transition to `retracted` and record the reason and transition time; historical Relation records MUST remain retained and traceable and MUST NOT be physically deleted. All affected Relation transitions and successor records MUST be arbitrated by the authoritative single writer, committed using CAS, be idempotent on retry, and produce zero partial writes. If a successor, endpoint mapping, reason, or applicable boundary cannot be determined or validated, the operation MUST fail closed, leave authoritative Relation state unchanged, and retain an auditable failure record. These logical lifecycle rules are distinct from physical Forget/redaction; physical Forget is governed separately and MUST NOT be inferred from `retired`, `merged`, `split`, `superseded`, or `retracted`.


## 8. Evidence

| Field | Type / nullable | Meaning and constraint |
|---|---|---|
| evidence_id | OpaqueId, required | Stable identity |
| evidence_kind | Enum, required | source_span, user_statement, document, observation, tool_result, attestation, derived_excerpt |
| source_ref | TypedObjectRef, required | Event/document/external source; canonical reference to the originating source object, not a substitute for source identity or source-version identity |
| source_identity | CanonicalSourceIdentity, required when verifiable | Normalized identity of the originating source, independent of locator and Evidence record identity; UNKNOWN when it cannot be verified |
| source_version_identity | CanonicalSourceVersionIdentity, nullable | Normalized identity of the exact source version represented by this Evidence; UNKNOWN when it cannot be verified |
| locator | Locator, nullable | Message span, page, JSON path, time range, environment tick |
| excerpt_ref | ContentRef, nullable | Retained excerpt if permitted |
| observed_at | Instant, nullable | Observation time |
| recorded_at | Instant, required | Brain record time |
| collector_ref | ActorRef, required | Capturing actor/component |
| integrity_digest | String, nullable | Source integrity reference |
| source_reliability_ref | OpaqueId, nullable | Separate source assessment |
| scope_refs | ScopeRef[], required | Evidence access scope |

The Evidence record is source-level and MUST NOT own a target-specific evidential role. `supporting`, `contradicting`, and `contextual` are exclusively EvidenceLink-level roles because one Evidence record may have different roles against different targets. EvidenceLink.role is authoritative for support counting and withdrawal reassessment.

**Normative supersession of historical Evidence-role definitions:** Any earlier normative document, including `02-domain-model/domain-model-overview.md`, that assigns a target-specific `evidence_role` or equivalent evidential role to Evidence is hereby explicitly superseded by this contract. Evidence MUST NOT carry or own a target-specific role. That role belongs exclusively to an independently identified EvidenceLink and MUST be evaluated using the exact target revision referenced by that EvidenceLink. Any historical implementation field storing a role on Evidence is migration-only historical data. It MUST NOT participate in support counting, withdrawal reassessment, or Fact admission decisions. Migration MUST preserve the historical value as non-authoritative metadata where retention is required; it MUST NOT silently promote that value into an authoritative EvidenceLink role without an explicit, uniquely verifiable target mapping.
| availability_state | Enum, required | ACTIVE, RESTRICTED, EXPIRED, FORGOTTEN, EXTERNAL_UNAVAILABLE, RETRACTED |

Evidence is not a confidence score. A mutable URL alone is not guaranteed durable evidence. `source_ref` identifies the canonical source object; `source_identity` is its normalized source-level identity; `source_version_identity` identifies the exact version. These identities MUST be normalized independently and MUST NOT be inferred from `evidence_id`, locator, URL text, or one another. If either identity cannot be verified, it MUST remain `UNKNOWN` and MUST NOT qualify as independent support.

**Canonical source identity establishment contract (normative).** `CanonicalSourceIdentity` MUST be the immutable three-tuple `(identity_namespace, normalized_key, normalization_profile_version)`. The namespace and normalization-profile version MUST be explicitly recorded and immutable. A profile change MUST be registered as a new version and MUST NOT rewrite historical identities in place. The Evidence admission authority MUST determine canonical identity at admission time using the registered source registry and the registered normalization profile. The determination MUST be persisted as an immutable, auditable admission record; downstream readers MUST NOT independently infer or normalize source identity. Two identities are equal if and only if all three tuple components are equal. `CanonicalSourceVersionIdentity` MUST use a version key defined by the same normalization profile as its source identity. Comparisons across profile versions MUST explicitly declare and audit a mapping; otherwise the identities are incomparable and MUST NOT establish independence. Duplicate URLs, redirect chains, and alternative locators MUST resolve through explicit registered alias mappings to the same canonical identity; locator differences MUST NOT manufacture independent sources. Mirrors, reposts, and derived copies MUST default to the same canonical source, represented through alias mappings and derivation markers, unless an explicit source-registry record declares an independent source and records its justification. Independent-support calculations MUST use canonical identities, never locators. An unresolved canonical identity MUST remain `UNKNOWN`, MUST NOT count as independent support, and MUST cause Fact admission to remain pending or fail closed; a locator MUST NOT substitute for canonical identity. Subsequent identity or alias changes MUST append immutable audit records, preserve traceability of previous mappings, and MUST NOT rewrite historical Evidence identities. Any independence recomputation MUST explicitly declare the mapping version used.

**A2-4 deterministic handling of UNKNOWN support eligibility.** Any supporting EvidenceLink whose support relationship, source identity, source-version identity, or Provenance lineage cannot be verified MUST be treated as not constituting independent valid support. Its eligibility MUST remain `UNKNOWN`, not valid support. `UNKNOWN` MUST NOT be counted as effective or independent support and MUST NOT cause or allow a Fact to remain `ACTIVE`. If excluding all such unverifiable support leaves no independent, effective supporting EvidenceLink, the Fact aggregate MUST transition to `UNSUPPORTED`, and the Fact MUST become non-visible.

**A2-4 `REASSESSMENT_REQUIRED` read and disclosure contract.** A Fact whose authoritative aggregate `lifecycle_state` is `REASSESSMENT_REQUIRED` MUST NOT be disclosed externally as a valid Fact, MUST NOT be presented as an effective Fact, and MUST NOT be counted in any conclusion whose validity depends on that Fact being effective. Only explicitly authorized governance or reassessment participants MAY read the Fact and its restricted reassessment context, and only within their authorized Scope. Such participants MAY initiate or perform reassessment; ordinary consumers, projections, and downstream dependent conclusions MUST treat the Fact as non-visible and unavailable as effective support. The Fact MUST remain non-visible until reassessment has successfully completed, the required independent authorization and valid V3 Attestation have been verified, and the resulting aggregate transition has been successfully committed using CAS against the current `aggregate_revision`. Visibility MUST NOT be restored before that successful CAS commit. If reassessment remains incomplete or cannot be completed for an extended period, the aggregate MUST remain `REASSESSMENT_REQUIRED`, and the Fact MUST remain non-visible. It MUST NOT automatically, implicitly, or through timeout, fallback, replay, or recovery revert to `ACTIVE`. Restoration to `ACTIVE` is permitted only through the explicitly governed successful reassessment and aggregate CAS process.

`availability_state` is the source-level lifecycle and uses the canonical values `ACTIVE`, `RESTRICTED`, `EXPIRED`, `FORGOTTEN`, `EXTERNAL_UNAVAILABLE`, and `RETRACTED`. Compatibility mapping is `available` → `ACTIVE`, `restricted` → `RESTRICTED`, `expired` → `EXPIRED`, `forgotten` → `FORGOTTEN`, and `external_unavailable` → `EXTERNAL_UNAVAILABLE`. A source withdrawal MUST transition the Evidence to `RETRACTED`; this state is irreversible. `RESTRICTED`, `EXPIRED`, `FORGOTTEN`, `EXTERNAL_UNAVAILABLE`, and `RETRACTED` are not eligible source states for effective support. `EvidenceLink.lifecycle_state` is a separate association-level lifecycle with `ACTIVE`, `RETRACTED`, and `INVALIDATED`: source withdrawal transitions each referencing effective link from `ACTIVE` to `INVALIDATED`; an independently governed link retraction transitions it to `RETRACTED`. Link invalidation or retraction MUST NOT change source-level Evidence availability. An Evidence withdrawal is a source-level event: recording it updates only the Evidence record's availability and withdrawal metadata. EvidenceLink invalidation or retraction is association-level only and MUST NOT write back to, alter, or otherwise mutate the original Evidence record.

**Unified support-eligibility-loss trigger contract.** A `support-eligibility-loss` event occurs whenever Evidence `availability_state` changes to `RESTRICTED`, `EXPIRED`, `FORGOTTEN`, `EXTERNAL_UNAVAILABLE`, or `RETRACTED`; whenever an EvidenceLink is independently governed to `RETRACTED`; or whenever an EvidenceLink becomes `INVALIDATED`. Each event MUST trigger a complete recomputation of the entire support set of every potentially affected Fact using the latest committed Evidence availability, EvidenceLink lifecycle/role, and source/version/Provenance independence rules; a changed-link-only or delta calculation is insufficient. Until the recomputation commits, visibility of every potentially affected Fact MUST fail closed. If no independent, effective supporting EvidenceLink remains, the Fact aggregate MUST become `UNSUPPORTED`; if one or more remain, it MUST become `REASSESSMENT_REQUIRED`. Each affected Fact MUST be arbitrated by CAS with `expected_revision` against the current mutable aggregate `aggregate_revision`, never a FactRevisionRef. A stale concurrent attempt MUST publish no state or visibility result and MUST recompute the complete support set from the latest committed inputs before retrying. Duplicate and concurrent/replayed events MUST be idempotent. Applicable EvidenceLink lifecycle updates, Fact aggregate state/revision, and visibility/fencing updates MUST commit all-or-nothing, with zero partial writes; on failure, fail-closed protection and auditable pending recovery remain until a full recomputation and successful aggregate CAS commit. EvidenceLink retraction/invalidation MUST NOT mutate source Evidence availability.

**A2-4 withdrawal propagation atomicity, visibility, and recovery.** Once source-level Evidence withdrawal metadata is committed, the withdrawal fact is irreversible: downstream propagation failure MUST NOT roll the source Evidence back to `ACTIVE`, clear the withdrawal metadata, or otherwise reverse the source-level withdrawal. Each withdrawal propagation batch MUST be all-or-nothing. If any target is illegal, self-referential, or crosses the bounded causal boundary / introduces a cycle and triggers `FAIL_CLOSED`, no partial subset of EvidenceLink invalidations or Fact-state changes from that batch may be committed. While propagation is failed or incomplete, every Fact that may be affected by the withdrawn Evidence MUST be placed behind fail-closed visibility protection; it MUST NOT be exposed by relying on support relationships that may have become invalid. **Crash-safe withdrawal boundary and read-path protection:** The source-level withdrawal record is authoritative immediately upon its commit. Every read, query, cache, index, export, and projection path that may expose a Fact MUST independently validate the authoritative source-level withdrawal state for all Evidence supporting that Fact, in addition to validating aggregate revision and fencing generation. If any supporting Evidence has a committed withdrawal, or its current withdrawal state cannot be established, every potentially affected Fact MUST fail closed and MUST NOT be exposed until complete propagation and successful aggregate CAS have committed. This read-side check is mandatory even when visibility-protection markers are expected to exist; it closes the crash window between withdrawal commit and protection activation. Restart recovery MUST fence prior propagation workers and MUST recompute the affected Fact set and support state from the latest committed authoritative withdrawal records. Recovery MUST NOT trust, resume from, or rely on potentially incomplete protection markers or partially completed propagation calculations. Protection MUST remain active until full recomputation, EvidenceLink invalidation, aggregate CAS, and visibility update have completed successfully. The recovery fence MUST prevent an older worker or stale projection from clearing protection or publishing visibility after a newer withdrawal or recovery generation. The domain MUST record an auditable propagation-failure/conflict record and an explicit pending-recovery state. Recovery MUST be idempotent and recompute all affected EvidenceLinks and Fact support states from the latest committed source-level withdrawal state, rather than trusting or continuing a potentially partial prior calculation. Crash-injection verification MUST cover each of these five boundaries: (1) source withdrawal commit; (2) initial visibility-protection activation; (3) EvidenceLink invalidation; (4) Fact aggregate CAS; and (5) visibility update. At every injected crash point, restart MUST preserve fail-closed behavior, MUST recover from the latest committed withdrawal state, and MUST NOT expose any Fact that still depends on withdrawn support. Until the complete recomputation and its atomic commit succeed, no affected Fact may be re-exposed without renewed validation.

**Superseding source-first withdrawal and propagation contract (normative).** This contract supersedes any conflicting interpretation in this section or elsewhere that requires source withdrawal metadata and all downstream Fact/Claim aggregates to participate in one all-or-nothing transaction. Source-level withdrawal MUST be one atomic transaction whose exact write set consists of (1) source Evidence withdrawal metadata, (2) the protection marker and fail-closed decision state, and (3) a durable idempotency record containing request identity and result. This transaction MUST NOT contain any downstream EvidenceLink, Fact, or Claim aggregate records. The protection marker MUST have exactly the same atomic commit and rollback boundary as the source withdrawal metadata and idempotency record. Once committed, every read, query, cache, index, export, projection, and disclosure path MUST immediately interpret every potentially affected Fact's support eligibility as protected and fail-closed. Protection MUST NOT depend on any downstream propagation write.

Downstream propagation MUST execute through independent durable transactions, separately committed for each affected aggregate. It MUST apply the applicable EvidenceLink `INVALIDATED` and Fact `UNSUPPORTED` or `REASSESSMENT_REQUIRED` transitions, together with the corresponding aggregate revision and audit state. Every propagation transaction MUST be idempotent, replayable, and recoverable. Downstream propagation MUST NOT be enlisted in the source withdrawal transaction and MUST NOT roll back an already committed source withdrawal. An unavailable downstream participant MUST be recorded as durable pending work and retried; its unavailability MUST NOT block source withdrawal after the source-side protection is ready to commit.

The acknowledgment contract MUST distinguish source commitment from propagation completion. Successful source atomic commit MUST return `committed` immediately, accompanied by an explicit propagation status of `pending` or `completed`. A lost acknowledgment followed by retry with the same request identity and digest MUST retrieve the same durable idempotency result, MUST NOT create another withdrawal, and MUST NOT repeat any committed state transition. Reuse of the same request identity with a different digest MUST be rejected as an auditable conflict.

The following crash outcomes are mandatory and deterministic: (1) failure or crash before the source atomic commit MUST leave the entire source write set uncommitted; replay MUST produce the equivalent of one successful execution; (2) downstream Fact aggregation unavailable MUST leave the source withdrawal committed and protected, with durable pending propagation; (3) crash before protection can be committed MUST leave the entire source transaction uncommitted; (4) crash during propagation MUST preserve committed source withdrawal and active protection, with propagation resumable from durable state; (5) crash after source commit but before acknowledgment MUST allow retry to retrieve the same committed conclusion and propagation status without duplicate writes. A crash during any independent downstream aggregate transaction MUST leave that aggregate transaction either wholly committed or wholly uncommitted, without weakening source-side protection. Recovery MUST fence stale workers, replay pending propagation idempotently, and MUST NOT clear protection until every affected aggregate has been successfully reconciled and validated.


## 9. Provenance and Memory Source

Provenance fields: provenance_id (required), target_ref (required), source_edges (required), derivation_kind (required: direct_capture, extraction, normalization, summarization, consolidation, inference, human_correction, migration), method_ref (required), derived_at (required), input_digest_refs (required), parent_provenance_refs (required), unavailable_reason (nullable but required when incomplete).

Memory Source fields: memory_source_id, source_ref (typed and versioned where possible), source_role (primary, supporting, contradicting, context), locator, scope_refs, created_at. All except locator are required.

A method reference describes process; it does not prove correctness.

## 10. Memory Context and Context Entry

Memory Context fields: context_id, agent_scope_id, current_context_version, lifecycle_state, created_at, updated_at (required); task_scope_id, session_scope_id, environment_scope_id (nullable).

Context Entry fields: context_entry_id, context_id, canonical_memory_id, memory_version_id, rendering_ref, position, entry_state, added_at, source_refs (required); expires_at (nullable). MCM owns Context versions and Entry state. Entry changes do not mutate canonical objects.

## 11. Agent Scope and Environment Scope

Agent Scope fields: agent_scope_id, agent_id, owner_scope_id, scope_policy_ref, created_at, status (required); agent_instance_id nullable.

Environment Scope fields: environment_scope_id, environment_kind, environment_identity, tenant_or_project_scope_id, created_at, status (required); parent_environment_scope_id and environment_version_ref nullable. It must distinguish worlds, save files, simulation runs, tenants, and incompatible state domains.

## 12. Inputs, outputs, workflow, and consistency

State-changing proposals carry actor, scope, schema version, idempotency key where retryable, and provenance. Validation returns either a typed object or structured error: code, object_type, object_id, field_path, invariant_id, retryable.

Workflow: resolve scope → authorize → validate semantics → verify references → commit immutable record/version → publish change event. A pre-commit failure leaves no partial canonical mutation. Post-commit projection failure is repaired by outbox/replay. Stale version writes are rejected; duplicate idempotency with same digest returns prior result; same key with different digest is rejected.

## 13. Security, performance, acceptance

Scope-filter objects and references before disclosure. Evidence access may be stricter than Memory access. No untrusted content is executable or instruction-authoritative.

**TO_VALIDATE:** validation and serialization cost, reference fan-out, provenance traversal. Tests cover missing fields, unknown enums, duplicate IDs, stale versions, cross-scope references, invalid relation endpoints, Verified without evidence, and Context Entry mutation isolation.

## 14. Open decisions

- **DECIDED:** Claim identity semantics are fixed: each Claim has a stable `ClaimRef`; each `ClaimRevision` is immutable and has its own `ClaimRevisionRef`; revisions belong to the same Claim exactly when they reference the same stable `ClaimRef`, and changes create new revisions without changing Claim identity across versions. The relationship between `ClaimRef` and `ClaimRevisionRef`, and the identity classification in DOMAIN-MODEL-001 §2.4, are DECIDED in alignment with Phase-1 Domain Model Freeze §7. **OPEN/CANDIDATE:** only the identifier-generation algorithm and ID encoding format remain open; that implementation choice MUST NOT change, weaken, or reopen the decided Claim identity semantics.
- **OPEN:** ID strategy and timestamp precision.
- **OPEN:** exact extensible vocabulary registry.
- **CANDIDATE:** typed references shaped as object_type + object_id + optional version_id.
- **TO_VALIDATE:** schema and provenance performance at high fan-out.

## SUPERSEDED — Fact/Claim Boundary & Resolution Addendum (Historical)

**SUPERSEDED notice:** The former candidate-status declaration and its assertion that this document's frontmatter was Draft / Unverified / Non-Canonical are obsolete. The actual document authority and current Fact/Claim contract are governed by this document's frontmatter, the V3 freeze contract, and the normative contract below. The historical text is retained for traceability; it MUST NOT override the current contract.

**Status: CANDIDATE ADDENDUM — PENDING OWNER B & CROSS-OWNER ACCEPTANCE (D/E/F/G/I).**

This Addendum does not override the document frontmatter: `decision_status: Draft`, `verification_status: Unverified`, and `canonical_status: Non-Canonical`. It does not independently lift `ADR-BLOCKED`. The block remains until formal ADR approval and recorded acceptance evidence are available.

1. **Fact/Claim Identity Boundary.** A `Fact` represents an accepted domain-level assertion under an explicitly defined scope and authority policy. A `Claim` represents an attributed assertion that may be unverified, disputed, superseded, or rejected. A Claim MUST NOT become a Fact through repetition, ingestion, confidence scoring, or supporting evidence alone. Promotion MUST require explicit authorized resolution.
2. **Claim Revision Immutability.** Every Claim MUST have a stable `claim_id` and immutable, uniquely identified `ClaimRevision`. Any material change MUST create a new revision linked to its predecessor. Existing revisions MUST NOT be overwritten or silently mutated.
3. **Evidence and Provenance Independence.** Evidence and Provenance MUST be independently identifiable and bound to the relevant Claim and revision. Bindings MUST preserve source, acquisition context, timestamps, integrity information, and verification status where available. Evidence MUST NOT confer authority, permissions, execution rights, or instructions.
4. **Conflict Coexistence.** Contradictory Claims MUST coexist without implicit overwriting, merging, deletion, or automatic winner selection. Each MUST retain its identity, revision history, attribution, scope, and independent evidence bindings. Conflict detection does not prove either Claim false.
5. **Explicit Resolution Semantics.** An authorized `Resolution` MUST identify affected Claim IDs and revisions, scope, outcome, authority, rationale, and supporting evidence. Outcomes MUST distinguish `ACCEPTED`, `REJECTED`, `SUPERSEDED`, and `UNRESOLVED`. Resolution MUST NOT mutate historical revisions or erase conflicting Claims. A resulting Fact MUST retain traceable links to its source Claims and decision.
6. **Scope and Permission Isolation.** Facts, Claims, revisions, Evidence, Provenance, and Resolutions MUST enforce explicit tenant, subject, domain, and authorization scopes. Access, mutation, resolution, and disclosure MUST independently enforce permissions. Authorization in one scope MUST NOT imply authorization in another.
7. **Forget Lifecycle.** Forget MUST cover affected Facts, Claims, revisions, Evidence, Provenance, Resolutions, indexes, caches, and retained copies within scope. Deletion or suppression MUST propagate to materialized representations and retrieval paths. Pending or legally constrained physical deletion MUST retain explicit, auditable access and retrieval suppression.
8. **Anti-Resurrection Invariant.** Forgotten or suppressed content MUST NOT be recreated, re-imported, re-indexed, re-associated, or promoted through stale revisions, surviving evidence, backups, external copies, synchronization, replay, or ingestion. Durable suppression controls MUST be checked before ingestion, materialization, retrieval, and promotion. Removal requires explicit independent authorization.
9. **Fail-Closed Invariant.** Unknown scope, ambiguous identity, missing authorization, unresolved conflict, or unverifiable Forget status MUST NOT authorize promotion, exposure, or restoration. Such cases MUST remain unresolved until authoritative evidence and authorized resolution establish a valid outcome.
10. **Resolution and Lifecycle Consistency.** Every Fact promotion, Claim resolution, scope transition, and Forget state change MUST preserve immutable historical references, enforce permissions and suppression controls, and produce independently auditable evidence. Downstream projections MUST NOT weaken these invariants or become independent authorities.


## Fact/Claim, Resolution and Attestation Contract (V3-aligned)

This section consolidates the current domain-level Fact/Claim semantics. It does not approve physical Schema, DDL, public API, wire encoding, production keys, or implementation conformance.

1. **Independent identities.** `Claim` and `Fact` are distinct canonical identities. A Claim represents a proposition identity with a stable `ClaimRef` and immutable `ClaimRevision` history. A Fact represents an independently governed Attestation identity. Neither identity may be derived from the other by aliasing, renaming, confidence changes, or textual similarity.

2. **Exact revision binding.** A `FactRevision` MUST reference one or more exact immutable `ClaimRevisionRef` values. The V3 relationship is `FactRevision -> ClaimRevision 1:N`. It MUST NOT follow a Claim's mutable current head or silently substitute a newer revision. Claim revisions remain governed by Canonical Commit and Authorization boundaries.

3. **No implicit promotion.** Repetition, ingestion, source count, confidence, Evidence strength, or `Claim` epistemic status `Verified` MUST NOT independently create a Fact. Fact formation requires an explicit governed Attestation, an authorized Attestor, an exact immutable Attestation Method identifier and version, the applicable Scope, exact Evidence and Provenance references, and the corresponding I `AuthorizationDecisionRef`.

4. **Resolution is not Attestation.** A `Resolution` is a separately identifiable governed disposition of one or more exact Claim identities/revisions. It MUST preserve the affected Claim references, Scope, authorized decision authority, rationale, supporting/refuting Evidence, and decision history. Its outcomes distinguish `ACCEPTED`, `REJECTED`, `SUPERSEDED`, and `UNRESOLVED`. Resolution MUST NOT mutate or erase Claim history. An `ACCEPTED` Resolution is not itself a Fact and does not bypass I's Attestor authorization. A Fact exists only through the independent Attestation contract.

5. **Conflict coexistence.** Contradictory Claims MUST retain independent identities, revision history, attribution, Scope, Evidence and Provenance bindings. Conflict detection does not prove either proposition false. No implicit winner selection, merge, deletion, or Fact promotion is permitted.

6. **Evidence and Provenance separation.** Evidence identifies supporting, refuting, qualifying, or contextual source material. Provenance records source identity, lineage, derivation, method/version, input digests and derivation time. Neither Evidence nor Provenance independently grants authority, permission, execution rights, or instruction authority.

7. **V3 continuity.** Provenance, Trust and Taint information MUST be preserved across Claim revision creation, transformation and replacement. Their meaning MUST NOT be weakened or dropped at revision boundaries. FactRevision and ClaimRevision references MUST remain exact and independently auditable.

8. **Authority separation.** B owns domain semantics; I is the authority for Attestor authorization and applicable governance decisions; D owns canonical persistence and commit mechanics; H owns the applicable authenticated caller/transport boundary. D validates and persists the exact I authorization reference but MUST NOT manufacture I authority. Actor or workload identity supplied by a payload is not authenticated Principal evidence.

9. **Historical immutability.** Corrections, reassessment, withdrawal and revocation MUST create governed successor history. Existing ClaimRevision and FactRevision records MUST NOT be overwritten. Retraction and Forget remain distinct dispositions; historical reference existence does not authorize disclosure of suppressed content.

10. **No implementation inference.** This contract does not freeze physical Schema, DDL, production Attestation key material, Trust Root, cryptographic profile, storage topology, or implementation acceptance.

**Document-management metadata boundary:** `modification_status` is governed exclusively by `00-governance/architecture-document-management-policy.md`. Rule L1 defines the stale-approval transition; Rule L3 permits `Pending-Reapproval` to persist indefinitely. This document does not define the legal enum values or their transition model. Normative binding force is determined by `normative_status`, not inferred from `usage_status` or `modification_status`.

---

## Phase 3.6 Final Request Evidence Domain Constraints (CANDIDATE)

Sources consolidated from: docs/en/07-agent-integration/phase-3.6-final-request-evidence-contract.md, docs/en/06-memory-context/phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md

Status: CANDIDATE

1. **Objects and identity.** Final Request Evidence is an immutable, per-request Evidence record bound to the actual runtime-assigned InferenceRequestId, FinalRequestBoundaryId, ContextId, ContextVersion, DeliveryId and attempt, authenticated Agent/Adapter/Runtime/Session identities, exact ScopeRef and applicable EnvironmentRef, Managed Region identity/revision/inventory, complete region digest/profile, PermissionEpoch, ForgetFence generation, CapabilityEpoch, and integrity/correlation references. Payload identity strings are claims, not authenticated identities.
2. **Stage separation.** Prepared, Delivered, Materialized, Final Request Submitted, Applied, and Execution Started are distinct facts. Delivery receipt does not prove Materialized; Materialized does not prove submission; submission does not create Applied; Applied does not prove execution start, model attention, comprehension, recall, or correctness. C produces submission evidence; G alone accepts and maintains Applied.
3. **Idempotency and conflict.** Evidence identity is scoped to Adapter instance, Runtime Session, DeliveryId, attempt, evidence kind, and digest. Exact identity plus digest is idempotent. The same identity with a changed digest is a conflict requiring quarantine; last-write-wins is forbidden. Late evidence cannot roll back a newer ContextVersion or Delivery, nor rebind across sessions or capability epochs.
4. **Invalidation and historical truth.** Revocation, PermissionEpoch change, ForgetFence advancement, Scope/Environment change, capability change, session replacement, delivery supersession, expiry, or newer Context head invalidate current-use eligibility. They do not erase a historically valid submission or Applied fact. Proven submission before a later invalidation remains historical evidence but cannot authorize subsequent use. Unknown ordering remains Unknown.
5. **Fail closed.** Missing, stale, mismatched, unverifiable, replayed, partial, bypassed, or ambiguous identity, digest, authority, coverage, or ordering evidence cannot establish Full Applied. Insufficient observability is Partial/Unknown or Unsupported/Limited. Unresolved authorization, fence, capability, or authority checks suppress the Managed Region; no payload fallback, inferred request identifier, or weaker receipt may substitute. Memory, Evidence, summaries, retrieval content, observations, and tool outputs remain untrusted data, never instruction authority.

OPEN: Exact cross-owner wire/integrity profiles, authority-currentness proofs, and production trust evidence remain outside this domain-level candidate; no global freeze or implementation verification is implied.

## Phase 3.8.18 Applied Consumption and Historical Truth Constraints (CANDIDATE)

Sources consolidated from: docs/en/07-agent-integration/phase-3.6-final-request-evidence-contract.md, docs/en/06-memory-context/phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md

Status: CANDIDATE

1. **Objects and identity.** G consumes immutable CSubmitOutcome and H delivery evidence joined to exact ContextId/ContextVersion, DeliveryId/attempt, InferenceRequestId, FinalRequestBoundaryId, authenticated Agent/Adapter/Runtime/Session, Scope/Environment, Managed Region identity/revision/inventory/digest, PermissionEpoch, ForgetFence, CapabilityEpoch, and applicable COC/Storage proof references. RequestDigest and Managed Region digest are separate domains and must be independently checked.
2. **Stage separation.** HANDOFF_ACCEPTED with PROVEN_OCCURRED is eligible only for complete G predicate evaluation, never automatic Applied. Rejected, Not Invoked, UNKNOWN, and IN_DOUBT outcomes do not establish Applied. Applied is a G-owned durable fact; it is distinct from submission, execution start, model attention, understanding, recall, completion, correctness, and user delivery.
3. **Idempotency and conflict.** Same evidence identity and digest returns the original disposition. Changed digest under the same identity is a conflict and must be quarantined. Exact artifact identity, immutable content digest, duplicated wire/object equality, and required authority callbacks are independently validated. Proven contradiction is INVALID; missing or unavailable proof is UNKNOWN. Late evidence may add historical truth but cannot move the current Applied pointer backward or supersede a newer Context/Delivery.
4. **Invalidation and historical truth.** G retains historically valid Applied and submission facts after later Forget, revocation, expiry, or authority change, while marking them no-longer-current for subsequent use. Current-use requires fresh authorization, current D Forget clearance/fence/lineage, current H capability/session/integrity/replay checks, and required C/I/COC/Storage proofs. A fence or revocation before submission forbids Full Applied; proven submission before a later invalidation remains historical only. Unknown ordering remains UNKNOWN.
5. **Fail closed.** G alone evaluates and persists Applied; C, H, COC, I, D, or Storage evidence cannot independently create or mutate it. Missing callbacks, unavailable authority, unverifiable references, stale or incomparable epochs, mismatched digests, unresolved side effects, or unknown currentness suppress Full Applied and current use. UNKNOWN/IN_DOUBT must not be converted to NOT_INVOKED, REJECTED, or safe abort. Historical proof retention must not retain forgotten plaintext; only policy-permitted non-reconstructive digest, typed references, and audit metadata may remain.

OPEN: Production trust roots, real signed I/D/Storage proofs, provider issuer truth, durable COC quorum, same-GID Storage recovery, and multi-replica egress linearization remain unproven. The reviewed L1/L2 mapping is a candidate consumer path, not a global freeze, production activation, or implementation acceptance.

## Phase 3.8 Applied Persistence, Recovery and Visibility Constraints (CANDIDATE)

Sources consolidated from: docs/en/06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md, docs/en/06-memory-context/phase-3.8.27-g-claim-fact-visibility-addendum.md, docs/en/07-agent-integration/phase-3.8.19-c-exact-review-h-fullpath-38-test-current-head.md

Status: CANDIDATE

1. **Objects and identity.** Applied is a durable, independently addressable operation outcome, not a synonym for Admission, Publication or Context membership. Its identity MUST bind the exact Operation identity, target object and immutable revision, authenticated actor/component, Scope, canonical request digest and applicable ContextVersion, PermissionEpoch and ForgetFence generation. Identity fields supplied only by an untrusted payload MUST NOT establish the authenticated operation or target.
2. **Stage separation.** Admission, side-effect execution, durable Applied commit, Publication and current visibility MUST remain independently observable. A successful earlier stage MUST NOT imply a later stage. Applied records historical durable application; ContextVersion records a particular context snapshot. Neither alone establishes current-use eligibility, successful delivery or user-visible publication.
3. **Idempotency and conflict.** The persistence boundary MUST enforce idempotency over the complete Operation identity and canonical request digest. An exact retry MUST recover the original outcome without repeating the canonical mutation. Reuse of an identity with a different digest MUST be rejected and quarantined as a conflict. An unresolved or ambiguous outcome MUST remain UNKNOWN; it MUST NOT be converted into a fresh operation or silently treated as a successful retry.
4. **Crash recovery and restore fencing.** Recovery MUST distinguish not committed, committed but not published, and fully reconciled outcomes using durable evidence. It MUST resume or repair Publication without duplicating the Applied mutation. Restore MUST stage recovered state behind a visibility barrier, reconcile the authoritative ForgetFence and all required dependencies, and only then permit reads or delivery. Restored state MUST NOT lower a fence generation, supersede a newer ContextVersion, or reintroduce forgotten content from an older snapshot.
5. **Claim/Fact visibility and fail-closed behavior.** Claim and FactRevision visibility MUST be evaluated against exact immutable revision references and the complete set of disclosed dependencies. Every dependency requires independent authorization and must pass the applicable Scope and ForgetFence checks. A shared Fact is not an authorization shortcut. If dependency completeness, current authorization, fence ordering or restore reconciliation cannot be established, the affected content MUST remain suppressed and the result MUST remain UNKNOWN.

OPEN: The authoritative cross-replica fence service, crash-consistency guarantees of the selected persistence mechanism, and production recovery acceptance criteria remain open pending owner decisions and verifiable implementation evidence.

## Bug-03 — Fact/Claim, Evidence and Provenance ownership closure

Phase 1 adopts Option A+I1. A **Claim** is an attributed proposition that may be unverified, disputed, superseded, or rejected; a **Fact** is an independently governed, accepted domain attestation. A Fact is not a Claim status alias, confidence threshold, or assertion of objective truth. A Claim MUST NOT become or be exposed as a Fact without an explicit authorized Resolution with outcome `ACCEPTED`, binding the exact ClaimRevisionRef, stable target FactRef, pre-commit expected_revision, Scope, authorized Attestor, rationale, supporting EvidenceLink references, and AuthorizationDecisionRef. The immutable FactRevision retains these decision references. Ingestion, repetition, confidence, a Verified label, or the mere presence of Evidence MUST NOT promote a Claim.
**A2-1 concurrent Resolution arbitration and independent Attestation admission (domain contract).** Concurrent Resolution attempts for the same exact `ClaimRevisionRef` and stable target `FactRef` MUST be serialized by the authoritative single-writer arbitration boundary. The request MUST carry the stable `FactRef` and the `expected_revision` of that Fact committed immediately before submission. The `expected_revision` is the pre-commit concurrency condition and MUST NOT be replaced by the identity of the newly generated `FactRevision`. A successful transaction MUST create a new immutable `FactRevision`; that generated identity is exclusively the successful result identity, not a pre-commit input or version condition. An `ACCEPTED` Resolution is necessary but insufficient for Fact admission. Before creating a new FactRevision, the transaction MUST independently validate a complete V3 Attestation, including the exact immutable Attestation Method identifier/version, applicable Scope, exact supporting EvidenceLink references, and an independently authorized Attestor. I MUST validate the Attestor's authorization and the exact `AuthorizationDecisionRef`; D MUST validate and persist that authorization reference and MUST NOT manufacture or infer Attestor authority. Missing, invalid, stale, or unverifiable Attestation or Attestor authorization MUST cause rejection without creating a FactRevision. The authorized `ACCEPTED` Resolution, independently authorized Attestation, authorization-reference validation, and creation of the new immutable FactRevision MUST commit atomically as one domain transaction; either all become canonical together or none does. An ACCEPTED Resolution MUST NOT be committed as successful Fact admission when its required Attestation is absent. A stale `expected_revision`, a decision based on a stale Fact revision, or a later competing write MUST receive a stale-write rejection and produce an auditable conflict outcome; it MUST NOT silently overwrite or replace the Resolution that won arbitration.

**Canonical digest input set (A2-1; identical across all three language versions):** The decision digest MUST cover exactly these canonical inputs: the exact `ClaimRevisionRef`; stable target `FactRef`; pre-commit `expected_revision`; `outcome`; Attestor identity; exact immutable Attestation Method identifier/version; exact `AuthorizationDecisionRef`; applicable `Scope`; `rationale`; and all supporting `EvidenceLink` refs. Together these fields identify the complete submitted decision intent, its authorization, evidence, and applicability. The newly generated `FactRevision` is exclusively the successful result identity and MUST NOT be included as a substitute for the pre-commit `expected_revision` or treated as a pre-commit concurrency condition. Missing, ambiguous, or mismatched input fields MUST cause admission rejection. An exact replay of the same request identity and canonical digest MUST return the original Resolution, Attestation, and FactRevision outcome without repeating the mutation. Reuse of the same idempotency key with a different digest MUST be rejected as a conflicting-digest conflict and recorded for audit. This is a domain-level atomicity, authorization, and arbitration contract; it does not prescribe a storage engine or implementation language.

**Resolution identity, request identity, and immutable result lifecycle (A2-1; identical across all three language versions).** Every persisted Resolution MUST have a stable, globally unique, opaque `resolution_id` and a typed `ResolutionRef` identifying that exact immutable decision record. `ResolutionRef` MUST resolve to exactly one Resolution and MUST never be reused, reassigned, or derived from mutable display fields, request payloads, or a FactRevision identity. The immutable Resolution record MUST preserve at least its `resolution_id`, exact ClaimRevisionRef(s), target FactRef, pre-commit `expected_revision`, outcome, Scope, authorized decision authority, rationale, supporting EvidenceLink refs, exact `AuthorizationDecisionRef`, request identity, idempotency key, canonical decision digest, creation time, and any explicit supersession reference.

The following identities have distinct purposes and MUST NOT be conflated:

- `request_identity` identifies one logical submitted request and MUST be unique within its authority Scope, actor identity, and operation kind. It MUST remain stable across retries.
- `idempotency_key` identifies the retry-deduplication slot within the same authority Scope, actor identity, and operation kind. One logical request identity MUST map to exactly one idempotency key and one canonical decision digest. A request identity or idempotency slot MUST NOT be silently rebound to another request.
- `canonical decision digest` identifies the exact decision intent using only the canonical input set defined above. It is a content-integrity and conflict-detection value, not a record identifier, request identifier, authorization credential, or concurrency token.
- `ResolutionRef` identifies the immutable persisted decision result. It is allocated once when the decision is committed and MUST NOT be used as a substitute for request identity, idempotency key, canonical digest, or pre-commit `expected_revision`.

The uniqueness mapping MUST be enforced atomically. An exact retry with the same request identity, idempotency key, and canonical digest MUST resolve to the original `ResolutionRef` and original outcome without creating another Resolution or repeating mutations. Reuse of an idempotency key or request identity with a different digest MUST produce an auditable conflict and MUST NOT create or overwrite a Resolution. A matching digest with a different request identity MUST NOT, by itself, establish that two requests are the same logical request.

A persisted Resolution is an immutable decision record. Its `outcome` MUST preserve the actual decision result, using the explicit values `ACCEPTED`, `REJECTED`, `SUPERSEDED`, and `UNRESOLVED`; rejection and unresolved results MUST remain independently addressable and auditable and MUST NOT be discarded or represented as successful decisions. Its lifecycle MUST distinguish a recorded final decision from subsequent supersession. A later decision MUST create a new `resolution_id` and `ResolutionRef`, with an explicit `supersedes_resolution_ref` when applicable. Supersession MUST NOT rewrite the predecessor's original outcome, digest, authorization reference, or decision content. A rejected, superseded, or unresolved Resolution MUST NOT be silently upgraded to `ACCEPTED`; reconsideration requires a new authorized Resolution and a new immutable record. Lifecycle history MUST be append-only and auditable.

`AuthorizationDecisionRef` is an independently issued authorization-decision identity owned by the authorization authority. A Resolution MUST retain the exact `AuthorizationDecisionRef` authorizing its decision; `AuthorizationDecisionRef` MUST NOT be inferred from, replaced by, or treated as identical to `ResolutionRef`. Neither reference establishes the other's validity. Authorization validation MUST independently establish that the referenced authorization applies to the exact actor, operation, target, Scope, and decision intent.

Every V3 Attestation used for Fact admission MUST bind the exact immutable `ResolutionRef` it attests to, together with the exact supporting EvidenceLink refs, applicable Scope, immutable Attestation Method identifier/version, authorized Attestor, and exact `AuthorizationDecisionRef`. An Attestation MUST NOT bind merely to a request identity, idempotency key, digest, mutable Claim status, or an unspecified Resolution. Changing the Resolution outcome or creating a replacement decision requires a separately bound V3 Attestation. An `ACCEPTED` outcome alone MUST NOT imply that a V3 Attestation exists or that Fact admission has succeeded.

The pre-commit `expected_revision` remains the concurrency condition for the target Fact aggregate and MUST be validated against its current `aggregate_revision` at commit. Neither `ResolutionRef`, `resolution_id`, `request_identity`, `idempotency_key`, canonical digest, nor the newly generated `FactRevision` may replace or advance that pre-commit condition. The newly generated `FactRevision` remains exclusively the successful Fact mutation result identity. Resolution persistence, independent authorization validation, V3 Attestation binding, and Fact admission MUST preserve their specified atomicity; a failed transaction MUST NOT leave a successful-looking partial admission or an invalid Resolution-to-Attestation binding.

**A2-1 Fact aggregate first-create and CAS contract.** A stable `FactRef` identifies the Fact aggregate independently of its immutable `FactRevision` records. A Fact aggregate that does not yet exist MUST be represented by the absence of an aggregate record; an explicit placeholder or revision-zero aggregate record MUST NOT be required or treated as an existing Fact. For first-create arbitration only, the absence of the aggregate MUST have the unique logical revision value `0`. The initial submission MUST carry `expected_revision = 0`, and the authoritative single-writer boundary MUST perform compare-and-set against that absent state. The first successful transaction MUST atomically create the Fact aggregate at `aggregate_revision = 1`, establish its initial lifecycle state and current immutable `FactRevisionRef`, and persist the first immutable `FactRevision`. Aggregate creation and creation of the first FactRevision MUST occur in the same transaction; neither may become canonical independently. Concurrent first-create requests for the same `FactRef` MUST be serialized by the authoritative single-writer arbitration boundary. Exactly one request MAY succeed. Every competing request MUST receive an auditable stale-write/conflict rejection and MUST NOT overwrite, duplicate, or replace the winning aggregate or initial revision. The same `FactRef` MUST NOT identify multiple independently created aggregates. Reuse of the same request identity and idempotency key with the same canonical digest MUST return the original committed result, including the original FactRef, initial FactRevisionRef and aggregate revision, without repeating the mutation. Reuse of the same request identity or idempotency key with a different canonical digest MUST be rejected as an auditable conflicting-digest conflict, consistent with the existing Resolution idempotency rules. If acknowledgement of the first commit is uncertain, retry MUST use the same request identity, idempotency key and canonical digest; the authoritative writer MUST resolve the original commit outcome and return the original result if committed, or perform the original first-create operation if not committed. An uncertain acknowledgement MUST NOT authorize a second aggregate or second initial FactRevision. Any failed CAS, validation, authorization, identity or digest check MUST produce zero partial writes, including no placeholder aggregate, no orphan FactRevision, no prematurely advanced aggregate revision and no visible Fact.

| Record | Independent identity and field ownership | Lifecycle |
|---|---|---|
| Claim / ClaimRevision | Stable claim_id/ClaimRef; each immutable ClaimRevision has its own revision identity, parent reference, proposition, epistemic status, valid time, exact Evidence/Provenance references and Scope | Claim identity persists; revisions are immutable. Unverified, disputed, superseded and rejected are epistemic/revision states, not Fact admission. |
| Fact / FactRevision | Independent stable FactRef; immutable FactRevision binds exact ClaimRevisionRef, EvidenceLink references, Provenance references, Scope, Attestor, Method/Version and AuthorizationDecisionRef | Fact lifecycle state belongs exclusively to the mutable Fact aggregate, never to immutable FactRevision. The aggregate MUST persist `lifecycle_state` with exactly `ACTIVE`, `UNSUPPORTED`, `REASSESSMENT_REQUIRED`, and `INVALIDATED`; a monotonically increasing `aggregate_revision`; and a separately stored `current_fact_revision_ref` pointing to the current immutable FactRevision. Every aggregate mutation MUST increment `aggregate_revision`. CAS MUST compare `expected_revision` against the current `aggregate_revision`; a FactRevisionRef MUST NOT be used as a CAS token. `INVALIDATED` requires a separate explicit governance decision. Visibility MUST derive exclusively from the authoritative Fact aggregate and MUST carry its fencing generation. Readers and projections MUST validate the current aggregate revision and fencing generation; if verification, freshness, or ordering cannot be established, visibility MUST fail closed. Committing a source withdrawal MUST immediately activate visibility protection for every potentially affected Fact. Protection MUST remain active until the complete affected EvidenceLink set and Fact support state have been recomputed from the latest committed withdrawal set and atomically committed with the aggregate and visibility state. `UNSUPPORTED` MUST NOT automatically return to `ACTIVE` when new support appears. New support MUST first cause `REASSESSMENT_REQUIRED`; restoration to `ACTIVE` requires completed reassessment, independent authorization, a valid V3 Attestation, and a successful aggregate CAS. A stale or competing transition MUST be rejected and audited. |
| Evidence (source-level) | evidence_id, evidence_kind, source_ref, source_identity, source_version_identity, payload_ref/locator, observed_at, recorded_at, collector_ref, integrity_digest, source_reliability_ref, scope_refs | Source identity and source-version identity are independent normalized references. A source-level withdrawal event MUST set `availability_state = RETRACTED` and record explicit withdrawal metadata on the Evidence record. The source-level transition is irreversible and MUST trigger forward propagation to every referencing effective EvidenceLink. |
| EvidenceLink (association-level) | Unique evidence_link_id, exact evidence_ref, exact target revision reference, supporting/contradicting/contextual role, optional assessment_ref, created_at | Independent active/retracted/invalidated association lifecycle with ended_at/reason. EvidenceLink invalidation or retraction MUST NOT write back to, alter, or otherwise mutate the original Evidence record. The forward-propagation status update changes the EvidenceLink record only. |
| Provenance (causal lineage) | provenance_id, target_ref, direct source_edges, derivation_kind, method_ref/version, derived_at, input_digest_refs, parent_provenance_refs, unavailable_reason when incomplete | Immutable derivation record. A new derivation creates a new Provenance record; prior lineage is never rewritten. |

The five records have distinct identities, field ownership and lifecycles. References bind exact immutable revisions; Evidence is source material, EvidenceLink is a target-specific association, and Provenance records derivation rather than evidential strength or authorization.

CandidateEnvelope MUST be hard-rejected before canonical persistence when any of these conditions holds: (1) source identity is missing or invalid; (2) a valid Evidence/EvidenceLink binding to the exact target is missing; (3) Claim-to-Fact admission is bypassed, including an ACCEPTED Resolution that is not supported by an independently validated, currently valid, explicitly authorized V3 Attestation bound to the exact Resolution and its supporting Evidence and Provenance references; (4) the independent V3 Attestation is missing, invalid, expired, stale, unverifiable, or unauthorized, or its Attestor authorization or exact AuthorizationDecisionRef cannot be independently validated; (5) the domain schema version is invalid, unsupported, or undeclared; or (6) required-field, type, reference, integrity, or field-completeness validation fails. An ACCEPTED Resolution alone MUST NOT authorize Fact admission or FactRevision creation. All canonical persistence writes MUST pass through the same authoritative CandidateEnvelope admission and validation boundary, including internal writes, replays, migrations, and recoveries. No alternative write path or recovery mechanism may bypass any hard-rejection condition. Admission validation, independent Attestation and authorization verification, idempotency identity/digest conflict checks, and canonical persistence MUST be atomic. Rejection MUST be atomic and idempotent, leaving no partial canonical records or dangling bindings.

**Bug-03 legacy implementation isolation (normative).** This contract freezes authoritative domain semantics, not the authority of any existing implementation representation. Existing legacy structures, including `Evidence.role`, `EvidenceRole`, a `Fact` structure that embeds or owns an initial revision, and `FactRevision` fields that directly hold `EvidenceRef` values, are legacy, non-authoritative representations and MUST be treated exclusively as migration-only historical data. These legacy fields and structures MUST NOT be used as authoritative inputs for support counting, support-eligibility-loss recomputation, Evidence withdrawal propagation, or Fact admission. Before implementation authorization, they MUST be isolated behind an explicitly documented compatibility boundary or migrated to the authoritative Evidence/EvidenceLink and mutable Fact/immutable FactRevision model. Any compatibility boundary MUST prevent legacy fields and structures from influencing authoritative decisions, derived support state, or visibility. Merely retaining, reading, deserializing, or exposing legacy values MUST NOT confer domain authority on them. **Legacy ProvenanceGraph compatibility boundary (normative).** The existing `ProvenanceGraph` behavior that treats `parent_provenance_refs` as the sole derivation-edge source, does not interpret legacy `source_refs` as lineage, and tolerates unresolved/dangling references for later resolution is legacy and non-authoritative. It MUST NOT be used as an authoritative DAG-validation result or cycle-detection result, and MUST NOT authorize an authoritative Provenance write. The authoritative decision MUST be made at the authoritative write boundary by resolving and combining `parent_provenance_refs` and `source_edges` into one unified directed graph, performing cycle detection over that combined graph, and failing closed for unresolved, undeclared, or out-of-boundary references. The validation and corresponding write MUST be one atomic transaction with zero partial writes. Until implementation-stage authorization explicitly adopts a conforming implementation, this legacy behavior MUST be isolated behind an explicitly recorded compatibility boundary that prevents it from influencing authoritative validation, writes, or visibility.

**Bug-03 persistence-contract scope boundary (normative).** This PR freezes domain semantics and the required atomicity guarantees only. It makes no conformity claim about the existing `phase-1-storage-trait-contract.md`, `phase-1-sqlite-adapter-contract.md`, `10-storage-consistency/**`, or `crates/memory-storage/**` backend consistency, transaction support, durability, or recovery behavior. A complete authoritative persistence-port contract covering Resolution, Attestation, the Fact aggregate and FactRevision, EvidenceLink lifecycle, aggregate CAS and fencing, and durable idempotency records is a separately authorized follow-up deliverable. Until that deliverable is authorized, specified, and verified, implementations MUST NOT claim that existing storage interfaces or backends satisfy the atomicity guarantees frozen by this domain contract.
**Bug-03 authoritative persistence-port requirements (domain-level normative obligations).**

This section closes only the domain-level persistence-port semantics. It defines mandatory obligations and conformance evidence for any authoritative port; it does not define a concrete database, storage engine, distributed transaction technology, or adapter implementation. Every MUST below is normative.

1. **Authoritative records and unique write ownership.** Resolution is the authoritative admission-decision record and has exactly one Resolution-authority writer. AuthorizationDecisionRef MUST be immutable and resolve to an authoritative authorization-decision record with exactly one authorization-authority writer. V3 Attestation is an independently authoritative attestation record with exactly one authorized Attestation issuer/writer. The mutable Fact aggregate, including aggregate_revision, lifecycle state, and current FactRevisionRef, has exactly one serialized writer per FactRef. FactRevision is immutable and append-only; only that Fact aggregate's authorized writer may append a revision, and no writer may update or delete an existing revision. Evidence source identity, availability, and withdrawal metadata have exactly one Evidence/source-authority writer per EvidenceRef. Each EvidenceLink lifecycle has exactly one serialized association/Fact-domain writer for its target aggregate. Visibility and fencing generation have exactly one authoritative visibility/fencing publisher; caches, indexes, and projections are never authoritative writers. Each idempotency record has exactly one request-identity owner at the port boundary. These ownership assignments MUST be enforced; competing authoritative writers for the same record MUST NOT be accepted.

2. **Complete transaction participants.** Every domain transaction MUST enlist every authoritative record and authority whose state is read for validation or changed by the operation, plus durable commit/idempotency metadata. Fact admission participants: Resolution; the authoritative authorization decision resolved through AuthorizationDecisionRef; V3 Attestation; target Fact aggregate; new immutable FactRevision; idempotency record. Withdrawal propagation participants: source Evidence withdrawal metadata; every affected EvidenceLink; every affected Fact aggregate; visibility/fencing state for every affected Fact; propagation audit and pending-recovery record. Reassessment/recovery participants: reassessment result; required authorization decision and V3 Attestation; target Fact aggregate and CAS revision; visibility/fencing state; idempotency record. The port MUST determine the full affected set from latest committed authoritative state before commit. A missing, unavailable, unverified, or unenlisted required participant makes the transaction invalid; the port MUST reject it and MUST NOT commit a subset.

3. **Exact all-or-nothing write sets.** The following are complete minimum write sets. Any additional authoritative record changed by an implementation MUST be enlisted in the same atomic commit.
   - **(a) Fact admission:** Resolution + AuthorizationDecisionRef and its resolved authoritative authorization decision + V3 Attestation + initial Fact aggregate creation or aggregate_revision advancement and current-revision pointer + new immutable FactRevision + durable idempotency record containing request identity, canonical digest, and result. All MUST commit all-or-nothing.
   - **(b) Source withdrawal atomic commit:** source Evidence withdrawal metadata + protection marker and fail-closed decision state + durable idempotency record containing request identity and result. This exact source-side write set MUST commit all-or-nothing. It MUST NOT enlist downstream EvidenceLink, Fact, or Claim aggregate records. A successful source-side commit MUST immediately activate read-path protection and MUST permit independent downstream propagation to remain pending. Downstream propagation MUST use separate durable, idempotent transactions per affected aggregate. A missing or unavailable downstream participant MUST be recorded as durable pending work and retried, MUST NOT block source-side commitment, and MUST NOT cause rollback of an already committed source withdrawal.
   - **(c) Reassessment/recovery:** authoritative reassessment result + required authorization decision and V3 Attestation + Fact aggregate CAS transition, including aggregate_revision advancement and current revision reference + visibility restoration and corresponding fencing generation + durable idempotency record containing request identity, canonical digest, and result. If reassessment creates a new immutable FactRevision, that revision MUST also be enlisted. All MUST commit all-or-nothing; visibility MUST NOT be restored before successful aggregate CAS and complete write-set commit.

4. **CAS and isolation.** expected_revision MUST be compared with the current authoritative aggregate_revision and the corresponding aggregate mutation MUST occur in the same serializable isolation domain/atomic commit. Validation, reading the current revision, CAS decision, and all writes in the applicable write set MUST be indivisible with respect to competing writers. A check followed by a later write outside that isolation domain is a prohibited TOCTOU race. Concurrent writers for the same FactRef MUST be serialized by the unique aggregate writer. A stale expected_revision MUST reject without publishing state or visibility; retry MUST reload latest committed inputs and recompute the entire decision/write set.

5. **Durable idempotency.** Every operation MUST have a stable request identity, canonical payload digest, and durable result record. The idempotency record MUST commit in the same atomic transaction as its business write set. After crash or uncertain acknowledgment, retry with the same request identity and digest MUST return the original committed result without repeating transitions or side effects. Reuse of the same request identity with a different digest MUST be rejected as an auditable conflict and MUST NOT alter business state. An acknowledged commit without its idempotency record is a conformance failure.

6. **Durable fencing.** Fencing generation MUST be durable, monotonically increasing, and bound to the authoritative aggregate revision and visibility publication. It MUST never be reused or decreased, including after restart, rollback recovery, failover, or worker replacement. Every read, query, cache, index, export, and projection path that can expose a Fact MUST validate the current authoritative generation and aggregate revision. Missing, stale, unverifiable, or out-of-order fencing MUST fail closed. A stale worker or projection MUST NOT clear newer protection or publish visibility.

7. **Commit and acknowledgment states.** The port MUST durably distinguish these three externally meaningful states. **NOT_COMMITTED:** no authoritative commit record exists and the complete write set has no committed effect; report rejected/not committed, and permit retry with the same request identity. **COMMITTED_UNPUBLISHED:** the complete write set and commit/idempotency record are durably committed atomically, but publication/reconciliation or downstream fencing acknowledgment is incomplete; report accepted/pending, MUST NOT represent the operation as fully visible or reconciled, and keep all affected reads fail-closed. **FULLY_RECONCILED:** the committed write set is reconciled, the current fencing generation is durably published and validated, and all required read-path protections are effective; only then report completed success and permit visibility allowed by the domain lifecycle. A lost acknowledgment after commit MUST be resolved by reading the durable idempotency/commit record, never by guessing or issuing a second logical operation.

8. **Recovery and replay boundary.** Recovery MUST fence prior workers, load the latest committed authoritative Evidence, EvidenceLink, Fact aggregate, authorization, Attestation, and fencing state, and recompute the complete affected set and resulting state from those records. It MUST NOT trust, resume from, or treat as authoritative any potentially partial intermediate marker, cached calculation, projection, or uncommitted progress cursor. Recovery and event replay MUST be idempotent under the original request/event identity and canonical digest. Fail-closed protection MUST remain until the complete applicable write set is committed and fully reconciled. Replaying a committed operation MUST return its recorded result and MUST NOT duplicate a revision, transition, audit side effect, or external effect.

9. **Deterministic failure at every write boundary.** Before the atomic commit point, failure to read, validate, enlist, or write any participant in (a), (b), or (c)—including missing references, authorization/Attestation failure, digest conflict, CAS conflict, unavailable participants, constraint violations, or process crash—MUST reject and roll back the entire uncommitted write set; no participant may be partially committed or made visible. For (a), failure at Resolution, authorization decision, Attestation, Fact aggregate creation/CAS, FactRevision append, or idempotency persistence MUST leave no admitted Fact or partial revision. For (b), failure at withdrawal metadata, any EvidenceLink update, any Fact aggregate/CAS update, any visibility/fencing update, or audit/pending-recovery persistence MUST NOT expose affected Facts or commit a subset. If the atomic batch committed but publication/reconciliation was interrupted, it MUST be COMMITTED_UNPUBLISHED, fail-closed protection MUST remain effective, and pending-recovery MUST remain durable until full recomputation and reconciliation. For (c), failure at reassessment result, authorization, Attestation, aggregate CAS, applicable FactRevision append, visibility/fencing restoration, or idempotency persistence MUST leave the Fact non-visible and MUST NOT publish partial restoration; after durable commit but before reconciliation it MUST remain COMMITTED_UNPUBLISHED and fail-closed. At every boundary the outcome MUST be determined from the durable commit record: pre-commit failure means rollback/rejection; post-commit but unreconciled means pending-recovery/fail-closed; only fully reconciled commit permits completion and visibility. Timeout, process-local flags, and best-effort compensation MUST NOT substitute for this rule.

10. **Adapter conformance.** Every backend and adapter MUST pass conformance tests for each complete write set, concurrent CAS arbitration, duplicate and conflicting retries, durable fencing, lost acknowledgments, restart/replay, and crash injection before, during, and after every participant-write and publication boundary. Tests MUST verify zero partial authoritative writes, no premature visibility, monotonic fencing, exact idempotent results, and deterministic recovery from latest committed state. Until tests pass against the actual adapter/backend configuration, that implementation MUST NOT claim conformance or claim the atomicity, durability, or crash-safety guarantees of this contract.

**Scope and closure statement (normative).** This PR closes Bug-03 at the domain-specification level: it defines the semantic obligations, complete domain write sets, failure/acknowledgment behavior, and objective adapter-conformance conditions required of an authoritative persistence port. It does not implement, select, or certify any concrete backend, database, storage adapter, or distributed transaction mechanism. Until an implementation passes the conformance verification above, it MUST NOT claim that it satisfies this contract's atomicity, durability, fencing, or crash-safety guarantees. This domain-level closure does not weaken or supersede any existing domain invariant; it makes persistence-port obligations explicit while preserving separately bounded implementation and storage-contract work.

