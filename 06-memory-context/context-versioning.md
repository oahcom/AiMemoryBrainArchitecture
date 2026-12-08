---
document_metadata:
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Approved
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
    source: null
    en: "docs/en/06-memory-context/context-versioning.md"
    zh-CN: "docs/zh-CN/06-memory-context/context-versioning.md"
  steward: "Architecture Governance"
---

# Context Versioning and Change Sets

**Status:** DECIDED invariants and `ContextSnapshotCanonicalization-V1` profile; CANDIDATE Transport/Wire Encoding
**Owner:** Session G  
**Related:** INT-P1-01, INT-P1-05, C review P2-05/P2-06

Requirement IDs `CV-01`..`CV-48` are stable references for the 48 MUST
occurrences in this document. They are labels only; the normative text is
unchanged. Other documents SHOULD cite `CV-nn` rather than a section number,
because section numbers drift.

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

No automatic merge is assumed. Safe rebase is a new Change Set after re-reading canonical and policy state.

## 9. Delivery lifecycle and late acknowledgements

Prepared → Delivered → Applied; alternatives: Rejected, Expired, Superseded.
- Prepared: package materialized/authorized, not confirmed sent.
- Delivered: transport/receiver receipt only.
- Applied: explicit proof satisfies §6.
- Rejected: Adapter refused/validation failed.
- Expired: TTL elapsed before valid application.
- Superseded: newer target replaces it before application.

Timeout is Unknown, not Rejected or Applied. Query by Delivery ID. Late Applied for a superseded version is historical evidence but cannot roll desired head backward; latest Snapshot may be required before next inference.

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

Delivery lifecycle includes Prepared, Delivered, Applied, Rejected, Expired, Superseded and Unknown. Unknown represents timeout, crash, offline or ambiguous outcome; it is not success. A late Applied ACK may be retained as historical evidence only if its ordering is provable before expiry/supersession/fence/revocation; it cannot restore current Context or roll the desired head backward.


## 14. Phase 3.5 — Normative invalidation and evidence alignment

### 14.1 Context invalidation matrix

The matrix distinguishes logical eligibility from immutable audit retention. **CV-44** — “Invalidate” means the object MUST NOT be used to plan, deliver, replay or apply protected content; it does not mean the historical record is physically erased.

| Trigger | ContextEntry | ContextVersion / Snapshot | Delta | Delivery / Pending Delivery | Applied Context Reference |
|---|---|---|---|---|---|
| D ForgetFence covers source or transitive lineage | Immediately deny/tombstone matching entry; no new inclusion | Any version whose snapshot contains affected lineage becomes non-serving; retain only governed non-reconstructive audit metadata | Any delta adding/updating/reordering a covered entry is invalid for apply; reject replay | Prepared/Delivered attempts become Superseded or Cancelled where supported; no further apply; already-submitted outcome remains historical | Mark Invalidated for current use; retain historical attestation, never current |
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

Logical DeliveryId identifies one desired delivery. DeliveryAttemptId identifies one transmission/application attempt. **CV-46** — A retry may reuse DeliveryId but MUST use a distinct attempt identity whenever a new attempt is created. A new InferenceRequestId is required for each actual inference invocation.

| State | Entry condition / minimum evidence | Allowed next states | Forbidden interpretation |
|---|---|---|---|
| Prepared | Immutable target version and package staged privately; current authorization/fence checked; D dependency registration and final visibility gate evidence available before visibility/send | Delivered, Rejected, Expired, Superseded | Not sent; not Applied |
| Delivered | H/transport receiver receipt bound to DeliveryId + AttemptId + receiver/session; transport receipt persisted | Applied, Rejected, Expired, Superseded, Unknown | Not proof of managed-region materialization or final inference submission |
| Applied | C final-request predicates plus H integrity-protected evidence bind exact full target to final immutable request; G validates all fields and currentness | Terminal for that attempt; later invalidation creates a separate invalidation/currentness state, not retroactive mutation | Never inferred from Delivered, HTTP success, local buffer write, pre-submit hook or digest alone |
| Rejected | Authenticated negative ACK / validation failure with reason and attempt identity | New attempt only after correction and current reauthorization; otherwise terminal for attempt | Not retryable success; must not advance applied reference |
| Expired | Deadline elapsed before valid Full Applied; time source and expiry evidence recorded | New DeliveryId or explicitly authorized fresh attempt after rebuilding current target | Timeout alone is Unknown; expiration cannot be converted to Applied by late ACK |
| Superseded | Newer Context target, ForgetFence, permission revocation, scope/capability change invalidates attempt before valid application | Terminal for attempt; create a new delivery from current safe version | Cannot return to Prepared/Delivered/Applied-current |
| Unknown | Timeout, crash, offline Adapter, lost ACK or insufficient evidence; query/reconcile required | Applied only if valid evidence proves application occurred before invalidation and all ordering is provable; otherwise Rejected/Expired/Superseded after reconciliation | Never success; no current Applied pointer |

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
- Context head advances once per successfully committed ChangeSet. A stale BaseVersion returns conflict and requires re-read/re-plan; no implicit merge.
- The G head/version visibility transition for canonical-derived artifacts remains gated by D's dependency registration and PublishDerivedIfFenceCurrent semantics. **CV-48** — The physical transaction/recoverable realization is governed by §13.3 as a subordinate constraint: the ordering is normative and DECIDED, while the physical realization remains an implementation-conformance gate that D and Storage/Consistency MUST specify and independently prove before public visibility is enabled. Until that proof exists, stage privately and do not publish/send. §13.3 controls this relationship; this subsection does not restate it as an open normative choice.

### 14.6 ChangeSet admission vs. transactional integrity

Admission and commit integrity are separate requirements. Passing entry admission MUST NOT be treated as proof that the transaction, version graph or delivery state is complete or valid.
- At the `commit_change_set` entry, admission MUST validate the authenticated Principal and the applicable Context/operation authority before any commit side effect. This check MUST NOT stand in for transaction or version-graph validation. Enforcement: **not yet enforced**.
- At the transaction boundary, committing a ChangeSet MUST atomically persist the committed record, the immutable TargetVersion and its parent relationship, and the Context-head transition. A failed or stale commit MUST NOT leave a partial committed state. Enforcement: **not yet enforced**.
- In the delivery state machine, an ACK MUST be validated against its authenticated Adapter instance, DeliveryId, AttemptId and ACK identity; ACK processing MUST remain idempotent and MUST NOT itself create a new Applied record or advance the Context head. Enforcement: §14.5.

### 14.7 Phase 1 core MVCC convergence (Issue #3010)

This subsection freezes the minimal complete Phase 1 Local-first MVCC contract for `06-memory-context` and aligns it with `01-system-architecture/system-boundaries.md`, `03-memory-brain/commit-cursor-semantics.md`, `05-memory-runtime/working-set-and-cache.md`, and `07-agent-integration/applied-evidence-contract.md`:

- **Frozen SHA-256 (`ContextSnapshotCanonicalization-V1`):** The normative canonicalization profile is frozen by §14.7.1; transport/wire encoding remains CANDIDATE. The digest is SHA-256 over the exact domain-separated canonical bytes and exact committed Entry order. The rejected unordered FNV-1a draft remains superseded. Delta application MUST verify `Exact Base Snapshot -> Apply Ordered Operations -> Exact Target Snapshot -> Recompute SHA-256`; G snapshot digest and H/C managed-region digest remain separate domains.
- **Scoped idempotency & renewable heartbeat lease:** The sole logical idempotency uniqueness scope is `(principal, context_id, operation_family, caller_key)`. Cross-Context global uniqueness on `(principal, caller_key)` is prohibited so independent sessions/Contexts may use local monotonic keys (e.g., `turn-001`) without false collisions; every lookup MUST first authenticate Principal and authorize `context_id` so cross-Context replay or leakage cannot occur. In-progress reservations use Storage-controlled **renewable heartbeat leases** bound to `(owner_id, lease_id, reservation_epoch)` with bounded initial TTL and bounded per-renewal cap measured by Storage's authoritative clock. Only the active unexpired owner matching exact `(owner_id, lease_id, reservation_epoch)` may atomically renew, commit, or abort; takeover is permitted only after expiry and increments `reservation_epoch` with fresh `owner_id`/`lease_id`. Stale, expired, superseded, or aborted owners MUST never commit. Lease renewal MUST NOT reset `outcome_recorded_at` or `committed_outcome_recorded_at` retention anchors. Lease waiting is bounded and fail-closed; maximum wait, retry budget, initial/max backoff, multiplier and jitter are implementation-configurable CANDIDATE parameters under §14.7.3. Exhaustion returns a conflict/retry error, never an uncommitted snapshot.
- **Explicit commit invariants:** Every non-genesis commit MUST atomically enforce `Parent.context_id == Child.context_id`, `Child.sequence == Parent.sequence + 1` (genesis is the sole parentless exception), and Entry-level Scope subset validation (`entry.scope_ref ⊆ context.effective_scope`) evaluated over resolved canonical `ScopeRef` values (never string-prefix matching).
- **Unified `ContextReadFence`:** The typed fence is `ContextReadFence { consistency_mode, context_id, context_session_id, session_generation, min_context_sequence, commit_receipt_ref, permission_epoch, forget_fence_cursor }`; `commit_receipt_ref` is mandatory for RYW and `min_context_sequence` is derived from its verified receipt. The authenticated Session identity, atomic Session `MonotonicReads` high-water model, and fail-closed rules are normative in §14.7.2. I `permission_epoch` and D `forget_fence_cursor` remain independently validated opaque values; cross-authority cursor comparison, arithmetic, or merging is forbidden.
- **Truncation status markers:** Every rendered Context region or content slice MUST carry an explicit status marker: `FULL` (complete content; eligible for Full Applied when all other C/H/I/D predicates pass), `COMPACTED` (fidelity-preserving compacted representation; does not automatically equal `FULL`), `TRUNCATED` (content truncated; Full Applied forbidden), or `OMITTED` (content withheld/omitted; Full Applied forbidden). A single boolean MUST NOT mask partial truncation.
- **Local-first & Phase 2 boundary:** Local-first persistence establishes Stored/Materialized state only, never Applied or authority bypass; offline/unverifiable D/I authority state remains private/quarantined and non-serving. Unimplemented advanced planners — **Requirement Graph**, **Overflow Planner**, and **Compact fidelity optimizer** — are explicitly deferred to **Phase 2**.

#### 14.7.1 Frozen `ContextSnapshotCanonicalization-V1` byte profile

`ContextSnapshotCanonicalization-V1` is the **normative Canonicalization Profile**, not a transport format. The profile identifier MUST be stored with every snapshot digest and MUST be compared byte-for-byte. The **Transport/Wire Encoding** (JSON, CBOR, protobuf, or another transport representation) remains `CANDIDATE`: an implementation may choose it, but MUST decode it into the exact typed snapshot model below and MUST produce the same canonical digest bytes. Transport bytes, field omission defaults, map iteration order, and serializer-specific output are never hashed directly.

The canonical digest input is exactly the following byte sequence:

1. The literal ASCII domain-separation prefix `ContextSnapshotCanonicalization-V1` followed by exactly one LF byte (`0x0a`). There is no BOM, NUL, CR, or second prefix. This domain is distinct from `agent-integration/managed-region/v1+sha-256` and `agent-integration/applied-attestation/v1`; neither prefix nor digest may be substituted or concatenated across those domains.
2. A Snapshot object: byte `0x53`, then its fixed field count as unsigned 16-bit big-endian (`15`), then one field slot for each field in this exact order: `context_id`, `context_version_id`, `sequence`, `parent_version_id`, `schema_version`, `scope_fingerprint`, `canonical_watermarks`, `policy_epoch`, `committed_change_set_id`, `committed_at`, `actor_ref`, `reason`, `entry_count`, `budget_summary`, `entries`.
3. Each field slot starts with one presence byte: `0x00` means absent; `0x01` means present and is immediately followed by its typed value. Required fields are `context_id`, `context_version_id`, `sequence`, `schema_version`, `entry_count`, and `entries`. A present nullable field whose value is null is encoded as present (`0x01`) followed by the Null value tag (`0x00`); it is not equivalent to an absent field. Unknown fields, duplicate fields, missing required fields, and a field encoded with the wrong declared type MUST be rejected under V1.
4. The `entries` value is an Array value containing the exact committed `ContextEntryVersion` order. Each entry is an Entry object: byte `0x45`, fixed field count as unsigned 16-bit big-endian (`28`), then field slots in this exact order: `entry_id`, `context_id`, `memory_id`, `memory_version`, `rendering_ref`, `projection_schema_version`, `tier`, `priority`, `position`, `activation_reason`, `activation_correlation_refs`, `epistemic_status`, `lifecycle_state`, `trust`, `classification`, `source_refs`, `evidence_refs`, `content_hash`, `token_estimate`, `byte_size`, `activated_at`, `expires_at`, `valid_time`, `entry_revision`, `created_by_change_set_id`, `last_changed_by_change_set_id`, `entry_state`, `invalidation_reason`. Required Entry fields are `entry_id`, `context_id`, `memory_id`, `memory_version`, `content_hash`, `entry_revision`, and `entry_state`; optional fields use the same presence/null distinction as Snapshot fields. `entry_count` MUST equal the number of encoded entries.

Typed value tags and payloads are fixed: `0x00` Null (no payload); `0x01` String (unsigned 64-bit big-endian UTF-8 byte length, then exactly those bytes); `0x02` signed integer (8-byte two's-complement big-endian); `0x03` unsigned integer (8-byte big-endian); `0x04` Boolean false; `0x05` Boolean true; `0x06` Array (unsigned 64-bit big-endian element count, then recursively encoded values in array order); `0x07` Map (unsigned 64-bit big-endian member count, then each key as unsigned 64-bit big-endian UTF-8 byte length + raw key bytes + recursively encoded value). Map keys MUST be unique and sorted by unsigned lexicographic order of their raw UTF-8 bytes. Arrays, including `entries`, `source_refs`, `evidence_refs`, and correlation-reference arrays, are ordered and MUST NOT be sorted. Numeric field types are fixed by the schema: `sequence`, `entry_count`, `token_estimate`, `byte_size`, and `entry_revision` are unsigned 64-bit; `priority` and `position` are signed 64-bit. V1 has no floating-point values; a schema needing one requires a new profile version. Map keys are strings; unsupported value types MUST be rejected.

Strings are validated UTF-8 and hashed as their exact original octets. V1 performs **no Unicode normalization**: no NFC/NFD conversion, case folding, trimming, whitespace rewriting, or line-ending conversion is permitted. Invalid UTF-8, integer overflow, duplicate map keys, or a mismatch between declared and actual entry count MUST fail closed. Nested maps use the same raw-UTF-8-byte key ordering; nested arrays preserve source order. Mutable delivery, Applied, cache, projection, and operational-health state is excluded; `snapshot_ref` and `snapshot_hash` are excluded to avoid self-reference. All listed immutable Snapshot and Entry fields participate, with absent optional fields represented by their presence byte.

The SHA-256 input is the domain prefix plus the Snapshot object bytes above. The stored value is exactly `sha256:` followed by 64 lowercase hexadecimal characters. A digest never substitutes for trusted issuer, signature, authorization, commit receipt, or currentness verification.

**Fixed test vector (one Entry; exact bytes):** Snapshot values are `context_id="ctx-α"`, `context_version_id="ver-1"`, `sequence=7`, `parent_version_id=null`, `schema_version="context-v1"`, `canonical_watermarks={}`, `entry_count=1`; other optional Snapshot fields are absent. The one Entry has `entry_id="entry-1"`, `context_id="ctx-α"`, `memory_id="mem-1"`, `memory_version="v1"`, `position=0`, empty `activation_correlation_refs`, `source_refs`, and `evidence_refs`, `content_hash="sha256:" + 64 zeroes`, `byte_size=0`, `entry_revision=1`, `entry_state="ACTIVE"`; all other optional Entry fields are absent. The complete 374-byte input, including the domain prefix, is:

```text
436f6e74657874536e617073686f7443616e6f6e6963616c697a6174696f6e2d56310a53000f010100000000000000066374782dceb1010100000000000000057665722d310103000000000000000701000101000000000000000a636f6e746578742d76310001070000000000000000000000000001030000000000000001000106000000000000000145001c01010000000000000007656e7472792d31010100000000000000066374782dceb1010100000000000000056d656d2d3101010000000000000002763100000000010200000000000000000001060000000000000000000000000106000000000000000001060000000000000000010100000000000000477368613235363a3030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303000010300000000000000000000000103000000000000000100000101000000000000000641435449564500
```

`hashlib.sha256(input_bytes).hexdigest()` MUST equal `88e4bcce49538019393b2792e5615e5a81b60f5f178689f6afe2157408a2afdf` (64 lowercase hex). This vector is a byte-level conformance fixture, not an implementation claim beyond the independently recorded Python calculation.

**Version evolution:** V1 field membership, field order, type tags, integer widths, domain prefix, UTF-8 treatment, and array/map rules are immutable. Any change requires a separately identified `ContextSnapshotCanonicalization-V2` with a new domain prefix and explicit migration rules. V2 MUST NOT rewrite, relabel, or invalidate historical V1 bytes or digests. A reader MUST select the verifier from the stored profile ID, retain V1 verification for all V1 snapshots, and reject unknown profiles; profile guessing, silent fallback, or rehashing historical V1 snapshots under V2 is prohibited.

#### 14.7.2 Trusted `ContextReadFence` and Session `MonotonicReads`

`ContextReadFence` is a request for authoritative consistency, not a client assertion. For `RYW`, the caller MUST supply an opaque `commit_receipt_ref` issued by the authoritative G commit boundary. The receipt MUST be integrity-authenticated by a configured trusted issuer and bind at least `receipt_id`, issuer/key ID, authenticated `principal_id`, `context_id`, `context_session_id`, `session_generation`, `context_version_id`, committed `sequence`, `committed_change_set_id`, and commit outcome. G MUST verify the issuer/signature or equivalent authenticated receipt proof, committed outcome, revocation/currentness rules, and exact binding to the authenticated request. `min_context_sequence` is derived only from the verified receipt's committed sequence. A client-supplied sequence, cursor, version ID, or unsigned receipt-shaped object is never proof and MUST NOT advance or satisfy RYW. A missing, forged, stale, mismatched, or unverifiable receipt MUST be rejected.

The Session identity is the authenticated tuple `(tenant_id, principal_id, context_id, context_session_id, session_generation)` established by the trusted Runtime/H session authority and authorized for that Context by I. It is not accepted from arbitrary request payload fields. This key follows the per-Runtime-Session namespace boundary in `05-memory-runtime/working-set-and-cache.md` §6: no implicit sharing across Agent, Agent Instance, Task, Session, or Environment. A new session generation creates a new namespace; session close retires that namespace and its high-water state.

For `MonotonicReads`, G maintains an authoritative Session high-water record keyed by that complete Session identity and containing at least `(high_water_sequence, high_water_context_version_id, updated_at)`. The watermark is G's per-Context sequence only; it MUST NOT combine, compare, increment, or substitute I `PermissionEpoch` or D `ForgetFenceCursor`. Each read MUST authenticate and authorize the Session/Context binding, validate I `permission_epoch` through I and D `forget_fence_cursor` through D, and read an authoritative immutable ContextVersion. In one linearizable transaction/critical section, G MUST lock or conditionally compare-and-swap the Session high-water record, reject a candidate whose sequence is below the stored high-water, and otherwise atomically set the high-water to `max(stored_sequence, candidate_sequence)` while binding the exact version ID. The snapshot MUST NOT be returned unless that transaction commits. Concurrent reads therefore serialize on the same Session key; a loser MUST re-read/retry within a finite implementation budget and MUST never return a lower sequence. A session-generation mismatch, unauthorized Context, or version-ID/sequence inconsistency is a hard rejection.

**Fail closed:** If G cannot verify the commit receipt, establish the authenticated Session identity, read/atomically advance the high-water record, or obtain authoritative I/D validation, it MUST reject the read and MUST NOT return a cached, stale, unverified, or lower-watermark snapshot. There is no availability downgrade for RYW or MonotonicReads. Cross-authority cursor arithmetic or merging remains prohibited.

#### 14.7.3 Bounded lease wait policy (CANDIDATE parameters)

Lease contention waiting is always bounded and fail-closed. `max_wait_duration`, `retry_budget`, `initial_backoff`, `backoff_multiplier`, `max_backoff`, and jitter policy are implementation-configurable **CANDIDATE** parameters, not cross-implementation semantic constants. Every implementation MUST set finite values and enforce both an elapsed-time deadline and an attempt budget; jitter and backoff MUST remain within the configured maximum. Exhausting either bound MUST return a conflict/retryable error (for example `LEASE_WAIT_TIMEOUT`) and MUST NOT return an uncommitted snapshot, report success, bypass the lease, or weaken owner/epoch fencing. The exact values may differ by deployment but the fail-closed bound may not be removed.
