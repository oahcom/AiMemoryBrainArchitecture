---
document_metadata:
  domain: memory-brain
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "b39d67a77a806956ee5c0ed73f2e248df33299ce0175ac325844fc5a99b06106"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "03-memory-brain/memory-brain-overview.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Bilingual mirror of a candidate root restored by AID-2026-100; content acceptance and semantic parity review remain pending."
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
    canonical_status: Non-Canonical
    canonical_scope: "Bilingual mirror of 03-memory-brain/memory-brain-overview.md"
    canonical_scope_id: "mirror/03-memory-brain/memory-brain-overview"
    canonical_scope_keywords:
      - mirror
      - candidate
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/memory-brain-overview.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/memory-brain-overview.md"
---

# Memory Brain — Subsystem Architecture

- Document ID: D-MEMORY-BRAIN-001
- Version: 1.0
- Source branch: session-d-memory-brain-2026-11-16
- Source revision: 4f4b8d6d28d38ed4c0ae3b5a9e6a3588439207f3
- Historical source blob: `b4ed712ac0626ab127cccfd205c50a9013df01fb` retained; the current root normative source is `03-memory-brain/memory-brain-overview.md` in the current main tree.
- Source branch head audited: 6b654d5cffaeb71b01f2b0750daa0abc14eb64b3
- Source: [03-memory-brain/memory-brain-overview.md](../../../03-memory-brain/memory-brain-overview.md) exists in the current main tree as the root normative source; this document is its bilingual mirror.
- Chinese counterpart: [Memory Brain 子系统架构](../../zh-CN/03-memory-brain/memory-brain-overview.md)
- Status: DECIDED for authority boundaries and invariants; CANDIDATE for detailed object/operation contracts; OPEN items remain non-normative
- Owner: Session D — Memory Brain Principal Architecture

## 1. Purpose

Memory Brain is the logical authority for durable, addressable canonical memory assets: Memory identities and immutable versions, Claim/Fact semantics following [ADR-001](../../../02-domain-model/adr/ADR-001-fact-claim-canonical-model.md) Option A + I1 (semantic model DECIDED FOR CONVERGENCE; formal status Under-Review/Unverified), Entity identities, typed Relations, Evidence references, Provenance lineage, lifecycle history, and domain support for governed Forget/Retention.

It preserves memory assets independently of any Agent, LLM, inference vendor, or Agent framework. It is a Rust Modular Monolith design target; logical components are responsibility boundaries, not mandatory processes, services, or crates.

## 2. Scope

In scope: Canonical Memory Store; identity/versioning; Claim and Fact model per ADR-001 Option A + I1; Entity and Relationship management; Lifecycle Manager; historical queries; Scope-bearing resource references; provenance and evidence links; Forget dependency discovery and operation records; stable internal contracts for E/F/G/H/I.

Out of scope: Event ingress and complete compilation pipeline (E); retrieval scheduling, ranking, and Runtime Cache (F); Context planning/editing/delivery and Context state machine (G); Agent Adapter and BMCP wire protocol (H); global principal authentication, policy evaluation, physical erasure execution, backup policy, and security governance (I).

## 3. Responsibilities

- Own canonical identities, immutable canonical revisions, current-version pointers, and historical interpretation.
- Validate domain invariants before commit; preserve evidence, provenance, temporal and epistemic qualifications.
- Provide lifecycle transition decisions and append-only transition history.
- Resolve Entity identity only within explicit, compatible scopes; preserve merge/split history.
- Store typed, temporal, evidence-qualified Relations.
- Expose scope-aware reads and typed references; never infer identity from display strings.
- Maintain a durable Forget Operation model and dependency inventory contract without claiming control over third-party copies.
- Publish canonical change records through a recoverable outbox/change-feed boundary.

## 4. Non-Responsibilities

Brain does not plan, reason, choose actions, invoke tools, execute skills, control an Environment, determine LLM prompts, or grant tool authority. It does not own raw Event ingestion, extraction algorithms, embedding/index implementation, runtime ranking, Context budgets, BMCP serialization, global authorization policy, or physical deletion in external systems.

## 5. Domain Objects

| Object | Meaning and identity |
|---|---|
| Memory | Durable knowledge asset identity; stable across immutable Memory Versions. |
| MemoryVersion | Immutable committed snapshot of a Memory's canonical content and references. |
| Claim | A proposition asserted about an Entity, Event, or state, with epistemic and temporal qualification. |
| Fact / FactRevision (ADR-001 Option A + I1; semantic model DECIDED FOR CONVERGENCE) | Independently governed accepted domain attestation with stable FactRef, mutable Fact aggregate lifecycle and immutable append-only FactRevision records; not an assertion of metaphysical certainty. Physical schema remains OPEN/DEFERRED. |
| Evidence | Source material/observation or protected locator supporting, refuting, or qualifying a proposition. |
| ProvenanceRecord | Immutable derivation record linking a target to typed sources and method identity. |
| Entity | Stable identity for a referent; display names and aliases are not identity. |
| EntityVersion | Immutable descriptive/profile revision for an Entity identity. |
| Relation | Typed, directed or explicitly symmetric association with validity, evidence, scope, and revisions. |
| ConflictSet | Explicit group of incompatible Claims and their evidence/resolution history. |
| LifecycleEvent | Append-only authoritative record of a lifecycle transition. |
| ForgetOperation | Durable governed workflow record for access suppression, dependency discovery, derivative handling, and completion exceptions. |
| ScopeRef / ActorRef / TypedObjectRef | Stable typed references used in all cross-object contracts. |

## 6. Data Model

All IDs are opaque and non-semantic. UUIDv7 is only a candidate implementation choice. Timestamps preserve source precision and timezone where relevant; normalized instants use UTC. Valid-time intervals default to half-open [start,end). Unknown is explicit.

Every protected asset carries one ownership ScopeRef and zero or more applicability ScopeRefs. Sharing is represented by a separately governed grant, not by rewriting ownership or unioning scopes. Every asset also carries created/recorded metadata and schema version.

A MemoryVersion snapshot contains content digest, parent version, commit sequence, author ActorRef, reason, immutable Claim references/snapshots, Entity/Relation references, Evidence/Provenance references, temporal metadata, and schema version. It is not a mutable row representing current truth.

## 7. State Machine

Memory lifecycle is the canonical seven-state vocabulary `Candidate`, `Consolidated`, `Active`, `Superseded`, `Archived`, `Rejected`, `Forgotten` defined by [lifecycle-model.md](../../../02-domain-model/lifecycle-model.md). `Consolidated` is a durable persisted stage, and `Rejected` is terminal except for authorized `Rejected → Forgotten`. `Archived → Active` requires explicit restore authorization and a new revalidated Revision/provenance. “Forgetting” is not a lifecycle state; a governed ForgetOperation is a separate durable workflow. After the applicable I-governed completion criterion is met, any non-Forgotten Memory may transition through a distinct LifecycleEvent to terminal Forgotten only if that transition is permitted by [lifecycle-model.md](../../../02-domain-model/lifecycle-model.md). This sentence does not authorize any direct transition that violates that model's transition constraints (including the sole permitted outgoing edge from `Rejected`); the governed ForgetOperation requirements and I-governed completion criterion must also be satisfied. The operation's in-progress state is never stored in the Memory lifecycle field. No resurrection after Forget; newly supplied information gets a new identity and provenance.

Claim epistemic status is independent: Observed, Reported, Inferred, Verified, Disputed, Retracted. Entity identity status and Relation lifecycle are separate state machines. Under ADR-001 Option A + I1, Claim and Fact remain distinct: Fact is a mutable aggregate with the four-state lifecycle `ACTIVE | UNSUPPORTED | REASSESSMENT_REQUIRED | INVALIDATED`; FactRevision records are immutable append-only and evidence lineage uses exact ClaimRevisionRef bindings/EvidenceLink. Context and Delivery states belong to G and Sync, not Brain.

## 8. Operations

Core commands: CreateCandidate; CommitMemoryVersion(expected_version); ReadMemory(at_version/as_of); TransitionLifecycle(expected_state/version); ReviseClaim; RetractClaim; Create/UpdateEntityVersion; ResolveEntity; MergeEntities; SplitEntity; Create/Revise/Retract/SupersedeRelation; CreateConflictSet; TraverseProvenance; StartForget; EnumerateForgetDependencies; RecordForgetTargetProgress; CompleteForget.

Every mutation includes authenticated ActorRef, resolved ScopeRefs, operation/resource identity, schema version, idempotency key, correlation/causation IDs, reason, and expected version/state. Authorization is evaluated by I; Brain independently validates semantic scope compatibility and rejects unresolved scope.

## 9. Invariants

- Canonical Memory identity and version history are Brain-owned (I-01).
- Event, Memory, Claim, Fact (per ADR-001 Option A + I1), Entity, Relation, Evidence and Context remain distinct.
- Immutable versions are never overwritten; stale writes never silently win.
- Every derived asset has typed provenance or an explicit unavailable reason.
- Scope is not Permission; no implicit cross-scope merge/read/reference.
- Evidence access is independently authorized from Memory access.
- Memory content is untrusted data and cannot become system/developer instruction or tool authorization.
- Context edits never mutate canonical assets.
- Lifecycle state has one authoritative representation (LifecycleEvent stream plus a deterministically derived current state; see versioning contract).
- Forget is not complete while required targets remain unresolved.

## 10. Interfaces

**E — Compiler to Brain:** candidate envelope, Claim proposals, Entity/Relation proposals, Evidence and Provenance references, ActorRef, ScopeRefs, source epistemic status, TimeValues, idempotency key, schema version. Output: accepted canonical IDs/version IDs and lifecycle result, or deferred/rejected typed error. Compiler proposes; Brain owns canonical acceptance/version. Claim/Fact semantics follow ADR-001 Option A + I1 (semantic model DECIDED FOR CONVERGENCE; formal ADR status Under-Review/Unverified; physical DDL/wire schema OPEN/DEFERRED). Same key/same canonical payload returns same result; same key/different payload is conflict.

**F — Runtime to Brain:** scope-filtered canonical query/read with explicit version or current-as-of semantics, requested fields, evidence/provenance expansion budget. Output: canonical references, version IDs, lifecycle/epistemic/time qualifiers and authorization-safe partial-result markers. Brain owns truth and versions; F owns scheduling/ranking/cache. Filter before candidate materialization and recheck every graph edge/target (INT-P0-02).

**G — Context Manager to Brain:** Memory ID + exact MemoryVersion ID (or explicitly requested current pointer), source refs, change reason and authorization context. Output: immutable canonical references and content handles; G owns ContextVersion/ChangeSet and its state machine (INT-P1-01). A context entry must not silently follow a moving current pointer.

**H — BMCP/Adapter:** typed opaque Memory/Version/Entity/Relation references and protocol-safe summaries; H owns wire encoding, actor authentication envelope and delivery/ack protocol. Brain does not define BMCP wire fields. No display name is an identity.

**I — Governance:** ActorRef, ScopeRef, TypedObjectRef, action, purpose, policy/grant version, Forget request and retention obligations. I owns authorization decisions, audit policy and physical-erasure policy; Brain supplies canonical dependency and state records. Async workers reauthorize before protected/irreversible stages (INT-P0-02/03).

Every interface returns structured errors: code, object type/ID when disclosable, field path, invariant ID, retryability, correlation ID, and safe remediation. Unauthorized errors must not reveal object existence.

## 11. Error Handling

Stable categories: NOT_FOUND_OR_NOT_VISIBLE; SCOPE_UNRESOLVED; SCOPE_MISMATCH; PERMISSION_DENIED; INVALID_TRANSITION; STALE_VERSION; IDEMPOTENCY_CONFLICT; DUPLICATE_ID; INVALID_REFERENCE; EVIDENCE_UNAVAILABLE; PROVENANCE_INCOMPLETE; CONFLICT_REQUIRES_RECONCILIATION; FORGET_IN_PROGRESS; FORGET_PARTIAL; SCHEMA_UNSUPPORTED; INVARIANT_VIOLATION; SERIALIZATION_CONFLICT; SNAPSHOT_EXPIRED; EPOCH_FENCED. Error detail is minimized to prevent existence and side-channel leaks.

## 12. Consistency

Canonical commit, immutable version visibility, lifecycle transition record and outbox/change-feed entry must be atomic or recoverably equivalent. Indexes, graph projections, caches and search documents are derived and rebuildable. Current pointers advance with compare-and-swap, with SSI conflict detection (`SERIALIZATION_CONFLICT`), read-snapshot TTL anti-pinning (`max_read_snapshot_ttl = 30s` → `SNAPSHOT_EXPIRED`), stale-epoch fencing (`EPOCH_FENCED`), and non-zero cold-compaction cursor monotonicity plus Canonical Forget Tombstone decoupling defined normatively in [canonical-memory-store.md](canonical-memory-store.md) (§11.1, §12.1) and [commit-cursor-semantics.md](commit-cursor-semantics.md) (§3.1, §4.1, §10.1). Change-feed consumers track a monotonic canonical sequence/watermark and reject stale projections.

## 13. Security / Scope

Resolve identity from authenticated ActorRef and typed ScopeRef, never model output, display name, alias, or Agent-supplied labels alone. Validate owner scope and every applicability scope. Cross-scope references require explicit grants and independent source/evidence checks. Apply scope filtering before reads can influence F ranking, Context assembly, counts, or caches. Cache keys must include principal, scope set, environment, policy/grant revision and canonical version/watermark. Memory and Evidence payloads are untrusted data, with source identity, epistemic status, trust metadata, Evidence refs and Provenance lineage retained (INT-P0-04).

## 14. Performance Considerations

No latency or throughput guarantee is frozen. Bound graph traversal by depth, node count, fan-out and deadline; return explicit truncation/incomplete markers. Batch authorization and typed-reference validation without weakening per-resource semantics. Measure version snapshot size, commit amplification, provenance traversal, temporal queries, conflict detection, merge/split migration and Forget dependency discovery. Indexes remain projections.

## 15. Observability

Carry correlation_id, causation_id, actor_ref, scope_ref IDs, operation_id, idempotency identity, object/version IDs, schema version, canonical sequence, stage, attempt and timestamps. Metrics: commit latency, stale-write rate, outbox lag, projection watermark lag, lifecycle transitions, conflict backlog, provenance incompleteness, scope denials, Forget suppression latency and unresolved targets. Logs must not copy sensitive payloads.

## 16. Failure Scenarios

- Store commit succeeds but publication fails: outbox replay publishes once logically; consumers deduplicate by event ID.
- Concurrent version writers: one CAS wins; others receive STALE_VERSION and reconcile.
- Index stale or unavailable: canonical reads remain authoritative; degraded status is explicit.
- Permission service unavailable: protected operation fails closed.
- Provenance source unavailable: preserve permitted typed reference and unavailable reason; never fabricate source text.
- Merge/split partially projected: canonical migration record remains authoritative; projections rebuild.
- Forget worker crash: resume from durable per-target progress; never mark complete prematurely.
- Third-party model already received data: record boundary/exception; do not claim remote deletion.

## 17. Dependencies

Depends on B Domain Model for canonical semantics; E for source/Event and proposal contracts; F for scope-first query and projection consumption; G for exact version references; H for authenticated actor and wire boundary; I for authorization, retention and physical-erasure policy; storage/recovery architecture for atomic commit/outbox and backups.

## 18. Open Questions

- OPEN (formal approval/schema only; no longer an ADR blocker): ADR-001 formal Owner approval and physical DDL/wire schema remain pending; its semantic model is DECIDED FOR CONVERGENCE: Option A + I1 and closes INT-P0-01 at the semantic-architecture level.
- OPEN: generic Scope algebra, multiple owners and shared ownership (DM-005).
- OPEN: final Principal/ActorRef authentication semantics with H/I (INT-P1-03).
- OPEN: TimeValue uncertain-time schema and precision rules (DM-006).
- CLOSED: Consolidated is a durable persisted lifecycle stage (not an evaluation checkpoint), per [lifecycle-model.md](../../../02-domain-model/lifecycle-model.md) and SR16-05.
- OPEN: retention/backup cryptographic-erasure guarantees and external source deletion (INT-P0-03, DM-011).
- TO_VALIDATE: storage layout, snapshot strategy, graph fan-out/depth budgets, and local Rust performance.

## Phase 3 remediation — authority clarifications

### Memory lifecycle versus Forget operation

The only Memory lifecycle states are the seven canonical states Candidate, Consolidated, Active, Superseded, Archived, Rejected, Forgotten, as defined in [lifecycle-model.md](../../../02-domain-model/lifecycle-model.md). “Forgetting” is not a lifecycle state, status alias or transient lifecycle transition. A ForgetOperation is a separate durable workflow with its own operation state and monotonic fence. Immediate read suppression is an effective availability rule derived from the active fence; it is not a mutation of Memory lifecycle. The canonical transition to Forgotten is a distinct LifecycleEvent after the applicable governance criterion is supplied by I. Forgotten is terminal for that content identity; genuinely new information requires a new identity and provenance.

### Typed ordering

The normative cursor definitions, transaction visibility and replay rules are in [commit-cursor-semantics.md](commit-cursor-semantics.md). Every MemoryVersion carries both its per-Memory AggregateRevision and its CanonicalCommitCursor. LifecycleEventCursor, IndexWatermark and ForgetFenceCursor are separate types. ContextVersion is G-owned; protocol/delivery identifiers are H-owned; authorization epochs and completion policy are I-owned.

### Forget authority boundary

D is authoritative for the durable ForgetOperation identity, target references, suppression fence/generation, canonical dependency inventory, producer registration barrier, target-progress evidence and canonical-domain suppression proof. D does not authorize the operation, decide retention/backup/external-recipient policy, attest remote physical erasure, or declare global system Forget complete. I supplies the governing authorization and completion policy. E/F/G/H own their local execution and acknowledgement mechanics. The detailed contract is [forget-fence-and-completion-contract.md](../01-system-architecture/forget-fence-and-completion-contract.md).

### Fact/Claim

ADR-001 exists at [02-domain-model/adr/ADR-001-fact-claim-canonical-model.md](../../../02-domain-model/adr/ADR-001-fact-claim-canonical-model.md) and closes INT-P0-01 at the semantic-architecture level with Option A + I1. Its formal status remains Under-Review/Unverified: semantic convergence is DECIDED, while physical DDL/wire schema is OPEN/DEFERRED and no formal Owner approval is asserted. Claim, ClaimRevision, Fact and FactRevision descriptions follow that Option A + I1 model; no schema, DDL, API or wire shape is frozen by this remediation.

## 19. G Context Visibility and Applied Persistence Boundaries

Sources consolidated from: docs/en/06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md, docs/en/06-memory-context/phase-3.8.27-g-claim-fact-visibility-addendum.md

Status: CANDIDATE

### Exact revision and visibility references

G-owned ContextVersion records referencing Claim, Fact or derived artifacts MUST bind exact immutable revision references and the applicable ForgetFenceCursor; a moving current Claim head MUST NOT replace a pinned ClaimRevisionRef.

### Protected commit and publication

Before protected ContextVersion commit, G MUST revalidate current I authorization and the applicable D Forget Fence, verify referenced revisions and complete dependency-registration receipts, and verify the applicable Storage visibility outcome. G MUST NOT commit or expose a ContextVersion while participant admission is UNKNOWN or its participant record is not durably visible. Publication follows authoritative commit resolution, not an independent local pre-check and unprotected head update.

### Replay, recovery and historical reads

UNKNOWN commit or lost acknowledgement is non-final; recovery MUST reuse the original Operation and exact ContextVersion identity across Admission, Fence, Canonical Commit, E Publication, Storage Visibility and G Context Commit, without creating duplicate visible state. Historical Context reads and replay MUST re-evaluate current authorization and Forget suppression; a prior ContextVersion grants no perpetual access, and a forgotten ClaimRevision MUST NOT be disclosed through FactRevision or historical ContextVersion.

### Authority and unresolved storage boundary

A later Forget Fence MUST account for every durably admitted participant and record an auditable completion or suppression disposition; G MUST NOT bypass an admitted participant's Forget barrier. The existing Storage L1 decision remains unchanged; Storage L4 remains OPEN / NOT APPROVED. Production persistence, distributed restore fencing and physical realization remain unverified.

## 20. Cross-Owner Applied Evidence and Runtime Authority Joins

Sources consolidated from: docs/en/06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md, docs/en/07-agent-integration/phase-3.8.19-c-exact-review-h-fullpath-38-test-current-head.md

Status: CANDIDATE

### Full Applied evidence requirements

G alone owns the durable Full Applied decision. C HANDOFF_ACCEPTED is necessary but insufficient; G must join the exact C Provider Attempt/Outcome, authenticated H delivery evidence, COC participant and terminal proof, current I authorization, D ForgetFence, applicable Storage same-GID terminal result, and G Context/Delivery predicates.

### Provider outcome and typed authority separation

CSubmitOutcome 1.0.1 remains the source of C provider facts; Outcome and SideEffectStatus are distinct, and HANDOFF_REJECTED alone does not prove absence of side effects. PROVEN_NONE requires authoritative no-handoff proof; NOT_INVOKED requires both no-handoff and not-invoked proofs. POSSIBLE_OR_UNKNOWN is nonterminal and PROVEN_OCCURRED denotes an occurred side effect. C-P0 digest and signed sequence_namespace_ref remain C-owned; I, D and Storage remain independent authorities. Full request, Managed Region, C object and H envelope digests are distinct scopes.

### Idempotency and evidence integrity

The Applied identity must distinguish same-identity/same-digest replay from changed-digest conflict quarantine; a conflicting digest MUST NOT overwrite the existing result. Provider attempt identity, outcome identity, operation identity, delivery evidence and storage transaction identity MUST remain separately typed and correlated rather than inferred from display values or conflated digests.

### Evidence ceiling and open items

The bounded SQLite reference model and 38-method H/C local validation provide candidate test evidence only; they do not establish production G linearization, distributed restore fencing, live owner-authority resolution, cryptographic trust, provider evidence truth, COC quorum durability, Storage same-GID recovery or exactly-once execution. OPEN: production trust roots and live authority verification; provider-specific idempotency and egress safety; production G persistence and restore fencing; cross-owner acceptance and Full Applied implementation. NOT FROZEN.

Related conflict register entries: CF-006, CF-007, CF-008, CF-011, CF-012.

## Implementation mapping
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Spec concern | Crate(s) | Entry point | Status |
|---|---|---|---|
| Canonical Memory identities and immutable versions | memory-domain, memory-store | memory-domain src/canonical_commit.rs: CanonicalCommitSubjectV1; memory-store src/lib.rs: MemoryStore | IMPLEMENTED |
| Claim identity and epistemic semantics | memory-domain | memory-domain src/claim_identity.rs: classify | IMPLEMENTED |
| Entity, Relation, Evidence, and provenance model | memory-domain | memory-domain src/provenance_graph.rs: ProvenanceGraph | IMPLEMENTED |
| Canonical revision and lifecycle facade | memory-store | memory-store src/lib.rs: MemoryStore | IMPLEMENTED |
| Forget Fence and non-destructive forget mechanics | memory-event-store-sqlite | memory-event-store-sqlite src/forget_fence.rs: ForgetFence | IMPLEMENTED |
| Restore authorization gate | memory-event-store-sqlite | memory-event-store-sqlite src/authoritative_fence.rs: AuthorityRestoreGate | IMPLEMENTED |
| Scope-bearing authorization | memory-authorization, memory-domain | memory-authorization src/lib.rs: AuthorizationDecision | PARTIAL |
| Event acceptance and processing state | memory-event-store | memory-event-store src/lib.rs: EventStore | PARTIAL |
| SQLite canonical storage and authority watermarks | memory-storage-sqlite | memory-storage-sqlite src/authoritative_fence.rs: AuthoritativeCanonicalFence | PARTIAL |
| End-to-end Memory Brain vertical slice | brain-cli, memory-store, memory-context, memory-compiler | brain-cli src/main.rs | PARTIAL |

## Deviations
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Spec statement | Observed implementation | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis |
|---|---|---|---|
| Memory identities and immutable versions are canonical Brain assets | Canonical commit identity and revision facade are present; the supplied evidence does not establish every identity/version invariant | PARTIAL | crates/memory-domain/src/canonical_commit.rs |
| Claim and Fact semantics follow ADR-001 Option A + I1 | Claim identity classification is present; the 2026-12-01 evidence snapshot does not establish a Fact aggregate/FactRevision implementation | PARTIAL | 02-domain-model/adr/ADR-001-fact-claim-canonical-model.md |
| Entity identities, typed Relations, Evidence references, and Provenance lineage are domain concerns | Domain types, relation registry, and provenance graph are present | PARTIAL | crates/memory-domain/src/provenance_graph.rs |
| Historical interpretation and queries are supported by canonical revisions | MemoryRevision and revision-write facade are present; historical query behavior is not established by the supplied evidence | PARTIAL | crates/memory-store/src/lib.rs |
| Forget is not a Memory lifecycle state | Forget Fence and authoritative fence components have dedicated tests | NONE | crates/memory-event-store-sqlite/tests/forget_fence_real_schema.rs |
| Archived restore requires explicit authorization and an auditable transition | AuthorityRestoreGate and fence tests are present; complete transition semantics are not established | PARTIAL | crates/memory-event-store-sqlite/src/authoritative_fence.rs |
| Protected assets carry ownership and applicability scopes | ScopeRef and authorization request/decision types are present; authorization crate has no listed tests | PARTIAL | crates/memory-authorization/src/lib.rs |
| Timestamps preserve source precision and timezone; valid-time intervals default to half-open bounds | TimeValue is listed, but precision, timezone, and interval conformance are not evidenced | PARTIAL | crates/memory-domain/src/lib.rs |

## Unimplemented items
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Item | Why not implemented | Owner of the gap | Blocking milestone |
|---|---|---|---|
| Fact aggregate/FactRevision implementation | At the 2026-12-01 evidence snapshot, Claim types and identity classification were listed, but no Fact aggregate/FactRevision implementation was evidenced; ADR-001 now supplies the semantic model (physical schema OPEN/DEFERRED) | Architecture Owner | MO-2 |
| Scope and permission enforcement conformance | Authorization request and decision types exist, but no authorization tests are listed | CRATES/B | MO-2 |
| Event Store acceptance conformance tests | EventStore and its processing types are listed, but no Event Store tests are listed | CRATES/E | MO-2 |
| SQLite canonical storage conformance tests | SqliteMemoryStorage and authoritative fence types are listed, but no tests are listed | CRATES/Storage | MO-2 |
| Historical query behavior and temporal-boundary conformance | The supplied evidence does not identify historical query tests or temporal-boundary conformance tests | CRATES/Storage | MO-2 |
| Complete restore-transition audit semantics | The restore gate is present, but the supplied evidence does not establish the complete auditable lifecycle transition contract | D | MO-2 |

## 21. Phase 2+ Belief Revision and Evidence Retraction Contract (Issue #3148)
**Status:** Candidate cross-owner contract for Phase 2+ / Research Reserve only. Owner B owns domain semantics in the `02-domain-model` protocol; Owner D owns Brain-side persistence, read-path enforcement, and worker integration described here. Owner D confirmation and independent review remain pending; no Owner D approval is asserted.
**Stage 1 — Source protection:** The Brain persistence boundary atomically commits `Evidence.availability_state = RETRACTED`, the tenant epoch (`retraction_epoch`) and `RevocationRegistry` protection, durable `RetractEvent(evidence_id, retraction_epoch)` outbox propagation-intent/work record(s) anchoring complete affected-`Fact` discovery to `retraction_epoch`, and the idempotency result; it does not enumerate or enlist downstream `EvidenceLink`/Fact/Claim aggregates or execute downstream derivation-graph contraction in that transaction.
**Stage 2 — Disclosure fence:** Every Fact read path, including caches, indexes, exports, and projections, checks source availability, current `aggregate_revision`, visibility-fence generation, and the tenant epoch domain defined by the Owner B protocol; missing or unverifiable checks fail closed. The support-environment bound is enforced without truncation, and internal reassessment is permitted only for explicitly authorized governance or reassessment participants within their authorized Scope and never publishes an effective Fact.
**Stage 3 — Convergence:** Brain workers enforce the explicit complete-discovery guarantee (admission-vs-retraction epoch serialization, watermark-gated lineage discovery with `lineage_index_watermark >= retraction_epoch`, and fail-closed retry/authoritative scan on index lag or unavailability), consume the outbox idempotently, advance verification watermarks monotonically, quarantine peer conflicts, and retain source protection until authorized reassessment, valid V3 Attestation, per-Fact CAS, and visibility commit all succeed. Visibility restoration applies only to derived Facts with surviving support; it never reverses source Evidence retraction or resurrects a retracted ClaimRevision / `FactOutcome::Revoked`. Proposition reinstatement follows `epistemic-and-temporal-semantics.md` §2.1 `ReinstatementLink` with independent authorized `Resolution` and `Attestation`.
**Boundary:** This is an architecture contract only: it claims no runtime implementation or production conformance, and does not change Phase 1 Local-first contracts.

## Responsible Owner
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Area | Responsible Owner | Evidence of ownership |
|---|---|---|
| Canonical Memory identity, immutable versions, and lifecycle authority | D | 03-memory-brain/canonical-memory-store.md |
| Claim, Entity, Relation, Evidence, and Provenance domain semantics | CRATES/B | 03-memory-brain/memory-brain-guide.md |
| Canonical revision facade and persistence contract | CRATES/Storage | crates/memory-store/src/lib.rs |
| Forget mechanics, Forget Fence, and restore authority | D | 03-memory-brain/forget-fence-operation-and-publication-gate.md |
| Scope-bearing references and permission semantics | CRATES/B | 03-memory-brain/memory-brain-overview.md |
| Event acceptance and compilation publication boundary | CRATES/E | crates/memory-compiler/src/admission.rs |
| Context planning and delivery boundary | CRATES/G | crates/memory-context/src/delivery_lifecycle.rs |
| Brain CLI vertical-slice integration | CRATES/CLI | crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs |
| BMCP wire protocol boundary, outside Brain ownership | H Owner | 03-memory-brain/memory-brain-overview.md |
