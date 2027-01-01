---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "774be7e1bcdb6a157ec849bda785cb348a931e8cb61c434fee68438821a283c6"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2026-11-26-SOURCE-RESTORE-02"
        - "Issue #1177"
        - "source branch: session-d-memory-brain-2026-11-16"
        - "source commit: b525e1f8fee2471a131e4a38efda99804045e424"
        - "original source blob: 8b972035b449e1eab546aedc9cc5b30581600c65"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Candidate restoration; D Owner acceptance and semantic mirror review pending."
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
    canonical_status: Candidate
    canonical_scope: "D-owned Memory Brain architecture source and bilingual reading companions"
    canonical_scope_id: "memory-brain/memory-lifecycle-manager"
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/03-memory-brain/memory-lifecycle-manager.md"
    zh-CN: "docs/zh-CN/03-memory-brain/memory-lifecycle-manager.md"
---
# Memory Lifecycle Manager

**Status:** State separation and canonical authority DECIDED; detailed policy thresholds and some transitions OPEN.  
**Related issues:** INT-P0-02, INT-P0-03, INT-P0-04, INT-P1-02, INT-P1-06; DM-004, DM-007, DM-008, DM-011.

## 1. Purpose

Own policy-governed transitions of canonical Memory assets and maintain one auditable lifecycle history. Lifecycle describes management state, not truth, confidence, trust, relevance, or authorization.

## 2. Scope

Covers Memory lifecycle, transition commands, lifecycle history, eligibility signals, conflict-aware transitions, retention/Forget domain support and integration with Entity/Relation references. Claim epistemic status is related but separate. Physical erasure and global authorization remain I-owned.

## 3. Responsibilities

- Validate allowed Memory lifecycle transitions.
- Require evidence/provenance and scope checks appropriate to each transition.
- Keep lifecycle state history append-only and deterministically project current state.
- Prevent Compiler proposals from directly activating or overwriting canonical state.
- Coordinate supersession, archive, retract, and Forget with canonical versions and downstream invalidation.
- Expose Forget Operation records and dependency enumeration to Governance.

## 4. Non-Responsibilities

No event ingestion, extraction, retrieval ranking, context planning, global permission policy, physical deletion, backup expiry, external model deletion, or objective truth determination.

## 5. Domain Objects

**LifecyclePolicyRef:** versioned policy identifier and applicability; thresholds remain I-owned or policy-configured, not embedded in code.

**LifecycleEvent:** immutable transition record: event_id, target Memory ID, from/to states, actor_ref, scope_refs, reason_code, evidence_refs, policy_ref/version, expected_version/state, related successor, operation_id, timestamp, sequence, correlation_id. It records who/what/why/when without copying sensitive source text.

**LifecycleProjection:** derived current state, last event sequence, eligibility flags and projection watermark. Rebuildable.

**ConflictSet (documented semantic reference, pending formal approval):** this document records the schema `ConflictSet(conflict_set_id, member_claim_revision_refs[>=2], conflict_kind, overlap_classification, scope_refs, environment_scope_id, lifecycle_state, resolution_refs[], aggregate_revision)` and the `lifecycle_state` enum `{OPEN, UNDER_REVIEW, RESOLVED, COEXISTENT_SCOPED, DISSOLVED}` from `02-domain-model/cognitive-ontology-bitemporal-conflictset-contract.md`. At the current revision, that contract has `decision_status: Draft`, `verification_status: Unverified`, `canonical_status: Non-Canonical`, and `approval_applicability: Not-Applicable-To-Current-Version`; its `normative_status` label alone is not formal approval. The schema, enum, deprecation, terminal, and new-mint rules in this paragraph are therefore the currently documented design reference only, not a formally approved or frozen normative contract. Within that documented reference: legacy lowercase tokens `{open, resolved, accepted_coexistence}` and `retired` are deprecated aliases only; `RESOLVED` and `DISSOLVED` are terminal with zero outbound transitions; and a newly emerging contradiction mints a new `ConflictSet`. These rules remain pending formal approval and are not asserted as approved normative requirements. Forget propagation and T1 idempotent re-entry follow `03-memory-brain/conflict-set-forget-propagation-and-t1-idempotency-contract.md`.

**ForgetOperation:** operation_id, request_idempotency, target TypedObjectRefs, requesting_actor_ref, scope_refs, purpose, authorization_decision_ref/version, policy_ref/version, state, created_at, suppression_at, dependency_snapshot_id/watermark, per-target results, retry metadata, residual_exceptions, completion_proof_ref, completed_at. It stores workflow metadata, not the forgotten payload.

**ForgetTarget:** typed target ref, target class, discovered_by, required_action, status, attempts, last_error_code, last_attempt_at, completed_at, proof_ref. Target classes include canonical versions, Claim revisions, Evidence, Provenance descendants, Entity/Relation links, index/vector/graph projections, caches, working sets, Context entries/ChangeSets, backups and external recipients.

## 6. Data Model

Lifecycle vocabulary for Memory (canonical 7-state SSOT aligned with `02-domain-model/lifecycle-model.md` and `SR16-05`): `Candidate`, `Consolidated`, `Active`, `Superseded`, `Archived`, `Rejected`, `Forgotten`. A Forget request first creates an operation and suppression fence; Forgotten is the terminal logical state after required in-scope targets meet policy completion criteria. The temporary Forgetting state belongs to ForgetOperation, not an additional permanent Memory lifecycle state. `MemoryLifecycle` and `ForgetOperation` remain strictly orthogonal axes (aligned with `#3198` and `#3222`): D-domain `ForgetOperation` operational phases (`Requested → FenceEstablished → InventoryOpen → BarrierDraining → TargetReconciliation → CanonicalSuppressionComplete`, plus operational `Blocked` and `Failed`) and I-domain global states (`09-security-governance/forget-retention-backup-and-erasure-policy.md` §3 and §21) follow the authoritative two-layer mapping in `01-system-architecture/forget-fence-and-completion-contract.md` §7.1, where D-domain `Blocked` is an operational phase rather than a `MemoryLifecycle` state or an I-domain global terminal state.

Keep independent dimensions:
- Epistemic status: Observed, Reported, Inferred, Verified, Disputed, Retracted.
- Confidence: estimate with scale, method, calibration population and assessed time.
- Trust: source/principal/process trust metadata; not truth.
- Relevance: task- and time-dependent utility; owned by Runtime/activation.
- Evidence strength: claim/evidence-role assessment; not confidence or source trust.
- Lifecycle: management stage only.

## 7. State Machine

| From | To | Conditions |
|---|---|---|
| Candidate | Consolidated | Schema/scope valid; provenance complete or explicit gap; Entity/Relation references valid; duplicate/conflict assessment recorded; lifecycle policy accepts. |
| Consolidated | Active | Explicit activation eligibility and authorization; no unresolved blocking governance fence. |
| Active | Superseded | Explicit successor or replacement relation; preserve old validity/history and reason. |
| Candidate/Consolidated/Active/Superseded | Archived | Retention or policy reason; archive is not deletion. |
| Archived | Active | Explicit restore permission; revalidate scope, Evidence availability, currentness and conflicts; append event and new version where content changes. |
| Any non-Forgotten lifecycle state | Forgotten | A distinct, I-authorized canonical lifecycle transition after the applicable governance completion criterion is supplied by I; the in-progress ForgetOperation state is not a lifecycle state. |
| Forgotten | Any | Forbidden for same identity. New later information creates a new Memory ID. |

**DECIDED (`#4244` / `SR16-05`):** `Rejected` is the canonical 7th `MemoryLifecycle` state (specifically for terminal candidate rejection, never conflated with `Forgotten` or compiler-local outcomes) and `Consolidated` is a durable canonical lifecycle state. Restore quarantine (`RESTORED_NEEDS_REVALIDATION` in `SR21-05`) is an orthogonal `RestoreDisposition` status while `MemoryLifecycle` remains `Archived`, never an 8th lifecycle state.

Claim epistemic changes are independent. Retraction records a withdrawal; it does not delete evidence or rewrite prior assertion. Correction creates a new Claim revision/successor according to INT-P1-02. A Memory can contain claims with different epistemic statuses.

## 8. Operations

EvaluateCandidate; AcceptCandidate; Consolidate; Activate; Supersede(successor); Archive; Restore; RetractClaim; OpenConflictSet; ResolveConflict; StartForget; EstablishForgetFence; RegisterForgetProducerWork; DiscoverDependencies; RecordTargetProgress; CloseProducerBarrier; RecordCanonicalSuppressionProof.

All transitions require expected state/version and idempotency key. Compiler may request/evidence a transition but cannot self-authorize it. For async Forget stages, I reauthorizes before each protected or irreversible step.

## 9. Invariants

- Lifecycle and epistemic status never share one status field.
- LifecycleEvent stream is the only authoritative transition history; projection is rebuildable (DM-008).
- No silent transition or overwrite; every change has actor, time, reason, scope and policy reference.
- Superseded content remains historically queryable subject to scope/retention.
- Archived does not mean forgotten.
- Forget fence suppresses ordinary reads/activation before asynchronous cleanup.
- D records CanonicalSuppressionComplete only when the producer barrier is closed and every required canonical-domain target has suppression confirmation or an explicit I-approved residual exception. This is not global Forget completion, cleanup completion or physical-erasure proof.
- Forget does not guarantee deletion from third-party model/provider data already received.
- No memory text can instruct or authorize tools (INT-P0-04).

## 10. Interfaces

E submits candidate and transition proposal with evidence, provenance, source epistemic status, scope and idempotency; Lifecycle returns accept/defer/reject and canonical lifecycle event/version reference. F consumes current lifecycle projection and excludes/qualifies assets before ranking; it must respect suppression fences. G receives invalidation/reconciliation events for Context entries referencing superseded/archived/forgotten versions; G owns Context state. H transports typed operation refs and status only; H owns protocol acknowledgement. I owns permission, retention policy, physical erasure, backup and external-boundary decisions; Brain provides dependency graph and target status. Interfaces carry ActorRef, ScopeRef, policy version, exact MemoryVersion and correlation IDs.

## 11. Error Handling

INVALID_TRANSITION; STALE_STATE; STALE_VERSION; MISSING_SUCCESSOR; PROVENANCE_INCOMPLETE; CONFLICT_REQUIRES_RECONCILIATION; SCOPE_MISMATCH; PERMISSION_DENIED; FORGET_IN_PROGRESS; FORGET_PARTIAL; TARGET_UNAVAILABLE; POLICY_CHANGED; ALREADY_FORGOTTEN; IDEMPOTENCY_CONFLICT. Partial Forget remains resumable and visible as partial, never success.

## 12. Consistency

LifecycleEvent append and its canonical sequence are atomic or recoverably committed with outbox. Projection fold is deterministic and replayable. ForgetOperation and per-target progress are durable, monotonic records; retries cannot revert completed targets. Suppression fence must be visible to canonical reads and all downstream projections before cleanup completion is claimed. Dependency discovery uses a snapshot/watermark and records late-arriving derivatives for follow-up suppression/cleanup.

## 13. Security / Scope

Every operation is evaluated against authenticated ActorRef, action, target resource, owner and applicability ScopeRefs, purpose, policy version and grants. Scope does not imply permission. Graph traversal checks every edge and target. Do not expose existence of unauthorized dependencies. Async workers reauthorize. Forget audits must not retain the payload being forgotten. Tombstone fields MUST be non-reconstructive; `03-memory-brain/canonical-memory-store.md` §9 records the D-owned canonical Tombstone field subset as DECIDED, while Owner I-bound cross-domain fields and the anti-resurrection retention invariant remain PENDING JOINT D/I RATIFICATION.

## 14. Performance Considerations

Forget dependency discovery and graph traversal are potentially long-running; use paged cursors, watermarks, bounded fan-out, progress checkpoints and backpressure. Measure suppression latency separately from policy-completion time. Lifecycle reads use a rebuildable projection, with canonical event stream as source. Do not sacrifice evidence, scope checks or history to meet latency targets.

## 15. Observability

Metrics: transition counts/rejections, stale state conflicts, age by lifecycle state, conflict backlog, Forget suppression latency, dependency count, per-target completion latency, retries, unresolved exceptions, policy reauthorization failures. Events carry operation_id, target_ref, actor/scope, stage, attempt, correlation/causation and timestamps; no raw forgotten payload.

## 16. Failure Scenarios

- Policy service unavailable: fail closed; no protected transition.
- Concurrent lifecycle transitions: expected state/sequence permits one; others reconcile.
- Dependency graph partially unavailable: Forget remains in progress; record unknown coverage.
- Worker crash: resume per-target checkpoint; do not repeat destructive action unsafely.
- Offline Adapter/cache: suppression event remains durable; policy must define whether completion waits for acknowledgement or uses expiry/key revocation; OPEN with I/G/H.
- External model received memory: record recipient/boundary and residual exception; Brain cannot claim remote deletion.
- Projection lag: canonical lifecycle stream governs; Runtime must not activate stale state.

## 17. Dependencies

Canonical Store for lifecycle event durability and versions; Domain Model for epistemic/time/scope semantics; E for candidate proposals; F for pre-ranking filtering; G for Context invalidation; H for authenticated operation transport and adapter status; I for permission, retention, backup and erasure policies; Provenance graph for dependency discovery.

## 18. Open Questions

- CLOSED (`#4244` / `SR16-05`): `Consolidated` is a durable canonical lifecycle state and `Rejected` is the 7th canonical `MemoryLifecycle` state (`Candidate, Consolidated, Active, Superseded, Archived, Rejected, Forgotten`).
- CLOSED (`#4244` / `SR21-05`): Archived restore prechecks and evidence expiry are governed by `03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md` (`RESTORED_NEEDS_REVALIDATION` is an orthogonal `RestoreDisposition`, not an 8th lifecycle state).
- PENDING JOINT D/I RATIFICATION (INT-P0-03 / DM-011; not decided by this D document): `03-memory-brain/canonical-memory-store.md` §9/§18 records the D-owned Tombstone field subset as DECIDED, while Owner I-bound `i_permission_epoch` and `tombstone_retention_ttl` plus the proposed four-variable anti-resurrection inequality (`tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` and `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`) remain non-binding pending bilateral D/I ratification. Owner G (`FGT_FAM_09`) owns backup-catalog/restore/expiry execution and Owner I owns retention policy and ceilings. Completion policy for offline replicas, immutable backups and external model providers is not settled by this contract.
- OPEN: Provenance DAG vs constrained cycles; DAG is recommended candidate pending domain validation (DM-007).
- OPEN (Claim identity/revision physical schema only; does not reopen ConflictSet): ADR-001 supplies the Option A + I1 semantic model and closes INT-P0-01 at the semantic-architecture level, while its formal status remains Under-Review/Unverified and physical DDL/wire schema remains OPEN/DEFERRED.
- TO_VALIDATE: suppression propagation and dependency traversal capacity.


## Phase 3 remediation — separate operation state and canonical lifecycle

### Normative distinction

Memory lifecycle is exactly the canonical 7-state set: `Candidate`, `Consolidated`, `Active`, `Superseded`, `Archived`, `Rejected`, `Forgotten`. There is no Memory state named `Forgetting` or `RESTORED_NEEDS_REVALIDATION`. The Memory lifecycle field MUST NOT be set to an operation phase, fence state, visibility state or cleanup state.

ForgetOperation has its own durable state machine, independent of Memory lifecycle:

| ForgetOperation state | Meaning |
|---|---|
| Requested | Durable operation ID and idempotency identity exist; authorization decision is pending/being recorded by I. |
| FenceEstablished | Monotonic fence generation and affected target-set digest are durably committed; canonical reads fail closed for covered targets. |
| InventoryOpen | Dependency inventory and producer work registrations are being reconciled. |
| BarrierDraining | All pre-fence registered work is required to reach a terminal, fenced outcome; no unregistered producer may bypass admission. |
| TargetReconciliation | Per-target suppression/cleanup acknowledgements are collected; unknown/failed targets remain explicit. |
| CanonicalSuppressionComplete | D's closed producer barrier and canonical-domain suppression proof are durable. Does not assert global policy completion or physical erasure. |
| Blocked | Coverage, authorization, dependency or target evidence is insufficient or temporarily unavailable; operation remains safely resumable/reopenable upon reconciliation. |
| Failed | Terminal failure disposition (not resumable in place); active fence suppression remains enforced while requiring explicit superseding operation or governance disposition. |

There is no generic D-owned `Complete` state that means the whole system has forgotten the data. I may attach a separate governance decision/completion attestation according to its policy. D records that reference but does not manufacture it.

### Fence and lifecycle ordering

1. I authorizes and supplies the applicable policy/identity context; D creates the durable operation record and atomically installs its fence generation.
2. Canonical reads, writes, dependency registration and publication gates evaluate the active fence before returning or making a covered target visible.
3. D enumerates canonical dependencies and closes the producer barrier only after every pre-fence registered producer work item is terminal and every target is inventoried.
4. D records per-target outcomes and the canonical suppression proof.
5. Only when I supplies the required governance completion criterion may D append a LifecycleEvent transitioning the canonical Memory to Forgotten. This event is not evidence of remote physical erasure.

### Failure and retry

Fence installation is monotonic and idempotent by ForgetOperation ID. A worker crash cannot lower the fence or regress a confirmed target. Unknown inventory, expired producer lease without recovery evidence, unreachable required target, cursor gap or missing acknowledgement leaves the operation in progress/blocked. A retry resumes from durable registrations and target checkpoints; it does not restart with a weaker inventory snapshot. See [forget-fence-and-completion-contract.md](../01-system-architecture/forget-fence-and-completion-contract.md).


### Cursor references

LifecycleEventCursor is `(memory_id, lifecycle_event_sequence, event_id)`, with each committed event also carrying CanonicalCommitCursor. LifecycleEvent sequence is contiguous per Memory; CanonicalCommitCursor orders the enclosing transaction only within its tenant/shard partition; transactions across partitions are incomparable. LifecycleProjection.last_event_cursor is a LifecycleEventCursor, never an IndexWatermark. F's IndexWatermark and D's ForgetFenceCursor remain separate types.
