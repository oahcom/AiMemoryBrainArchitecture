---
document_metadata:
  domain: memory-brain
  role: design-specification
  steward: "Architecture Governance (candidate lifecycle addendum; Owner D/B/I adjudication pending; no runtime implementation asserted)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3377 (SR16-05); aligned with PR #3209 (COG-20261209-02); candidate only; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate zero-collision architecture addendum; Owner acceptance and implementation verification are pending."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "memory-lifecycle-state-and-suppression-addendum"
    canonical_scope_id: "memory-brain/memory-lifecycle-state-and-suppression-addendum"
    canonical_scope_keywords:
      - "memory-lifecycle"
      - "rejected-terminal-state"
      - "consolidated-persisted-stage"
      - "offline-suppression-barrier"
      - "forget-fence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "03-memory-brain/memory-lifecycle-state-and-suppression-addendum.md"
---

# Memory Lifecycle State & Offline Suppression Barrier Addendum (SR16-05)

- Source: [03-memory-brain/memory-lifecycle-state-and-suppression-addendum.md](../../../03-memory-brain/memory-lifecycle-state-and-suppression-addendum.md)
- Source revision: 39196de2b43452d3474e306aa17a16b6e6c86a9b

**Status:** Draft / Candidate (zero-collision addendum for Issue `#3377`; cross-links in `03-memory-brain/memory-lifecycle-manager.md` deferred until in-flight PRs `#3361` and `#3371` merge).  
**Owner:** Owner D (Memory Brain & canonical lifecycle execution) in strict cross-layer alignment with Owner B (`02-domain-model/lifecycle-model.md`, PR `#3209` / `COG-20261209-02`) and Owner I (Forget authorization, key revocation, and compliance policy).  
**Linked Existing Invariants:** `I-01`, `I-05`, `I-16`, `I-20`, `I-23`, `I-24` (zero new top-level invariants; no `I-25`).

## 1. Purpose, Scope, and Cross-Layer Alignment

This standalone addendum closes the `OPEN` execution gaps recorded in `03-memory-brain/memory-lifecycle-manager.md` (L53, L115, L167, L177–L178) without modifying files locked by in-flight pull requests:

1. **`MLM-ADD-01` (`Rejected` Terminal State Execution Semantics):** Aligns Memory Lifecycle Manager 100% with Owner B's `02-domain-model/lifecycle-model.md` (`PR #3209` / `COG-20261209-02`), freezing `Rejected` as an independent terminal lifecycle state rather than folding it into `Candidate` attributes or `Archived`.
2. **`MLM-ADD-02` (`Consolidated` Persisted Stage Crash-Recovery Semantics):** Freezes `Consolidated` as a durably persisted, crash-recoverable, non-terminal stage invisible to default Runtime reads, with fail-closed recovery integrity verification.
3. **`MLM-ADD-03` (Offline / Disconnected Suppression Barrier):** Closes L167 `OPEN` by defining bounded online suppression acknowledgement, durable `SUPPRESSION_PENDING`, and mandatory fail-closed `QUARANTINED` reconnect fencing for offline adapters, caches, and replicas.

This document is a pure-architecture specification. It asserts no Rust, SQL, or runtime implementation and introduces no new top-level invariant beyond `I-01..I-24`.

## 2. Canonical Lifecycle Vocabulary Alignment

In strict alignment with `02-domain-model/lifecycle-model.md` (`PR #3209` / `COG-20261209-02`), the Memory Lifecycle Manager MUST enforce the exact seven-state Memory lifecycle vocabulary:

`Candidate`, `Consolidated`, `Active`, `Superseded`, `Archived`, `Rejected`, `Forgotten`.

`Forgetting` MUST NOT be stored as a Memory lifecycle state; it remains strictly a transient phase of `ForgetOperation`.

| Source State | Target State | Permitted | Required Guard / Semantics |
| :--- | :--- | :---: | :--- |
| `Candidate` | `Consolidated` | Yes | Structural validation, provenance/scope checks, duplicate/conflict assessment, durable `consolidation_epoch` + `consolidation_checkpoint_ref` commit (`MLM-ADD-02`). |
| `Candidate` | `Rejected` | Yes | Authorized validation/policy rejection; separate erasable rejection-reason payload + immutable non-content audit envelope (`MLM-ADD-01`). |
| `Candidate` | `Forgotten` | Yes | Authorized Forget workflow and fence installation. |
| `Consolidated` | `Active` | Yes | Explicit lifecycle policy approval, authorization, verified crash-recovery integrity, no blocking governance fence (`MLM-ADD-02`). |
| `Consolidated` | `Candidate` | Yes | Explicit rework reason, actor/policy reference, durable `LifecycleEvent` linked to persisted `Consolidated` version (`MLM-ADD-02`). |
| `Consolidated` | `Archived` / `Forgotten` | Yes | Retention/policy archive or authorized Forget. |
| `Active` | `Superseded` / `Archived` / `Forgotten` | Yes | Successor reference, retention policy, or authorized Forget. |
| `Superseded` | `Archived` / `Forgotten` | Yes | Retention policy or authorized Forget. |
| `Archived` | `Active` / `Forgotten` | Yes | Explicit restore + revalidation (new Revision/provenance, never silent reinstatement) or authorized Forget. |
| `Rejected` | `Forgotten` | **Yes (Sole Outgoing)** | Authorized Forget; MAY/MUST erase or redact separately stored rejection-reason payload while preserving immutable non-content audit envelope (`MLM-ADD-01`). |
| `Rejected` | `Candidate` / `Consolidated` / `Active` / `Superseded` / `Archived` | **No (Forbidden)** | MUST reject with `INVALID_TRANSITION` / `ALREADY_REJECTED` (`MLM-ADD-01`). |
| `Forgotten` | Any state | **No (Terminal)** | MUST reject with `ALREADY_FORGOTTEN`; re-introduction requires a new `MemoryId` and provenance. |

## 3. `MLM-ADD-01`: `Rejected` Terminal State Execution Contract

### 3.1 Terminal Boundary and Anti-Reinstatement
1. `Candidate -> Rejected` MUST commit atomically as a canonical lifecycle transition.
2. Once a Memory enters `Rejected`, the **sole permitted outgoing transition** is `Rejected -> Forgotten` via authorized Forget. Any request attempting `Rejected -> Candidate`, `Consolidated`, `Active`, `Superseded`, or `Archived` MUST fail closed and return `INVALID_TRANSITION` (or `ALREADY_REJECTED` for duplicate rejection attempts).
3. `Rejected` memories MUST be excluded from default Runtime retrieval, activation, and context assembly reads; only explicit authorized audit or governance review paths MAY inspect their non-content audit metadata.
4. Re-submitting content that was previously rejected MUST allocate a new `CandidateId` (and new `MemoryId`) carrying new provenance. The Memory Lifecycle Manager MUST NOT reuse the original `CandidateId` or silently reactivate a `Rejected` record.

### 3.2 Strict Separation of Audit Envelope and Rejection-Reason Payload
To satisfy both auditability (`I-05`) and governed erasure (`I-20`), the Memory Lifecycle Manager MUST physically and logically separate two records on `Candidate -> Rejected`:

- **Immutable Non-Content Audit Envelope (`RejectedAuditEnvelope`):**
  - Required fields: `transition_event_id`, `memory_id`, `candidate_id`, `prior_state = Candidate`, `new_state = Rejected`, `committed_at`, `canonical_sequence`, `actor_ref`, `policy_ref`, `policy_version`, `rejection_reason_code` (bounded non-content enum), and optional `reason_payload_ref` (opaque reference only).
  - Immutability rule: Strictly append-only. Authorized Forget (`Rejected -> Forgotten`) MUST NOT alter, overwrite, or erase `RejectedAuditEnvelope`.
- **Separately Stored Erasable Rejection-Reason Payload (`RejectionReasonPayloadRecord`):**
  - Stored outside the immutable `RejectedAuditEnvelope`, `LifecycleEvent`, and `MemoryVersion` records, addressed solely via `reason_payload_ref`.
  - Free-text diagnostics, rejected candidate excerpts, or sensitive policy explanations MUST be routed exclusively to `RejectionReasonPayloadRecord` and MUST NOT be copied into `RejectedAuditEnvelope`, `LifecycleEvent`, or `MemoryVersion`.
  - Under `Rejected -> Forgotten`, authorized Forget policy MUST redact or cryptographically erase `RejectionReasonPayloadRecord` while leaving `RejectedAuditEnvelope` intact and verifiable.

## 4. `MLM-ADD-02`: `Consolidated` Persisted Stage Crash-Recovery Contract

### 4.1 Durable Persistence and Monotonic Checkpoint Binding
`Consolidated` is frozen as a **Persisted Stage** (not an ephemeral in-memory buffer and not a terminal state). Every `Candidate -> Consolidated` commit MUST durably persist in a single atomic canonical commit:
- `consolidation_epoch`: strictly monotonic integer epoch bound to the canonical writer authority;
- `consolidation_checkpoint_ref`: durable digest/pointer referencing the committed structural consolidation assessment, duplicate/conflict evaluation, and provenance bindings;
- Immutable `MemoryVersion` snapshot and append-only `LifecycleEvent`.

### 4.2 Default Runtime Invisibility and Permitted Transitions
1. Memories in `Consolidated` MUST remain invisible to default Runtime retrieval and activation projections.
2. Only explicit policy-authorized review, compiler rework, or lifecycle-activation workflows MAY read `Consolidated` records.
3. Promotion `Consolidated -> Active` MUST require: (a) explicit lifecycle policy approval and authorization, (b) zero unresolved blocking governance or Forget fences, and (c) verified crash-recovery integrity of `consolidation_epoch`, `consolidation_checkpoint_ref`, version snapshot, and provenance bindings. Confidence or relevance scores alone MUST NOT trigger `Consolidated -> Active`.
4. Rework `Consolidated -> Candidate` MUST require an explicit rework reason, `actor_ref`/`policy_ref`, and a durable `LifecycleEvent` referencing the persisted `Consolidated` version.

### 4.3 Fail-Closed Crash Recovery
During startup or partition recovery, the Memory Lifecycle Manager MUST validate the integrity of every persisted `Consolidated` record against its `consolidation_epoch`, `consolidation_checkpoint_ref`, and canonical `MemoryVersion` digest. If any binding is missing, corrupted, out-of-order, or unverifiable, the system MUST fail closed (`FAIL_CLOSED`):
- Deny default Runtime visibility;
- Block `Consolidated -> Active` promotion and return structured error `RECOVERY_INTEGRITY_FAILED`;
- Retain an auditable recovery-failure record for operator or policy remediation rather than silently dropping or auto-promoting the memory.

## 5. `MLM-ADD-03`: Offline and Disconnected Suppression Barrier Contract

### 5.1 Online Bounded ACK and `SUPPRESSION_PENDING`
1. When an authorized Forget operation installs a suppression fence at `required_epoch`, the Memory Lifecycle Manager MUST first durably commit the canonical fence and propagate suppression notifications to registered online targets (Runtime projections, Context caches, Adapters, and replicas) within a bounded acknowledgement window `suppression_ack_timeout_ms` (`TO_VALIDATE`).
2. If any reachable or unreachable target fails to return a verified suppression acknowledgement within `suppression_ack_timeout_ms`, the Memory Lifecycle Manager MUST durably record `SUPPRESSION_PENDING(forget_operation_id, target_ref, required_epoch, deadline_exceeded_at)` and MUST NOT fabricate a completed acknowledgement.
3. `CanonicalSuppressionComplete` MUST represent only Owner D's closed producer barrier and canonical-domain suppression proof; it MUST NOT claim global Forget policy completion or physical erasure while any in-scope target remains in `SUPPRESSION_PENDING` without an explicit Owner I-approved residual exception.

### 5.2 Offline Reconnect Mandatory `QUARANTINED` Fence
For any offline replica, edge node, Adapter, or local cache that was disconnected during a Forget operation:
1. **Mandatory Entry into `QUARANTINED`:** Upon startup or network reconnect, if the node's `local_applied_epoch < required_epoch` (or if the node cannot cryptographically verify currentness against the canonical fence authority), the node MUST immediately enter `QUARANTINED` state.
2. **Fail-Closed Read Denial:** While in `QUARANTINED`, the node MUST refuse all Runtime retrieval, activation, context serving, and speculative pre-activation reads, returning a non-leaky unavailable/quarantined status (zero existence-oracle disclosure of forgotten target IDs).
3. **Sole Legal Exit Paths from `QUARANTINED`:**
   - **Verified Fence Catch-Up:** Apply all suppression/forget fences deterministically until `local_applied_epoch >= required_epoch`, verify local projection/cache invalidation integrity, and record a durable catch-up acknowledgement; OR
   - **Policy-Authorized Wipe / Key Revocation:** Execute local cache purge and cryptographic key revocation per Owner I policy (`I-20`), followed by a clean re-sync from a post-fence snapshot.
4. A disconnected node MUST NOT rely on wall-clock TTL expiry alone to bypass `required_epoch` verification unless an explicit Owner I offline-expiry/key-revocation policy is active and cryptographically enforces ciphertext unreadability.

## 6. Falsifiable Pure-Architecture Acceptance Gates

| Gate / Vector ID | Verification Criterion | Expected Outcome |
| :--- | :--- | :--- |
| **`MLM-DF-G01`** | Cross-layer parity between `MLM-ADD-01`/`MLM-ADD-02` and `02-domain-model/lifecycle-model.md` (`PR #3209` / `COG-20261209-02`). | 100% identical seven-state vocabulary, `Rejected` sole outgoing transition (`Rejected -> Forgotten`), and `Consolidated` persisted-stage semantics; zero contradiction. |
| **`MLM-DF-G03`** | Zero-collision and governance compliance. | Zero edits to `#3361`/`#3371`/`#3242` locked files; EN/ZH mirrors 1:1 equivalent; zero Rust/CI edits; zero new `I-25`. |
| **`MLM-V01`** | Attempt `Rejected -> Candidate` or `Rejected -> Active` using original `CandidateId`. | Reject fail-closed with `INVALID_TRANSITION` / `ALREADY_REJECTED`. |
| **`MLM-V02`** | Execute authorized `Rejected -> Forgotten` on a memory with populated `RejectionReasonPayloadRecord`. | `RejectionReasonPayloadRecord` redacted/erased; `RejectedAuditEnvelope` byte-for-byte unchanged and verifiable. |
| **`MLM-V03`** | Re-submit previously rejected content with a fresh `CandidateId` and new provenance. | Accepted as a brand-new `Candidate` without mutating or resurrecting the prior `Rejected` record. |
| **`MLM-V04`** | Default Runtime retrieval query while a memory is in `Consolidated` stage. | Excluded 100% from default Runtime reads. |
| **`MLM-V05`** | Restart recovery with corrupted `consolidation_checkpoint_ref` or missing `consolidation_epoch` on a `Consolidated` memory. | Fail closed (`FAIL_CLOSED`): deny default reads, block `Consolidated -> Active`, emit `RECOVERY_INTEGRITY_FAILED`. |
| **`MLM-V06`** | Online Forget propagation where one registered target exceeds `suppression_ack_timeout_ms`. | Target recorded as `SUPPRESSION_PENDING(required_epoch)`; global completion MUST NOT be claimed. |
| **`MLM-V07`** | Offline replica reconnects with `local_applied_epoch < required_epoch` and receives a Runtime read request. | Enters `QUARANTINED` immediately; read denied fail-closed until catch-up `>= required_epoch` or policy wipe completes. |
| **`MLM-V08`** | Offline node cannot reach canonical fence authority at startup after disconnect. | Remains `QUARANTINED` fail-closed; never serves stale unverified local cache as current. |
