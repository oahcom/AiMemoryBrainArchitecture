---
document_metadata:
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "aa55ab3764ab0536e2b7f90729bc805fc604fbac8b170ba6eedf969dca3c9a17"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/context-versioning.md"
    zh-CN: "docs/zh-CN/06-memory-context/context-versioning.md"
  steward: "Architecture Governance"
---


# Context Versioning and Change Sets

- Source: [Normative source specification](../../../06-memory-context/context-versioning.md)
- Source revision: 3e43e8d2c37b4ad60b90ac91e31fbc9148250e53

**Status:** DECIDED invariants and `ContextSnapshotCanonicalization-V1` profile; CANDIDATE Transport/Wire Encoding
**Owner:** Session G  
**Related:** INT-P1-01, INT-P1-05, C review P2-05/P2-06

Requirement IDs `CV-01`..`CV-48` are stable references for the 48 MUST
occurrences in this document. They are labels only; the normative text is
unchanged. Other documents SHOULD cite `CV-nn` rather than a section number,
because section numbers drift.

<!-- BILINGUAL-MIRROR-BOUNDARY: normative sections below align section-by-section with the root and zh-CN counterparts. -->

## 1. Guarantees

A Context Version is immutable and identifies one complete desired managed-region state. Each Context has one authoritative monotonically increasing sequence. Every committed Change Set identifies Base Version and Target Version. Concurrent mutations cannot silently overwrite; commit uses CAS or equivalent per-Context serialization. Snapshot and Delta represent the same target state; Delta is not independently authoritative. Adapter Applied is separate from Context head.

## 2. Context Version Object

| Field | Meaning |
|---|---|
| context_version_id | Globally unique opaque immutable version ID |
| context_id | Owning Context |
| sequence | Monotonic per-Context integer; never reused |
| parent_version_id | Immediate prior version; null only for genesis |
| snapshot_ref / snapshot_hash | Immutable complete entry snapshot and canonical digest |
| schema_version | Context domain schema |
| scope_fingerprint | Non-reversible binding to resolved Scope/identity/policy epoch |
| canonical_watermarks | Per-source/partition canonical revision watermark |
| policy_epoch | Authorization/policy epoch used at commit |
| committed_change_set_id | Change Set that created this version |
| committed_at | Brain commit time |
| actor_ref / reason | Authenticated principal/service and rationale |
| entry_count / budget_summary | Reproducible aggregate metadata |

Snapshot contains complete ordered Entry state and required membership tombstones. Payloads remain immutable refs or governed projections; permissions are rechecked at every use.

## 3. ContextEntry Version

An Entry is versioned inside each immutable Context Version. Stable identity is scoped to Context; each appearance has an entry revision:
- entry_id, context_id;
- memory_id and exact memory_version (never implicit latest);
- rendering_ref/projection_schema_version;
- tier, priority, position;
- activation_reason and activation_correlation_refs;
- epistemic_status, lifecycle_state, trust and classification;
- source_refs/evidence_refs (typed and permission-checked);
- content_hash, token_estimate, byte_size;
- activated_at, expires_at, valid_time;
- entry_revision, created_by_change_set_id, last_changed_by_change_set_id;
- entry_state and invalidation_reason.

A version pin prevents silent content drift but does not override retraction, Forget or permission revocation.

## 4. ContextChangeSet Object

| Field | Meaning |
|---|---|
| change_set_id | Unique immutable mutation request ID |
| context_id | Target Context |
| base_version | Exact expected Context Version |
| target_version | Allocated only after successful commit |
| operations | Ordered typed operations with stable operation IDs |
| reason | Trigger/business rationale, not arbitrary instruction |
| actor_ref | Authenticated caller/service |
| created_at | Request creation time |
| idempotency_key | Scoped retry identity |
| payload_hash | Hash of normalized request |
| policy_epoch | Authorization epoch checked |
| status | Prepared, Committed, Rejected, Conflict or Aborted |
| correlation_id / causation_id | Cross-system trace linkage |
| result_ref | Immutable operation result/diagnostics |

Target Version is absent before commit; callers cannot guess it from Base+1.

## 5. MemoryContext required object

Required fields: context_id, scope, agent_instance_id, task_id, environment_id, context_version, applied_version, status, budget, created_at, updated_at, expires_at.

Required semantic extensions: agent_id, session_id, principal_scope_ref, project_scope_ref, purpose/profile, schema_version, policy_epoch, canonical_watermarks, last_reconciled_at.

The applied_version field is only a convenience projection. Authoritative application history is per ContextDelivery/Adapter/Context Session/Inference Request; one Context may have multiple consumers at different versions.

## 6. ContextDelivery required object

Required fields: delivery_id, context_id, change_set_id, base_version, target_version, status, timestamps and error.

Semantic extensions: adapter_id, agent_instance_id, agent_context_session_id, inference_request_id, capability_epoch/tier, applied_coverage, managed_region_hash, final_request_hash or privacy-safe attestation ref, boundary_id/timestamp, correlation_id, forget_clear_state and application authorization epoch.

Applied requires explicit Adapter confirmation that the exact target version is completely materialized in the controlled managed region and that this region belongs to the final request submitted to inference runtime. **CV-01, CV-02** — If Adapter cannot observe that final request boundary, it MUST report Unknown or lower capability; it MUST NOT claim Tier 1. A digest is insufficient unless H/C define canonicalization, capture and correlation.

## 7. Snapshot and Delta

- **Snapshot:** complete desired state at Target Version. Required for genesis, gap recovery, unknown base, capability change or unsafe Delta reconciliation. Every canonical reference still requires current authorization.
- **Delta:** ordered operations from exact Base to Target, with base/target hashes, operation IDs and schema version. Apply atomically; duplicate Delivery ID returns prior outcome. Base mismatch rejects and requests Snapshot.
- Delta is not best effort: unknown operation, missing entry, hash mismatch or authorization failure rejects the whole update by default.
- Replaying a Change Set into a different head requires re-planning and a new Change Set, not blind replay.

### 7.1 Deterministic Delta-to-Full-Snapshot Fallback and Retention Window (Issue #3200)

Delta replay MUST fall back to a **Full Snapshot** whenever the logical OR of six explicit predicates evaluates true, evaluated in deterministic short-circuit order:

`Fallback = C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)`

| Order | Predicate | Metric & Unit | Boundary | Fail-Closed Behavior |
|---|---|---|---|---|
| 1 | `C_fence` | Active `ForgetFence` or `PermissionEpoch` revocation intersecting base or any retained Delta lineage | Boolean (`true` on match or unknown authority) | **Immediate Delta truncation and Full-Snapshot fallback**; no retained Delta may cross a `ForgetFence` |
| 2 | `C_integrity` | Base/target `snapshot_hash` verification, operation ID continuity, canonical digest profile check | Any hash/profile mismatch or corrupt/missing op | Reject Delta chain; require Full Snapshot |
| 3 | `C_schema` | Delta schema version and canonicalization profile compatibility | Unknown or incompatible schema/profile | Reject Delta chain; require Full Snapshot |
| 4 | `C_span(>50)` | Version span `target_sequence - base_sequence` (integer versions) | Strictly `> 50` | Emit Full Snapshot instead of replaying >50 Deltas |
| 5 | `C_bytes(>=0.70)` | `sum(delta_serialized_bytes) / full_snapshot_serialized_bytes` (ratio; `full_snapshot_serialized_bytes == 0` fails closed to `true`) | `>= 0.70` | Emit Full Snapshot when Delta chain reaches ≥70% of full size |
| 6 | `C_replay(>50ms)` | Measured or budget-estimated Delta replay latency (milliseconds) | Strictly `> 50` ms | Emit Full Snapshot when replay exceeds 50ms budget |

- **Three-dimensional Delta retention window (earliest applicable limit wins):** retain per-Context Deltas up to **100 entries**, **24 hours** from commit timestamp, and **`max(4 * full_snapshot_bytes, 16 MiB)`** cumulative serialized bytes. A `ForgetFence` truncates affected Deltas immediately and overrides all retention limits.
- **Linkage, replay watermark, and atomic switch:** each Delta/Snapshot linkage pins `(base_version_id, target_version_id, base_snapshot_hash, target_snapshot_hash, replay_watermark, forget_fence_cursor)`. Replay MUST verify `Exact Base Snapshot -> Apply Ordered Operations -> Recompute SHA-256 == target_snapshot_hash` before advancing the visible head via atomic CAS; any mismatch or unverifiable fence fails closed with zero partial visibility.
- **Acceptance gate (`GATE-CTX-03`):** boundary tests MUST cover all six OR predicates (`>50` spans, `>=0.70` bytes, `>50ms` replay, schema, integrity, fence), the `100-entry / 24h / max(4xSnapshot, 16MiB)` retention caps, and immediate `ForgetFence` truncation with zero cross-fence Delta.

## 8. CAS, concurrency and idempotency

Recommended initial policy: serialize commits per Context, with CAS on Base Version as a defensive check.

1. Normalize request and compute payload hash.
2. Resolve idempotency key within principal + context + operation family/retention window.
3. Existing key + same hash returns original result/Target Version.
4. Existing key + different hash returns IDEMPOTENCY_KEY_REUSE.
5. Verify current head equals Base Version; else BASE_VERSION_MISMATCH and re-read/replan.
6. Validate all operations against one staged snapshot.
7. Atomically commit Change Set, immutable Version, audit and outbox.
8. Advance head once; no partial commit.

No automatic or implicit merge is assumed. **SSOT-4 Concurrency Commit Ruling (Issue `#4245`):** **`STRICT_CAS_REJECT` (`max_retries = 0`) is the sole default and Phase 1 mandatory commit mode** — whenever current head differs from `Base Version`, the commit MUST fail closed immediately with `BASE_VERSION_MISMATCH` (provisional `#3116` family: `VERSION_CONFLICT` / `CAS_CONFLICT_ABORT`) and require caller re-read/re-plan. Bounded server-side disjoint three-way reconciliation (`EXPLICIT_DISJOINT_RECONCILE`, `max_retries > 0`, `RECONCILE_CONFLICT_RETRY` in `06-memory-context/context-version-contract-convergence.md` Commit 1 §4) is **strictly opt-in** (disabled by default; never an implicit merge or silent auto-rebase) and permitted ONLY when explicitly negotiated by policy and caller contract under formal slot disjointness `D_head ⊥ D_req`, unchanged `ForgetFence`, and zero `pinned_set`/budget conflict.

## 9. Delivery lifecycle and late acknowledgements

The sole authoritative Delivery Lifecycle State Machine, legal transition table, `Unknown` convergence semantics, `TerminalConflict` fail-closed override, and retirement of legacy fragmented definitions are defined in **§14.2** (Issue #3144). Summary path: `Prepared -> Dispatched -> Received -> Accepted -> Applied` (terminal alternatives: `Rejected`, `Expired`, `Superseded`; non-terminal uncertainty: `Unknown`; read-only conflict override: `TerminalConflict`). Timeout is `Unknown`, never `Rejected` or `Applied`. Late `Applied` for a superseded version is historical evidence only and cannot roll desired head backward.

## 10. Rollback, supersede and replay

Committed versions are never mutated/deleted to roll back. Rollback is a new compensating Change Set after reauthorization/current canonical validation. Supersede creates a new version and marks obsolete undelivered deliveries Superseded. Replay rebuilds the chain from snapshots/Change Sets/audit/outbox; it never reuses stale authorization or bypasses Forget tombstones.

## 11. Applied coverage

- **Full:** complete target version in managed region; exact final request boundary observed; request/session/capability correlation valid.
- **Partial:** identified subset applied; never equivalent to full-version Applied.
- **Bypassed:** inference proceeded without Brain-managed region or used unmanaged fallback.
- **Unknown:** insufficient visibility, timeout, lost evidence, offline Adapter or ambiguous boundary.

Only Full may set Delivery status Applied under strict semantics. Partial/Bypassed/Unknown are non-Applied coverage outcomes. Applied does not establish model attention or use.

## 12. Decision register

- **DECIDED:** immutable versions, monotonic sequence, one authoritative head, explicit base/target, CAS/serialization, atomic Change Set, replayable audit.
- **DECIDED:** Applied ties delivery + session + request + capability epoch + final boundary proof.
- **CANDIDATE:** serialized writer per Context plus CAS.
- **DECIDED:** ordered SHA-256 `ContextSnapshotCanonicalization-V1` (Issue #3010; unordered FNV-1a draft rejected).
- **DECIDED:** single authoritative 8-state + `Unknown` + `TerminalConflict` delivery lifecycle state machine (§14.2, Issue #3144); conflicting draft `zz-draft-snapshot-hash-canonicalization.{en,zh-CN}.md` retired and removed.
- **DECIDED:** deterministic 6-condition OR Delta-to-Full-Snapshot fallback and 3D retention window (§7.1, Issue #3200).
- **TO_VALIDATE:** snapshot/delta size, retry retention and contention.
- **OPEN:** proof/digest fields (C/H); canonical revision watermark schema (D/E/F).

## 13. Phase 3.5 typed cursor, producer and attestation extensions

### 13.1 Typed cursor registry consumed by G

| Field/reference | Authority | Semantics and constraint |
|---|---|---|
| CanonicalCommitCursor | D | Commit ordering within one tenant/shard partition; not a cross-partition reconciliation watermark |
| ForgetFenceCursor | D | Opaque tuple identifying ForgetOperation, fence generation and target-set digest |
| ProducerRegistrationSequence / ProducerRegistrationHighWater | D | D producer work ledger admission order and per-operation barrier cutoff |
| ProducerRegistryVersion | D | Version of enabled producer classes |
| PermissionEpoch | I | Opaque policy-domain authorization/revocation epoch with currentness validation |
| ProducerDomainInventoryEpoch | I | Global producer/recipient inventory revision |
| TargetInventorySeal / TargetId | I | Immutable inventory seal and stable target identity; G never creates either |
| IndexWatermark | F, per index and partition | Contiguous canonical publication coverage for that exact partition |
| ContextVersion sequence | G, per Context | Desired Context state ordering only |
| DeliveryId / DeliveryAttemptId | G | Logical delivery identity and distinct attempt identity |
| CapabilityEpoch | H | Adapter instance capability/proof epoch |
| InferenceRequestId / FinalRequestBoundaryId | C/H | Actual final request and boundary evidence |

These values are opaque, typed and authority-scoped. No arithmetic, max(), comparison or cursor substitution across namespaces is valid. In particular, F's maximum partition watermark cannot stand in for a vector of per-partition watermarks, D's ProducerRegistrationHighWater cannot stand in for CanonicalCommitCursor, and I's inventory epoch cannot stand in for D's per-Forget work barrier.

### 13.2 Producer work and artifact publication fields

For derivative-capable G work, retain:
- producer_class_id and producer_registry_version;
- producer_work_item_id and canonical_request_digest;
- registration_receipt_ref and producer_registration_sequence;
- attempt_id / lease_id and derivation_run_id where applicable;
- source_memory_refs with exact MemoryVersionRefs and transitive lineage digest/ref;
- scope_refs and context_id;
- observed_forget_fence_cursor and canonical_commit_cursor;
- permission_epoch and authorization_decision_ref;
- derived_artifact_ref/version, dependency_registration_receipt_refs;
- publication_operation_id/receipt_ref and visibility disposition;
- complete/unknown dependency and terminal-work disposition.

G's producer work registration precedes queueing, leasing, protected source dereference and execution. Retry preserves WorkItemId/digest. D's semantic operation receipts are owner-controlled; this document does not invent their wire or storage schema.

### 13.3 Protected visibility and storage atomicity

#### Normative source and lineage

This section is the canonical root-level normative
source for G Claim/Fact protected visibility.

The bilingual EN/ZH Claim/Fact Context Visibility
Addendum is merged into this section. Its normative
requirements are not an independent competing
protocol.

**CV-03** — The paired EN/ZH documents MUST remain synchronized
with this section. If textual drift occurs, this
root section controls until the paired documents
are corrected.

Lineage: the merged requirements originate from
the Phase 3.8.27 G Claim/Fact Context Visibility
Addendum and the AID-2026-014 R5 correction.

#### 1. Ownership and exact references

The logical Context commit remains G-owned and
creates one immutable ContextVersion.

**CV-04** — A ContextVersion referencing ClaimRevision,
FactRevision or derived artifacts MUST bind exact
immutable revision references and the applicable
ForgetFenceCursor.

**CV-05** — G MUST NOT substitute a current Claim head for
a pinned ClaimRevisionRef.

#### 2. Required protected ordering

The shared protected publication order is:

1. Resolve authorization and Scope.
2. Evaluate D Forget Fence and perform Producer
   Admission under the serialized admission boundary.
3. Durably register the complete dependency set.
4. Stage E artifacts privately.
5. Commit canonical ClaimRevision/FactRevision.
6. Associate dependency registration and
   Publication Intent with the committed revisions.
7. Complete E publication idempotently.
8. Advance Storage visibility only after required
   canonical and dependency evidence is confirmed.
9. Commit G ContextVersion using exact canonical
   revision references.
10. Mark logical completion only after all
    required visibility conditions are satisfied.

#### 3. T17 — Fence-first

**CV-06** — If a Forget Fence linearizes before Producer
Admission, the affected work MUST NOT be admitted.

No staging, canonical commit, publication intent,
E publication or Storage visibility transition
may bypass the Fence decision.

#### 4. T18 — Participant-first

**CV-07** — Once Producer Admission successfully linearizes,
the exact operation MUST be durably recorded
as an authoritative participant.

**CV-08** — Successful Producer Admission and durable recording of
the exact admitted participant MUST form one indivisible
operation under the authoritative serialized
Fence/Admission boundary.

**CV-09** — A subsequent Forget Fence MUST NOT linearize or complete
its participant-barrier evaluation until the admitted
participant record is durably visible to that barrier.

**CV-10** — Participant recording failure MUST prevent Admission
from reporting success.

**CV-11** — A Fence MUST NOT ignore an admitted operation whose
participant recording is incomplete or unresolved.

**CV-12** — UNKNOWN MUST remain non-final.

**CV-13** — Recovery MUST use the original Operation identity.

**CV-14** — The Fence MUST record an auditable completion or
suppression disposition for every admitted participant.

The six-component protected publication failure
matrix in D memory-versioning.md §16.1 is normative
for G ContextVersion commits derived from
protected Claim/Fact content.

**CV-15** — G MUST NOT commit or expose a ContextVersion
before the corresponding participant-barrier
and Storage visibility conditions are resolved.

**CV-16** — A later Forget Fence MUST NOT silently skip,
erase or misclassify that participant.

**CV-17** — The Fence/Admission barrier MUST account for
the participant and preserve its exact identity,
dependency closure and auditable disposition.

**CV-18** — The final completion or suppression decision
MUST follow the declared Forget policy.

**CV-19** — UNKNOWN MUST remain non-final until the
authoritative outcome is resolved.

#### Second-stage Admission rejection and protected ContextVersion visibility

**CV-20** — When PublicationParticipant Admission has not successfully linearized against the authoritative ForgetFence/Admission ordering anchor, G MUST NOT commit or publish the corresponding ContextVersion as a visible result of that publication.

**CV-21** — Successful Producer Admission MUST NOT be treated as evidence of successful PublicationParticipant Admission. **CV-22** — G MUST independently establish the successful second-stage Admission of the exact PublicationParticipant bound to the applicable StorageVisibilityParticipantRef and publication tuple identity before committing or publishing a corresponding visible ContextVersion.

**CV-23** — Any ContextVersion already committed that references a
publication object for which second-stage Admission did not
successfully occur MUST receive the applicable terminal
disposition specified by the Forget terminal-state ×
component disposition matrix in D memory-versioning.md
§16.1, which covers four Forget terminal states across
seven logical components. **CV-24, CV-25, CV-26** — The disposition of the
corresponding G Context Commit MUST be consistent with
the applicable Forget terminal state: under Failed and
Cancelled, G MUST NOT commit the ContextVersion; under
CompletedWithPolicyException, G MAY commit the ContextVersion
only when the exception has received named approval and
all applicable preconditions are satisfied; under Completed,
G MUST satisfy the complete-completion requirements before
committing the ContextVersion. **CV-27** — G MUST NOT preserve or expose
that ContextVersion as a successful visible publication
merely because its canonical commit previously succeeded.

**CV-28** — Recovery and replay MUST reevaluate the authoritative second-stage Admission evidence, ForgetFence disposition and Storage visibility outcome at every read. **CV-29** — Historical ContextVersion commitment MUST NOT confer permanent visibility, bypass a subsequent ForgetFence disposition or substitute for the required successful second-stage Admission. **CV-30** — Missing, conflicting or UNKNOWN evidence MUST fail closed. **CV-31** — Until the authoritative terminal outcome and authorized visibility conditions are proven, the corresponding ContextVersion MUST remain non-visible.

**CV-32** — G MUST preserve the exact publication identity and its relationship to the corresponding Producer participant, PublicationParticipant, canonical dependency closure and terminal Forget disposition throughout commit, recovery, replay and read-time visibility evaluation.

**CV-33** — These requirements are an implementation-conformance gate under §16.1 and MUST NOT be interpreted as changing the admission ordering or participant-first requirements defined in §13.3.

#### 5. G protected commit requirements

**CV-34** — G MUST:

- Revalidate current I authorization.
- Revalidate the applicable D Forget Fence.
- Verify all referenced Claim/Fact revisions.
- Verify complete dependency-registration receipts.
- Verify exact Storage visibility outcome where
  the Context includes a published artifact.
- Commit the immutable ContextVersion through
  the protected visibility protocol.
- Publish only after authoritative commit resolution.

**CV-35** — G MUST NOT expose a new ContextVersion based only
on a local pre-check followed by an independent,
unprotected head update.

#### 6. Historical visibility

A ContextVersion committed before a later Forget
does not grant perpetual access.

**CV-36** — Historical Context reads and replay MUST
re-evaluate current authorization and Forget
suppression.

**CV-37** — A forgotten ClaimRevision MUST NOT be disclosed
through an existing FactRevision or historical
ContextVersion.

#### 7. UNKNOWN and recovery

**CV-38** — UNKNOWN commit or lost acknowledgement MUST
remain non-final.

**CV-39** — Recovery MUST resolve the same operation and
exact ContextVersion identity.

No retry may create duplicate visible
ContextVersion state.

**CV-40** — Recovery MUST reconcile Fence, Admission,
dependency registration, canonical commit,
E publication, Storage visibility and G state.

**CV-41** — Recovery MUST NOT manufacture a successful
terminal state from missing evidence.

#### 8. Physical realization gate

**CV-42** — The physical transaction/CAS or equivalent
recoverable prepare/commit realization spanning
G visibility and D's final gate MUST be specified
and independently proven by D and Storage/
Consistency before public visibility is enabled.

**CV-43** — Until that proof exists, G may stage privately
but MUST NOT expose the artifact, advance the
public head or send a delivery.

This is an implementation-conformance gate,
not an unresolved normative ordering choice.

This section does not claim that an API or
production implementation already exists.

#### 9. Storage boundary

The existing Storage L1 decision remains unchanged.

This protocol defines logical ordering, protected
publication and observable consistency.

It does not select or approve a physical database,
deployment topology, HA/PITR strategy or Storage
L4 design.

Storage L4 remains OPEN / NOT APPROVED.

### 13.4 Applied attestation evidence

G Delivery records consume H evidence stages separately: DELIVERED (transport endpoint receipt), MANAGED_REGION_MATERIALIZED (local region postcondition) and FINAL_REQUEST_SUBMITTED (exact immutable request crossed the trusted handoff boundary). EXECUTION_STARTED is later runtime lifecycle evidence and is not required to define Applied.

Full Applied requires C's final-request predicates and an H evidence record binding all of:
- exact ContextRef and immutable target ContextVersion;
- stable DeliveryId and unique DeliveryAttemptId;
- authenticated Adapter Principal/Instance and Agent Principal/Agent/Instance;
- Runtime Instance/Session and exact InferenceRequestId;
- FinalRequestBoundaryId and verifiable final-submission evidence;
- ManagedRegion ID/revision/inventory and FULL coverage;
- CapabilityEpoch, current I PermissionEpoch/authorization decision;
- applicable D ForgetFenceCursor for all included source lineage;
- exact Managed Region digest plus versioned canonicalization/digest profile;
- protected-region integrity evidence and timestamp/anti-replay identity.

The digest is scoped to the declared managed region extracted from the final immutable request; it excludes System/Developer/User content, credentials and unrelated prompt content. A digest alone is not proof. Missing/stale/unverifiable fields force Partial, Bypassed or Unknown, never Full. Tier 2/3 cannot claim Full unless C's same final-boundary conformance predicates are demonstrably met; otherwise the Adapter reports its lower-tier coverage.

### 13.5 Delivery identity and state

DeliveryId is stable across retransmission of one logical delivery; DeliveryAttemptId is unique for each attempt. InferenceRequestId is unique per actual submitted inference invocation; a retry that creates a new inference invocation receives a new request ID and new final-submission evidence. ACK identity/digest is immutable; same identity plus same digest is idempotent, same identity plus different digest is conflict.

Delivery lifecycle follows the sole normative §14.2 state machine (retiring legacy `Delivered`): `Prepared`, `Dispatched`, `Received`, `Accepted`, `Applied`, `Rejected`, `Expired`, `Superseded`, `Unknown`, and `TerminalConflict`. `Unknown` represents timeout, crash, offline or ambiguous outcome; it is not success. A late `Applied` ACK MUST be fenced from mutating current Context or rolling the desired head backward, MUST be persisted as a raw immutable audit record (never silently discarded), and is accepted as valid historical `Applied` evidence ONLY when authenticated event time/sequence and authority ordering prove application occurred before invalidation (otherwise preserving `Unknown` per §14.2 `CV-47` / `PG4-03`).


## 14. Phase 3.5 — Normative invalidation and evidence alignment

### 14.1 Context invalidation matrix

The matrix distinguishes logical eligibility from immutable audit retention. **CV-44** — “Invalidate” means the object MUST NOT be used to plan, deliver, replay or apply protected content; it does not mean the historical record is physically erased.

| Trigger | ContextEntry | ContextVersion / Snapshot | Delta | Delivery / Pending Delivery | Applied Context Reference |
|---|---|---|---|---|---|
| D ForgetFence covers source or transitive lineage | Immediately deny/tombstone matching entry; no new inclusion | Any version whose snapshot contains affected lineage becomes non-serving; retain only governed non-reconstructive audit metadata | Any delta adding/updating/reordering a covered entry is invalid for apply; reject replay | `Prepared`/`Dispatched`/`Received`/`Accepted` attempts (retiring legacy `Delivered`) become `Superseded` or `Rejected`/Cancelled where supported; no further apply; already-submitted outcome remains historical | Mark Invalidated for current use; retain historical attestation, never current |
| I PermissionEpoch revocation/denial or epoch gap | Block affected entry and all protected dereference; do not infer canonical Forget | Version may remain structurally valid but is unauthorized/non-serving under old epoch; rebuild only after fresh authorization | Reject until current authorization and exact base are re-established | Pending attempt is cancelled/superseded; offline/unknown remains Unknown, never Applied | Mark AuthorizationStale/Unknown; old Applied evidence remains historical only |
| Canonical supersession/revision/retraction from D | Mark StaleRevision/Superseded/Retracted as authoritative result dictates; pin exact old ref, do not silently float to latest | Affected snapshot becomes stale for current planning; rebuild if successor is explicitly validated | Delta based on old source/version is invalid for apply; create new delta from current safe base | Pending delivery superseded; late ACK cannot make old target current | Mark Stale/Invalidated for current use; preserve historical proof |
| Scope change, scope retirement or binding mismatch | Block entry until exact ownership/applicability scopes re-resolve and authorize | Old scope fingerprint cannot authorize new scope; create new version after full reauthorization | Reject if scope fingerprint/base/recipient differs | Pending delivery cancelled/superseded; do not retarget an old delivery | Mark ScopeStale/Unknown; new session/target needs new attestation |
| F IndexWatermark lag, truncation or retrieval incompleteness | Existing exact refs must be checked against D/I; do not remove merely because absent from index | Mark source coverage Stale/ReconcileRequired; no completeness claim | No delta may infer deletion from omission | Do not publish a delivery whose correctness depends on incomplete candidate coverage | Applied history unchanged; current eligibility independently checked |
| Adapter capability/session/managed-region change | Entry may remain desired if still authorized | Version remains immutable; delivery package may require re-materialization | Re-negotiate/rebuild against exact current base and schema | Old attempt is not upgraded; new attempt uses current CapabilityEpoch | Old evidence remains bound to old session/region/CapabilityEpoch; new apply requires new evidence |
| Context Remove (G operation) | Membership tombstone in the new ContextVersion | Old version remains immutable; new version omits membership | Old delta/snapshot that re-adds it is rejected/superseded | Pending delivery containing removed membership is superseded | Historical Applied reference remains historical; it does not become Canonical Forget |

Rules:
1. Forget suppression and permission denial take effect before reconciliation work; no read/plan/edit/snapshot/delta/replay/delivery/apply path may wait for a new ContextVersion.
2. Canonical supersession and Scope change require exact owner resolution; G does not invent successor identity or broaden Scope.
3. A Context Remove changes only G membership. **CV-45** — It MUST NOT create a D ForgetOperation, advance a D ForgetFence, or be reported as canonical deletion.
4. Historical ContextVersion, ChangeSet, Delivery and ACK records are retained only under I policy and must not retain reconstructive forgotten plaintext.
5. A new safe ContextVersion is a new immutable version with a new sequence, parent=head observed at commit, freshly authorized exact refs, current typed authority vector and new dependency/publication receipts. Never mutate an old version or reset sequence.

### 14.2 Delivery state machine and evidence

This subsection is the **sole normative Delivery Lifecycle State Machine** across `06-memory-context` and `07-agent-integration` (Issue #3144). Logical `DeliveryId` identifies one desired delivery; `DeliveryAttemptId` identifies one transmission/application attempt; complete identity tuple is `(delivery_id, attempt_id, context_version_id)`. **CV-46** — A retry may reuse DeliveryId but MUST use a distinct attempt identity whenever a new attempt is created. A new `InferenceRequestId` is required for each actual inference invocation.

| State / Marker | Class | Entry condition / minimum evidence | Allowed next states | Forbidden interpretation |
|---|---|---|---|---|
| `Prepared` | Non-terminal | G `DeliveryIntent` and immutable target package staged privately; current I/D auth/fence, D dependency registration, and final visibility gate verified before send | `Dispatched`, `Rejected`, `Expired`, `Superseded`, `Unknown` | Not sent; not `Applied` |
| `Dispatched` | Non-terminal | H transport handoff record bound to `(delivery_id, attempt_id, context_version_id)` persisted (supersedes legacy `Delivered`) | `Received`, `Rejected`, `Expired`, `Superseded`, `Unknown` | Transport handoff only; not Adapter receipt or `Applied` |
| `Received` | Non-terminal | H/Adapter authenticated receipt bound to complete tuple | `Accepted`, `Rejected`, `Expired`, `Superseded`, `Unknown` | Receipt only; not validation or `Applied` |
| `Accepted` | Non-terminal | Adapter validated scope, version, capability, budget, operations + G independent boundary/evidence validation (maps Bug-05 `Verified`) | `Applied`, `Rejected`, `Expired`, `Superseded`, `Unknown` | Validation only; not final inference materialization |
| `Applied` | Terminal (positive) | C-issued immutable `AppliedAttestation` (`coverage = FULL` / `COMPLETE`) + H integrity evidence independently verified by G at final boundary | Terminal for attempt; later invalidation attaches separate `InvalidatedForCurrentUse` / cross-version `SupersededByNewerVersion` relation without mutating history | Never inferred from `Dispatched`/`Received`/`Accepted`, HTTP 200, buffer write, or digest alone |
| `Rejected` | Terminal (failure) | Authenticated negative ACK, validation failure, or C/H boundary rejection with typed reason (maps Bug-05 `ApplyFailed`) | Terminal for attempt; retry requires new `attempt_id` after correction and reauthorization | Not retryable success; must not advance applied pointer |
| `Expired` | Terminal (failure) | TTL/deadline elapsed before valid Full `Applied`; time source and expiry evidence recorded | Terminal for attempt; requires new `DeliveryId` or newly authorized attempt on rebuilt target | Timeout alone is `Unknown`; late ACK cannot promote to current `Applied` |
| `Superseded` | Terminal (obsolete) | Newer authoritative `ContextVersion`, `ForgetFence`, permission revocation, or scope/capability change invalidates pending attempt before valid application | Terminal for attempt; create new delivery from current safe version | Cannot return to `Prepared`/`Dispatched`/`Applied`-current |
| `Unknown` | Non-terminal uncertainty | Timeout, crash, offline Adapter, lost ACK, or incomplete/unverifiable evidence; fail-closed | `Applied` ONLY if authenticated, causally ordered proof establishes application before invalidation; else `Rejected`/`Expired`/`Superseded` after reconciliation | Never success; never promotes on timeout; no current `Applied` pointer |
| `TerminalConflict` | Read-only fail-closed override | Mutually exclusive terminal facts observed for the same `(delivery_id, attempt_id, context_version_id)` (e.g., `Applied` and `Rejected`) | Frozen for attempt; preserve all conflicting facts; progress requires explicit audit and a fresh `attempt_id` | Not a 9th ordinary state; never resolved by arrival order, LWW, or silent overwrite |

**Retirement of the 6 legacy fragmented state machines (Issue #3144):**

| Legacy source | Prior shape | Normative disposition |
|---|---|---|
| `context-versioning.md` §9 (legacy 6-state) | Omitted `Dispatched`/`Received`/`Accepted`/`Unknown`/`TerminalConflict` | **Retired**; §9 now delegates directly to §14.2 |
| `context-versioning.md` §14.2 (legacy 7-state) | Used ambiguous `Delivered`; lacked `Received`/`Accepted`/`TerminalConflict` | **Superseded** by the canonical table above (`Delivered` -> `Dispatched`) |
| `07-agent-integration/inference-boundary-model.md` §5/§8 | 8-state omitting `Unknown` and `TerminalConflict`; used `Delivered` | **Aligned** to §14.2 (`Delivered` -> `Dispatched`; `Unknown` + `TerminalConflict` explicit) |
| `07-agent-integration/applied-evidence-contract.md` Bug-05 §4 | 8-state read-only derived view + `TerminalConflict` | **Mapped 1-to-1** (`DeliveryIntended`->`Prepared`, `Dispatched`->`Dispatched`, `Received`->`Received`, `Verified`->`Accepted`, `Applied`->`Applied`, `ApplyFailed`->`Rejected`, `Unknown`->`Unknown`, `SupersededByNewerVersion`->cross-version relation on historical `Applied` / `Superseded` for pending attempts) |
| `crates/memory-context/src/delivery_lifecycle.rs` | 5-state Rust enum | **NON_CONFORMANT / DEPRECATED_TARGET** (tracked for Phase 2 crate alignment; no `crates/**` change in pure-arch freeze) |
| `crates/agent-integration` | Dual 7-state and 5-state Rust enums | **NON_CONFORMANT / DEPRECATED_TARGET** (tracked for Phase 2 crate alignment) |

State transitions are per attempt and monotonic in the audit log. A late ACK is accepted as historical evidence only when its authenticated event time/sequence and authority ordering prove it occurred before Expired, Superseded, ForgetFence or revocation. If ordering cannot be proven, preserve Unknown and block current use. **CV-47** — A late ACK for an old target MUST NOT overwrite the Context head, current Applied reference, or a newer attempt's state.

### 14.3 Applied Evidence Mapping (G consumes C/H; does not define their wire)

G may set an attempt to Full Applied only when all rows below are present, integrity-valid, mutually consistent and current at the final submission boundary.

| Evidence dimension | Required binding / source | G validation |
|---|---|---|
| Context | Exact ContextRef + immutable ContextVersion ID/sequence + target snapshot hash | Must equal the delivery target; target cannot be inferred from current head |
| Delivery | DeliveryId + unique DeliveryAttemptId + payload digest + attempt status | Same logical delivery and exact attempt; dedupe repeated ACKs |
| Agent/Adapter identity | Authenticated Agent Principal/instance and Adapter Principal/instance; issuer/transport binding | Match registered recipient, not payload self-assertions |
| Runtime | Runtime instance + authenticated Runtime Session | Session must be exact and valid for the request |
| Inference request | Exact InferenceRequestId + FinalRequestBoundaryId | Must identify the actual immutable request crossing trusted handoff |
| Managed region | ManagedRegion ID/revision/inventory + FULL coverage | Must be the declared G-managed region; no unrelated prompt regions included |
| Permission | I PermissionEpoch + authorization decision/reference | Current and authorized at final submission; no stale/gapped epoch |
| Forget | D ForgetFenceCursor/Generation applicable to all source lineage | Current and no covered source in target; opaque owner validation only |
| Content integrity | Exact managed-region digest + versioned canonicalization/digest profile | Digest matches extracted managed region; digest alone is insufficient |
| Capability | H CapabilityEpoch + negotiated capability profile | Matches the Adapter instance/session and proof tier |
| Final boundary | C final-request attestation and H transport/integrity evidence | Proves final immutable request was submitted, not merely prepared or buffered |
| Anti-replay | ACK/attestation identity, monotonic sequence/nonce, timestamp and integrity proof | Duplicate same identity+digest is idempotent; same identity+different digest is conflict |

Coverage outcomes:
- **Full:** every target entry and required managed-region component is present; all evidence rows validate. Only this maps to Applied.
- **Partial:** an identified subset is present; record exact coverage but do not set Applied.
- **Bypassed:** inference proceeded without the Brain-managed region or via unmanaged fallback; do not set Applied.
- **Unknown:** evidence missing, stale, contradictory, unverifiable, offline or boundary-unobservable; do not set Applied.

Applied proves boundary inclusion only. It does not prove model attention, comprehension, use, response quality or behavioral compliance. Capability tier alone cannot upgrade evidence: if C's final-boundary predicates are not demonstrably met, record Partial/Bypassed/Unknown.

### 14.4 Invalidation of an already Applied reference

Applied is an immutable historical observation, not a permanent authorization lease. When Forget, Permission Revocation, Canonical Supersession, Scope Change or capability/session discontinuity occurs:
- preserve the original attestation and its exact target/request/session binding as historical evidence;
- mark its reference in the current-use projection Invalidated with the trigger, authority token and effective observation time;
- prevent the old Applied reference from satisfying a later inference request or current delivery requirement;
- require a fresh ContextVersion and new DeliveryAttempt/InferenceRequest/Applied evidence for any replacement;
- never rewrite history to claim the old request was not submitted.

### 14.5 Idempotency and commit invariants

- ChangeSet idempotency is scoped by authenticated Principal + Context + operation family + key/retention window. Same key/same normalized payload hash returns the original outcome and TargetVersion; same key/different hash is IDEMPOTENCY_KEY_REUSE.
- Delivery ACK idempotency is scoped by authenticated Adapter instance + DeliveryId + AttemptId + ACK identity. Same identity/same digest returns the prior outcome; same identity/different digest is a conflict/security signal.
- Repeated ACKs do not create a new Applied record or alter the current pointer.
- Context head advances once per successfully committed ChangeSet. Under the default and Phase 1 mandatory **`STRICT_CAS_REJECT`** mode (`max_retries = 0`, Issue `#4245`), a stale `BaseVersion` returns `BASE_VERSION_MISMATCH` (`VERSION_CONFLICT`) immediately and requires caller re-read/re-plan with zero implicit merge; server-side bounded disjoint reconciliation (`EXPLICIT_DISJOINT_RECONCILE`, `max_retries > 0`, `RECONCILE_CONFLICT_RETRY` in `context-version-contract-convergence.md` Commit 1 §4) is strictly opt-in, disabled by default, and requires formal `D_head ⊥ D_req` disjointness plus unchanged `ForgetFence`.
- The G head/version visibility transition for canonical-derived artifacts remains gated by D's dependency registration and PublishDerivedIfFenceCurrent semantics. **CV-48** — The physical transaction/recoverable realization is governed by §13.3 as a subordinate constraint: the ordering is normative and DECIDED, while the physical realization remains an implementation-conformance gate that D and Storage/Consistency MUST specify and independently prove before public visibility is enabled. Until that proof exists, stage privately and do not publish/send. §13.3 controls this relationship; this subsection does not restate it as an open normative choice.

### 14.6 ChangeSet admission vs. transactional integrity

Admission and commit integrity are separate requirements. Passing entry admission MUST NOT be treated as proof that the transaction, version graph or delivery state is complete or valid.
- At the `commit_change_set` entry, admission MUST validate the authenticated Principal and the applicable Context/operation authority before any commit side effect. This check MUST NOT stand in for transaction or version-graph validation. Enforcement: **not yet enforced**.
- At the transaction boundary, committing a ChangeSet MUST atomically persist the committed record, the immutable TargetVersion and its parent relationship, and the Context-head transition. A failed or stale commit MUST NOT leave a partial committed state. Enforcement: **not yet enforced**.
- In the delivery state machine, an ACK MUST be validated against its authenticated Adapter instance, DeliveryId, AttemptId and ACK identity; ACK processing MUST remain idempotent and MUST NOT itself create a new Applied record or advance the Context head. Enforcement: §14.5.

### 14.7 Phase 1 core MVCC convergence (Issue #3010)

This subsection freezes the minimal complete Phase 1 Local-first MVCC contract for `06-memory-context` and aligns it with `01-system-architecture/system-boundaries.md`, `03-memory-brain/commit-cursor-semantics.md`, `05-memory-runtime/working-set-and-cache.md`, and `07-agent-integration/applied-evidence-contract.md`:

- **Frozen SHA-256 (`ContextSnapshotCanonicalization-V1`):** The normative canonicalization profile is frozen by §14.7.1; transport/wire encoding remains CANDIDATE. The digest is SHA-256 over the exact domain-separated canonical bytes and exact committed Entry order. The rejected unordered FNV-1a draft remains superseded. Delta application MUST verify `Exact Base Snapshot -> Apply Ordered Operations -> Exact Target Snapshot -> Recompute SHA-256`; G snapshot digest and H/C managed-region digest remain separate domains.
- **Scoped idempotency & renewable heartbeat lease:** The sole logical idempotency uniqueness scope is `(principal, context_id, operation_family, caller_key)`. Cross-Context global uniqueness on `(principal, caller_key)` is prohibited (the current `crates/memory-context/src/lib.rs` `commit_change_set` cross-Context key is explicitly marked **NON_CONFORMANT** pending Phase 2 crate remediation) so independent sessions/Contexts may use local monotonic keys (e.g., `turn-001`) without false collisions; every lookup MUST first authenticate Principal and authorize `context_id` so cross-Context replay or leakage cannot occur. In-progress reservations use Storage-controlled **renewable heartbeat leases** bound to `(owner_id, lease_id, reservation_epoch)` with bounded initial TTL and bounded per-renewal cap measured by Storage's authoritative clock. Only the active unexpired owner matching exact `(owner_id, lease_id, reservation_epoch)` may atomically renew, commit, or abort; takeover is permitted only after expiry and increments `reservation_epoch` with fresh `owner_id`/`lease_id`. Stale, expired, superseded, or aborted owners MUST never commit. Lease renewal MUST NOT reset `outcome_recorded_at` or `committed_outcome_recorded_at` retention anchors. Lease waiting is bounded and fail-closed; maximum wait, retry budget, initial/max backoff, multiplier and jitter are implementation-configurable CANDIDATE parameters under §14.7.3. Exhaustion returns a conflict/retry error, never an uncommitted snapshot.
- **Environment-dependency Fail-Closed predicate (`EnvMatchFailClosed`):** Every Context read, plan, commit, snapshot/delta replay, and delivery admission MUST evaluate `caller_env_ref == context.environment_ref` over full typed environment identity (`tenant_id`, `workspace_id`, `environment_id`, `security_tier`). Missing, mismatched, or unverifiable environment bindings fail closed (`ENVIRONMENT_MISMATCH` / `ENVIRONMENT_UNVERIFIED`) with zero fallback or cross-environment reuse.
- **Explicit commit invariants:** Every non-genesis commit MUST atomically enforce `Parent.context_id == Child.context_id`, `Child.sequence == Parent.sequence + 1` (genesis is the sole parentless exception), and Entry-level Scope containment: `context.effective_scope ⊆ entry.scope_refs`, evaluated over resolved canonical `ScopeRef` values by full typed identity (never string-prefix matching).
- **Scope provenance and V1 binding:** `ContextCandidate.scope_refs` is an admission-time resolved projection of the scope references carried by the relevant Claims in the exact immutable canonical `MemoryVersion` identified by `memory_version_id`; caller-supplied scope labels/hints and a mutable `Memory` record are not authoritative. Admission MUST resolve and validate those references against that pinned version, and commit MUST re-resolve the same `memory_version_id` and verify the candidate projection has not changed. The committed `ContextEntryVersion` binds to that immutable source through its existing `memory_version_id`; its frozen 16-field V1 shape intentionally does not inline `scope_refs`. Readers/reconcilers MUST resolve the same pinned `MemoryVersion` to recover the Entry scope set before applying `context.effective_scope ⊆ entry.scope_refs`. Adding `scope_refs` to the serialized/canonical Entry would change the V1 profile and is forbidden; any such schema change requires a separately versioned profile (for example, V2), never a silent V1 mutation.
- **Unified `ContextReadFence`:** The typed fence is `ContextReadFence { consistency_mode, context_id, context_session_id, session_generation, min_context_sequence, commit_receipt_ref, permission_epoch, forget_fence_cursor }`; `commit_receipt_ref` is mandatory for RYW and `min_context_sequence` is derived from its verified receipt. The authenticated Session identity, atomic Session `MonotonicReads` high-water model, and fail-closed rules are normative in §14.7.2. I `permission_epoch` and D `forget_fence_cursor` remain independently validated opaque values; cross-authority cursor comparison, arithmetic, or merging is forbidden.
- **Truncation status markers:** Every rendered Context region or content slice MUST carry an explicit status marker: `FULL` (complete content; eligible for Full Applied when all other C/H/I/D predicates pass), `COMPACTED` (fidelity-preserving compacted representation; does not automatically equal `FULL`), `TRUNCATED` (content truncated; Full Applied forbidden), or `OMITTED` (content withheld/omitted; Full Applied forbidden). A single boolean MUST NOT mask partial truncation.
- **Local-first & Phase 2 boundary:** Local-first persistence establishes Stored/Materialized state only, never Applied or authority bypass; offline/unverifiable D/I authority state remains private/quarantined and non-serving. Unimplemented advanced planners — **Requirement Graph**, **Overflow Planner**, and **Compact fidelity optimizer** — are explicitly deferred to **Phase 2**.

#### 14.7.1 Frozen `ContextSnapshotCanonicalization-V1` byte profile

`ContextSnapshotCanonicalization-V1` is the **normative Canonicalization Profile**, not a transport format. Its identifier MUST be stored with every digest. **Transport/Wire Encoding** (JSON, CBOR, protobuf, etc.) remains implementation-level `CANDIDATE`; a decoder MUST construct the typed model below, and different transports MUST yield identical canonical bytes. Transport bytes and serializer output are never hashed directly.

**Authoritative architectural model.** This pure-architecture specification is the sole normative authority for the canonical snapshot field model (`ContextVersion`, `ContextEntryVersion`, `CanonicalWatermark`, `ContextBudgetSummary`, `ContextTier`, `EntryState`, `ContextVersionId`, `ChangeSetId`, `OpaqueId`, `ActorRef`, `TimeValue`, `TemporalRef`); any downstream implementation (including historical Rust prototypes in `crates/memory-context` and `crates/memory-domain`) MUST conform to this specification rather than serving as authority. The canonical Snapshot is a digest projection: it excludes `ContextVersion.snapshot_ref` and `ContextVersion.snapshot_hash` to avoid self-reference, and adds the committed `entries` Vec as its final field. Thus the projection has 15 fields. The Rust `ContextEntryVersion` has **16 fields**, not 28; the former 28-name design projection is retired as a Rust type claim (the explicit legacy-name reconciliation follows the field tables).

The byte stream begins with the exact ASCII domain-separation prefix `ContextSnapshotCanonicalization-V1` followed by exactly one LF byte (`0x0a`); no BOM, NUL, CR, or extra prefix is permitted. This digest domain is distinct from `agent-integration/managed-region/v1+sha-256` and `agent-integration/applied-attestation/v1`; neither prefix nor digest may be substituted or concatenated across domains. The digest is SHA-256 over the prefix plus the Snapshot object bytes. Its stored form is exactly `sha256:` followed by 64 lowercase hexadecimal characters. A digest never substitutes for trusted issuer, signature, authorization, commit receipt, or currentness verification.

**SSOT-2 Layered Role Separation (`Issue #4243`):** `ContextSnapshotCanonicalization-V1` (the 31-slot binary frame below and its 819-byte test vector `2c4c3b70f418555d8a3671d7ce0e065c3fac4e4274f0a8c41770f4eb08a27c7a`) is frozen as the **sole Phase 1 Local-First MVCC Snapshot Integrity Digest** (`ContextVersion.snapshot_hash`). Forget-fence enforcement on MVCC reads and fallback is carried separately via `ContextReadFence.forget_fence_cursor` (§14.7.2); the V1 31-slot layout and 819-byte test vector remain immutable. `aimba-ctx-snap-sha256-jcs-v1` in `06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md` (`CM18-05` §3) is strictly scoped to a separate layer—the **Cross-Runtime Delta-Fallback & Forget-Fence Projection Digest (`CANDIDATE / NON-GRADUATED` until `GRAD-01..05` pass)**. The two profiles MUST NOT replace, alias, or be compared for equality with each other; verifiers MUST dispatch strictly by explicit profile/`algorithm_id` and fail closed on cross-profile substitution.

### Enforcement and implementation status

**Enforcement: not yet enforced.**

This section defines the normative V1 snapshot canonicalization and digest contract. The current `memory-context` implementation is not yet conformant with this contract.

**Current implementation (legacy):** The currently shipped `snapshot_hash` implementation sorts entries by `entry_id`, serializes the resulting collection using `serde_json`, and computes an FNV-1a 64-bit digest. Its output and ordering semantics MUST NOT be represented as or interpreted as a conformant V1 SHA-256 digest.

**Supersession:** The legacy order-independent FNV-1a behavior is superseded as the normative target by the ordered, domain-separated SHA-256 V1 contract specified in this section. This supersession does not imply that the runtime implementation has already migrated.

**Migration requirement:** Runtime migration is tracked by [`AID-2027-067`](../../../14-ai-development/work-items/AID-2027-067/manifest.yaml). This work item covers the canonical byte encoder, domain separation, exact committed Entry ordering, fixed V1 test vectors, compatibility handling, and replacement of tests that assert order independence. The work item tracks implementation and verification separately from this normative documentation decision. Its existence does not imply that runtime migration has started, passed verification, or been accepted.

**Compatibility boundary:** Until that migration is implemented and verified, consumers MUST distinguish the existing legacy digest from the normative V1 digest. No compatibility or equivalence between the two digest formats is implied.

**Completion criterion:** Enforcement may be marked complete only after the implementation and its tests conform to every normative V1 byte-level requirement in this section.

**Type tags and scalar encodings (all lengths/counts are unsigned 64-bit big-endian):**

| Tag | Type | Canonical payload |
|---|---|---|
| `0x00` | Null | No payload |
| `0x01` | String | UTF-8 byte length `u64`, then exact UTF-8 bytes |
| `0x02` | Signed integer | 8-byte two's-complement big-endian `i64` |
| `0x03` | Unsigned integer | 8-byte big-endian `u64` |
| `0x04` / `0x05` | Boolean false / true | No payload |
| `0x06` | Array | Element count `u64`, then recursively encoded elements in order |
| `0x07` | Map | Member count `u64`; each key is UTF-8 length `u64` + raw key bytes + typed value; keys unique and sorted by unsigned lexicographic raw UTF-8 bytes |

Object markers are `0x53` Snapshot, `0x45` Entry, `0x57` CanonicalWatermark, `0x41` ActorRef, `0x42` ContextBudgetSummary, and `0x54` TemporalRef. An object is marker + field count `u16` big-endian + its fixed field slots in the listed order. Every slot begins with presence `0x01`, followed by its typed value. **Every field in these Rust structs is present in V1.** An `Option<T>::None` is present (`0x01`) followed by Null (`0x00`); it is not an absent slot. Presence `0x00` is reserved to distinguish an omitted field from explicit null at the framing level, but is invalid for every V1 struct field. Unknown, duplicate, missing, or wrongly typed fields MUST be rejected.

**Snapshot object (`0x53`, exactly 15 fields; fixed order and authoritative Rust type):**

| # | Field | Rust type | V1 value encoding | Presence / nullability |
|---:|---|---|---|---|
| 1 | `context_id` | `OpaqueId` (String newtype) | `0x01` String | Required, non-null |
| 2 | `context_version_id` | `ContextVersionId` (String newtype) | `0x01` String | Required, non-null |
| 3 | `sequence` | `u64` | `0x03` u64 | Required, non-null |
| 4 | `parent_version_id` | `Option<ContextVersionId>` | `0x00` Null or `0x01` String | Slot required; value nullable |
| 5 | `schema_version` | `String` | `0x01` String | Required, non-null |
| 6 | `scope_fingerprint` | `String` | `0x01` String | Required, non-null |
| 7 | `canonical_watermarks` | `Vec<CanonicalWatermark>` | `0x06` Array of `0x57` objects | Required, non-null; preserve Vec order |
| 8 | `policy_epoch` | `u64` | `0x03` unsigned 64-bit | Required, non-null |
| 9 | `committed_change_set_id` | `ChangeSetId` (String newtype) | `0x01` String | Required, non-null |
| 10 | `committed_at` | `String` | `0x01` String | Required, non-null |
| 11 | `actor_ref` | `ActorRef` | `0x41` object: `actor_id: OpaqueId` String | Required, non-null |
| 12 | `reason` | `String` | `0x01` String | Required, non-null |
| 13 | `entry_count` | `usize`, normalized to `u64` | `0x03` u64 | Required; MUST fit `u64` |
| 14 | `budget_summary` | `ContextBudgetSummary` | `0x42` object: `entry_count: usize`, `rendered_bytes: usize`, each normalized to `0x03` u64 | Required, non-null; both MUST fit `u64` |
| 15 | `entries` | committed `Vec<ContextEntryVersion>` | `0x06` Array of `0x45` objects | Required, non-null; exact committed Vec order |

`ContextVersion.snapshot_ref` and `ContextVersion.snapshot_hash` are deliberately excluded from the canonical projection; they are external locator/digest fields and including either would create self-reference. No other `ContextVersion` field is omitted.

**Entry object (`0x45`, exactly 16 fields; fixed order and authoritative `ContextEntryVersion` type):**

| # | Field | Rust type | V1 value encoding | Presence / nullability |
|---:|---|---|---|---|
| 1 | `entry_id` | `OpaqueId` | `0x01` String | Required, non-null |
| 2 | `memory_id` | `OpaqueId` | `0x01` String | Required, non-null |
| 3 | `memory_version_id` | `OpaqueId` | `0x01` String | Required, non-null |
| 4 | `revision` | `u64` | `0x03` u64 | Required, non-null |
| 5 | `state` | `EntryState` enum | `0x01` String: `Active`, `Retracted`, `Superseded`, `Expired` | Required, non-null |
| 6 | `tier` | `ContextTier` enum | `0x01` String: `P0`, `P1`, `P2`, `P3` | Required, non-null |
| 7 | `priority` | `i32` | `0x02` signed `i64`, sign-extended from `i32` | Required, non-null |
| 8 | `activation_reason` | `String` | `0x01` String | Required, non-null |
| 9 | `rendered_content` | `String` | `0x01` String | Required, non-null |
| 10 | `source_refs` | `Vec<OpaqueId>` | `0x06` Array of Strings | Required, non-null; preserve Vec order |
| 11 | `evidence_refs` | `Vec<OpaqueId>` | `0x06` Array of Strings | Required, non-null; preserve Vec order |
| 12 | `epistemic_qualifiers` | `Vec<String>` | `0x06` Array of Strings | Required, non-null; preserve Vec order |
| 13 | `content_hash` | `String` | `0x01` String | Required, non-null |
| 14 | `rendered_bytes` | `usize`, normalized to `u64` | `0x03` u64 | Required; MUST fit `u64` |
| 15 | `valid_time` | `Option<TimeValue>` | Null or `TimeValue` Map (`0x07`) | Slot required; value nullable |
| 16 | `temporal_ref` | `Option<TemporalRef>` | Null or `0x54` object | Slot required; value nullable |

**Nested object and enum layouts:** `CanonicalWatermark` (`0x57`) has exactly `source: String`, `partition: String`, `revision: u64` in that order. The `canonical_watermarks` Vec MUST preserve its committed order; `validate_watermarks` rejects blank source/partition and duplicate `(source, partition)` pairs, but does not sort. `ActorRef` (`0x41`) has exactly `actor_id: OpaqueId` (String). `ContextBudgetSummary` (`0x42`) has exactly `entry_count: usize`, `rendered_bytes: usize` (both canonical `u64`). `TemporalRef` (`0x54`) has exactly `occurred_at: TimeValue`, `valid_time: TimeValue` in that order. `TimeValue` is a one-member Map: `Instant` -> String; `Interval` -> a two-member Map with `end` then `start` (raw UTF-8 key order), each String; `Unknown` -> Null. `EntryState` and `ContextTier` are encoded by their exact Rust variant names as Strings, not ordinal numbers. `OpaqueId`, `ContextVersionId`, and `ChangeSetId` are String newtypes. `usize` values are range-checked and normalized to unsigned 64-bit so the profile is architecture-independent; `i32 priority` is sign-extended to `i64`. There are no floating-point fields or Boolean fields in these structs. Arrays always preserve Vec order; in particular neither `entries` nor `canonical_watermarks` is sorted by this profile. Maps alone are sorted by raw UTF-8 key bytes. Strings MUST be valid UTF-8 and are hashed as their exact original octets. V1 performs no Unicode normalization: no NFC/NFD conversion, case folding, trimming, whitespace rewriting, or line-ending conversion is permitted. Invalid UTF-8, integer overflow, duplicate Map keys, or a mismatch between declared and actual entry count MUST fail closed.

**Reconciliation matrix for all 28 retired Entry projection names:** This is a 28-row disposition matrix, not a claim that the Rust model has 28 Entry slots. Each legacy name is mapped to its authoritative Rust source and V1 encoding where one exists; otherwise it is explicitly not encoded. The canonical V1 projection remains exactly 15 Snapshot fields plus 16 actual `ContextEntryVersion` fields (31 slots total). No nonexistent field is synthesized.

| # | Retired projection name | Authoritative Rust source / disposition | Rust type | V1 tag / encoding | Presence / nullability |
|---:|---|---|---|---|---|
| 1 | `entry_id` | `ContextEntryVersion.entry_id` | `OpaqueId` | `0x01` String | Required, non-null |
| 2 | `context_id` | Snapshot field `ContextVersion.context_id` (#1); not an Entry slot | `OpaqueId` | Snapshot `0x01` String; not repeated in Entry | Required, non-null at Snapshot level |
| 3 | `memory_id` | `ContextEntryVersion.memory_id` | `OpaqueId` | `0x01` String | Required, non-null |
| 4 | `memory_version` | Renamed actual field `ContextEntryVersion.memory_version_id` | `OpaqueId` | `0x01` String | Required, non-null |
| 5 | `rendering_ref` | No corresponding Rust field; `rendered_content` is content, not a reference | — | Not encoded | Not a field slot; Null is not applicable |
| 6 | `projection_schema_version` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |
| 7 | `tier` | `ContextEntryVersion.tier` | `ContextTier` enum (`P0`–`P3`) | `0x01` String using exact variant name | Required, non-null |
| 8 | `priority` | `ContextEntryVersion.priority` | `i32` | `0x02` signed `i64`, sign-extended from `i32` | Required, non-null |
| 9 | `position` | Implicit index in the ordered Snapshot `entries` Vec; not a struct field | — | No separate tag or slot; represented by array order | Implicit, not nullable |
| 10 | `activation_reason` | `ContextEntryVersion.activation_reason` | `String` | `0x01` String | Required, non-null |
| 11 | `activation_correlation_refs` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |
| 12 | `epistemic_status` | No corresponding field; `epistemic_qualifiers` is a Vec, not a status enum | — | Not encoded | Not a field slot; Null is not applicable |
| 13 | `lifecycle_state` | No separate field; do not duplicate or reinterpret `state` | — | Not encoded as a separate value | Not a field slot; Null is not applicable |
| 14 | `trust` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |
| 15 | `classification` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |
| 16 | `source_refs` | `ContextEntryVersion.source_refs` | `Vec<OpaqueId>` | `0x06` Array of `0x01` Strings; preserve Vec order | Required, non-null |
| 17 | `evidence_refs` | `ContextEntryVersion.evidence_refs` | `Vec<OpaqueId>` | `0x06` Array of `0x01` Strings; preserve Vec order | Required, non-null |
| 18 | `content_hash` | `ContextEntryVersion.content_hash` | `String` | `0x01` String | Required, non-null |
| 19 | `token_estimate` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |
| 20 | `byte_size` | No equivalent field; `rendered_bytes` measures rendered-content UTF-8 bytes and MUST NOT be renamed to `byte_size` | — | Not encoded under this legacy name | Not a field slot; Null is not applicable |
| 21 | `activated_at` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |
| 22 | `expires_at` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |
| 23 | `valid_time` | `ContextEntryVersion.valid_time` | `Option<TimeValue>` | `0x00` Null or `0x07` Map with the `TimeValue` layout | Slot required; value nullable; `None` is explicit Null |
| 24 | `entry_revision` | Renamed actual field `ContextEntryVersion.revision` | `u64` | `0x03` unsigned 64-bit integer | Required, non-null |
| 25 | `created_by_change_set_id` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |
| 26 | `last_changed_by_change_set_id` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |
| 27 | `entry_state` | `ContextEntryVersion.state` (the only stored Entry state) | `EntryState` enum (`Active`, `Retracted`, `Superseded`, `Expired`) | `0x01` String using exact variant name | Required, non-null |
| 28 | `invalidation_reason` | No corresponding Rust field | — | Not encoded | Not a field slot; Null is not applicable |

The retired 28-name projection is therefore not a valid Rust-backed V1 Entry shape. The seven actual Rust fields absent from that legacy projection are `memory_version_id`, `revision`, `state`, `rendered_content`, `epistemic_qualifiers`, `rendered_bytes`, and `temporal_ref`; they are covered by the authoritative 16-field Entry matrix above. Fields explicitly marked “Not encoded” MUST NOT be invented, assigned guessed types, or included in canonical bytes.

**Fixed test vector (one Rust-typed Entry; exact bytes):** The Snapshot values are `context_id="ctx-α"`, `context_version_id="ver-1"`, `sequence=1`, `parent_version_id=None`, `schema_version="context-v1"`, `scope_fingerprint="scope-1"`, `canonical_watermarks=[{source:"zeta",partition:"p0",revision:3},{source:"alpha",partition:"p1",revision:4}]` (preserve this deliberately unsorted Vec order), `policy_epoch=9`, `committed_change_set_id="cs-1"`, `committed_at="2026-12-08T00:00:00Z"`, `actor_ref={actor_id:"actor-1"}`, `reason="test"`, `entry_count=1`, `budget_summary={entry_count:1,rendered_bytes:5}`. The single Entry is `{entry_id:"entry-1",memory_id:"mem-1",memory_version_id:"mv-1",revision:1,state:Active,tier:P1,priority:-2,activation_reason:"test",rendered_content:"hello",source_refs:["src-1"],evidence_refs:[],epistemic_qualifiers:["observed"],content_hash:"sha256:2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824",rendered_bytes:5,valid_time:Some(Instant("2026-12-01T00:00:00Z")),temporal_ref:Some({occurred_at:Unknown,valid_time:Interval{start:"2026-12-01T00:00:00Z",end:"2026-12-02T00:00:00Z"}})}`. The `hello` UTF-8 payload is 5 bytes; `content_hash` is `sha256:2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824` as required by `content_hash_for()`. All 15 Snapshot and 16 Entry slots are present; `parent_version_id` is encoded as explicit Null. The Genesis Snapshot is the first committed ContextVersion (`sequence=1`, `parent_version_id=None`); the pre-commit empty `ContextHead` is `(version=None, sequence=0)`. The complete input including the domain prefix is:

```text
436f6e74657874536e617073686f7443616e6f6e6963616c697a6174696f6e2d56310a53000f010100000000000000066374782dceb1010100000000000000057665722d310103000000000000000101000101000000000000000a636f6e746578742d76310101000000000000000773636f70652d3101060000000000000002570003010100000000000000047a6574610101000000000000000270300103000000000000000357000301010000000000000005616c70686101010000000000000002703101030000000000000004010300000000000000090101000000000000000463732d3101010000000000000014323032362d31322d30385430303a30303a30305a01410001010100000000000000076163746f722d310101000000000000000474657374010300000000000000010142000201030000000000000001010300000000000000050106000000000000000145001001010000000000000007656e7472792d31010100000000000000056d656d2d31010100000000000000046d762d3101030000000000000001010100000000000000064163746976650101000000000000000250310102fffffffffffffffe01010000000000000004746573740101000000000000000568656c6c6f010600000000000000010100000000000000057372632d3101060000000000000000010600000000000000010100000000000000086f62736572766564010100000000000000477368613235363a3263663234646261356662306133306532366538336232616335623965323965316231363165356331666137343235653733303433333632393338623938323401030000000000000005010700000000000000010000000000000007496e7374616e74010000000000000014323032362d31322d30315430303a30303a30305a01540002010700000000000000010000000000000007556e6b6e6f776e00010700000000000000010000000000000008496e74657276616c0700000000000000020000000000000003656e64010000000000000014323032362d31322d30325430303a30303a30305a00000000000000057374617274010000000000000014323032362d31322d30315430303a30303a30305a
```

The complete input including the domain prefix is 819 bytes. On `vm-43-ubuntu`, Python `hashlib.sha256(bytes.fromhex(hex_input)).hexdigest()` was independently calculated as `2c4c3b70f418555d8a3671d7ce0e065c3fac4e4274f0a8c41770f4eb08a27c7a` (64 lowercase hex). The vector includes `canonical_watermarks` as Array `0x06`, `policy_epoch` as unsigned `u64` / `0x03`, all Snapshot slots, all 16 Entry slots, and the nested Rust types above.

**Version evolution:** V1 field membership, order, object markers, type tags, integer widths, enum labels, null/presence rules, domain prefix, UTF-8 treatment, and array/map rules are immutable. Any semantic or byte change requires a separately identified `ContextSnapshotCanonicalization-V2` and a new domain prefix. V2 MUST NOT rewrite, relabel, or invalidate V1 history. Readers MUST select the verifier from the stored profile ID, retain exact V1 verification for historical snapshots, and reject unknown profiles; profile guessing, silent fallback, and rehashing V1 bytes under V2 are prohibited.
#### 14.7.2 Trusted `ContextReadFence` and Session `MonotonicReads`

`ContextReadFence` is a request for authoritative consistency, not a client assertion. For `RYW`, the caller MUST supply an opaque `commit_receipt_ref` issued by the authoritative G commit boundary. The receipt MUST be integrity-authenticated by a configured trusted issuer and bind at least `receipt_id`, issuer/key ID, authenticated `principal_id`, `context_id`, `context_session_id`, `session_generation`, `context_version_id`, committed `sequence`, `committed_change_set_id`, and commit outcome. G MUST verify the issuer/signature or equivalent authenticated receipt proof, committed outcome, revocation/currentness rules, and exact binding to the authenticated request. `min_context_sequence` is derived only from the verified receipt's committed sequence. A client-supplied sequence, cursor, version ID, or unsigned receipt-shaped object is never proof and MUST NOT advance or satisfy RYW. A missing, forged, stale, mismatched, or unverifiable receipt MUST be rejected.

For every RYW read, G MUST apply the verified receipt as a hard lower-bound fence to the actual authoritative candidate `ContextVersion` before returning it. G MUST first validate `commit_receipt_ref` and extract its authenticated `context_id`, committed `context_version_id`, and committed `sequence` as `min_context_sequence`; it MUST then resolve and validate the candidate's authoritative `context_id`, `version_id`, and `sequence`, including their internal consistency. The candidate MUST belong to the receipt-bound `context_id` and MUST satisfy `candidate.sequence >= min_context_sequence`. If `candidate.sequence == min_context_sequence`, `candidate.version_id` MUST exactly equal the receipt-bound committed `context_version_id`. If `candidate.sequence > min_context_sequence`, the candidate is eligible only after its own authoritative version identity and sequence have been verified for that same Context; the receipt-bound version ID does not authorize substituting another Context or an inconsistent version. A candidate below the lower bound, any Context/version/sequence mismatch, or any inability to complete authoritative receipt or candidate validation MUST fail closed: G MUST reject the read and MUST NOT return the older candidate, a cached snapshot, or any fallback snapshot.

The RYW lower-bound acceptance cases are normative:
- **`candidate.sequence < min_context_sequence`:** reject; never return the older snapshot.
- **`candidate.sequence == min_context_sequence`:** allow only when `candidate.context_id` matches the receipt and `candidate.version_id` exactly matches the receipt-bound `context_version_id`; otherwise reject.
- **`candidate.sequence > min_context_sequence`:** allow only when the candidate's `context_id`, `version_id`, and `sequence` are authoritatively verified and the Context matches the receipt.

The Session identity is the authenticated tuple `(tenant_id, principal_id, context_id, context_session_id, session_generation)` established by the trusted Runtime/H session authority and authorized for that Context by I. It is not accepted from arbitrary request payload fields. This key follows the per-Runtime-Session namespace boundary in `05-memory-runtime/working-set-and-cache.md` §6: no implicit sharing across Agent, Agent Instance, Task, Session, or Environment. A new session generation creates a new namespace; session close retires that namespace and its high-water state.

For `MonotonicReads`, G maintains an authoritative Session high-water record keyed by that complete Session identity and containing at least `(high_water_sequence, high_water_context_version_id, updated_at)`. The watermark is G's per-Context sequence only; it MUST NOT combine, compare, increment, or substitute I `PermissionEpoch` or D `ForgetFenceCursor`. Each read MUST authenticate and authorize the Session/Context binding, validate I `permission_epoch` through I and D `forget_fence_cursor` through D, and read an authoritative immutable ContextVersion. In one linearizable transaction/critical section, G MUST lock or conditionally compare-and-swap the Session high-water record, reject a candidate whose sequence is below the stored high-water, and otherwise atomically set the high-water to `max(stored_sequence, candidate_sequence)` while binding the exact version ID. The snapshot MUST NOT be returned unless that transaction commits. Concurrent reads therefore serialize on the same Session key; a loser MUST re-read/retry within a finite implementation budget and MUST never return a lower sequence. A session-generation mismatch, unauthorized Context, or version-ID/sequence inconsistency is a hard rejection.

**Fail closed:** If G cannot verify the commit receipt, establish the authenticated Session identity, read/atomically advance the high-water record, or obtain authoritative I/D validation, it MUST reject the read and MUST NOT return a cached, stale, unverified, or lower-watermark snapshot. There is no availability downgrade for RYW or MonotonicReads. Cross-authority cursor arithmetic or merging remains prohibited.

#### 14.7.3 Bounded lease wait policy (CANDIDATE parameters)

Lease contention waiting is always bounded and fail-closed. `max_wait_duration`, `retry_budget`, `initial_backoff`, `backoff_multiplier`, `max_backoff`, and jitter policy are implementation-configurable **CANDIDATE** parameters, not cross-implementation semantic constants. Every implementation MUST set finite values and enforce both an elapsed-time deadline and an attempt budget; jitter and backoff MUST remain within the configured maximum. Exhausting either bound MUST return a conflict/retryable error (for example `LEASE_WAIT_TIMEOUT`) and MUST NOT return an uncommitted snapshot, report success, bypass the lease, or weaken owner/epoch fencing. The exact values may differ by deployment but the fail-closed bound may not be removed.
