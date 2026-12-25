---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "d0312a2b0c37a84238e2a7bd4665b06467d7d67026324977ef4fb491fb98e047"
      approval_scope:
        type: "Full-document"
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-150/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Split reading copy (Part 1, English) of the root canonical source artifact 03-memory-brain/forget-fence-operation-and-publication-gate.md. Ownership is aligned to Owners A–I per system-boundaries.md §16.3 (Owner D for canonical Fence/Cursor & publish gate; Owner I for anti-rollback Witness; no tenth Owner). Implementation and conformance verification remain OPEN/Unverified."
    usage_status: "Active"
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
    canonical_status: "Non-Canonical"
    canonical_scope: "D ForgetFence, producer admission, barrier and publication eligibility semantics"
    canonical_scope_id: "memory-brain/forget-fence-publication-gate-part1"
    canonical_scope_keywords:
      - "memory-brain"
      - "forget-fence"
      - "producer-admission"
      - "publication-gate"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: NO_AUTHORITATIVE_SOURCE
    source_absence_reason: "The unsplit authoritative original is 03-memory-brain/forget-fence-operation-and-publication-gate.md, which lies outside this split-mirror pair's authorized write scope; per DM-12 this split pair is recorded as a closed source-less group linked to its language counterpart, with ownership aligned to Owners D & I per system-boundaries.md §16.3 (no tenth Owner outside Owners A–I)."
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate-part1.md"
  steward: "Owner D (canonical Fence/Cursor & publish gate) & Owner I (anti-rollback Witness & global Forget); no tenth Owner outside Owners A–I"
---

# Forget Fence Atomicity, Producer Admission and Publication Gate — Part 1

- Document ID: D-FORGET-GATE-001-P1
- Source branch: session-d-memory-brain-2026-11-16
- Source revision: 578eee7eab35e4bf71a6294a6998db5f18a69a84
- Source: [Complete root-level source document](../../../03-memory-brain/forget-fence-operation-and-publication-gate.md) — Part 1 of the four-part split reading set derived from the root-level canonical source artifact; it corresponds to source sections 1–5. The root-level file remains the canonical source artifact; this split reading copy does not replace or supersede it.
- Historical lineage: The root-level canonical source artifact `../../../03-memory-brain/forget-fence-operation-and-publication-gate.md` is currently represented by source revision `fad6fd70915f35656ad8ac8c14fa6e2410eed470`. The earlier source revision `f333d17d520658ec07ad95c85f99fbdaef384a66` is retained as historical lineage evidence (commit `bb79adc92cf186bbd3acc7c081b1dff6561b1422`, 80,203 bytes; 626 lines (`wc -l`)); its historical source-body Blob `4da0b61ba3656a768ea56b4a2a24e09da4e21cd5` is preserved as lineage evidence, not as the current source revision or as evidence that the canonical source artifact is missing.
- Chinese counterpart: [Part 1 — 遗忘栅栏原子性、Producer Admission 与发布 Gate](../../zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate-part1.md)
- Source sections: 1–5

## 1. Normative invariants

1. No derivative-capable producer may enqueue, lease, dereference protected source payload, execute, retry, DLQ-replay or publish until a durable ProducerWork registration receipt exists.
2. A producer class must be registered and enabled under a versioned registry before work admission. Unknown, disabled, unregistered or registry-incomplete classes fail closed.
3. ProducerWork registration and Fence installation participate in one linearizable ordering domain for the affected Brain authority and source lineage.
4. A registration concurrent with fence installation is either committed before the fence snapshot and included in its barrier, or ordered after the fence and rejected/quarantined. There is no admitted-but-unaccounted work that can publish.
5. Complete dependency registration is durable before any artifact can be visible. Partial or uncertain registration leaves the artifact private.
6. The latest applicable ForgetFence is checked at the same atomic/linearizable boundary that changes the artifact from private to visible. A prior read or single-use token consumed later without a shared fence is insufficient.
7. PermissionEpoch is independently revalidated at the final gate. ForgetFenceGeneration and PermissionEpoch are different types and namespaces; numeric ordering, comparison or conversion between them is forbidden.
8. Retries and lease replacement preserve ProducerWorkItemId and lineage; AttemptId and LeaseId identify executions, not new admission authority. Recompile uses a new DerivationRunId and an explicit linked child/re-admission decision, never an unlinked work identity.
9. Timeout, lost ACK, expired lease, missing receipt, registry gap, DLQ state, or unavailable latest fence/permission is unresolved and blocks publication/barrier closure.
10. DLQ replay, restore, rebuild, backfill and re-index must reuse or explicitly link the original source lineage and re-run current fence and permission checks before visibility.

## 2. Typed identity and evidence vocabulary

| Type | Owner / scope | Semantics |
|---|---|---|
| ProducerClass | D registry; stable class identity + contract version | Registered category of derivative-capable producer |
| ProducerRegistryVersion | D | Immutable version of producer-class registry and enabled/disabled status |
| ProducerWorkItemId | D ledger | One logical derivative-capable work item across retries/lease changes |
| RegistrationReceipt | D | Durable admission result bound to work ID, request digest, class, source lineage/scope, registry version and registration sequence |
| ProducerRegistrationSequence / HighWater | D ledger | Monotonic position in producer-work ledger; not a canonical cursor, fence generation or permission epoch |
| ForgetFenceGeneration | D Forget authority | Monotonic generation in the ForgetFence namespace |
| ForgetFenceCursor | D | Typed tuple (fence_scope_key, forget_operation_id, fence_generation, target_set_digest); installation CanonicalCommitCursor is separate audit evidence |
| PermissionEpoch | I | Opaque authorization/revocation epoch in I policy namespace |
| DerivedArtifactRef/version | E artifact identity; registered in D inventory | Immutable staged derivative identity/version |
| DependencyRegistrationId / Receipt | D inventory | Stable idempotency identity and durable artifact/source-lineage evidence |
| PublicationOperationId / Receipt | D gate semantics | Stable idempotency identity and final visibility outcome |
| CanonicalCommitCursor | D; one tenant/shard partition | Partition-scoped commit ordering/audit cursor `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`; cross-partition incomparable (per `system-boundaries.md` §§15.6–15.8); not a fence or registration sequence |
| AttemptId / LeaseId / DerivationRunId | E | Attempt, lease and derivation execution identities; never replace WorkItemId |

No arithmetic, numeric comparison, casting or substitution is permitted between ProducerRegistrationSequence, CanonicalCommitCursor, AggregateRevision, LifecycleEventCursor, ForgetFenceGeneration, PermissionEpoch, IndexWatermark or ContextVersion. D evaluates typed fence coverage/freshness for exact target lineage. I evaluates current permission validity.

## 3. Operation contracts

The names below are normative semantic operations, not assertions that public API names or wire schemas exist. Every operation returns a durable receipt or typed non-success result. Request digests are computed over canonicalized typed fields.

### 3.1 RegisterProducerClass

- **Input:** authenticated producer-owner binding; ProducerClassId; owner/module; contract/schema version; permitted source-reference classes; declared derivative/output classes; Scope/security-domain constraints; capabilities (production, replay, rebuild, cleanup-only); idempotency key and canonical request digest.
- **Output:** ProducerClassRegistrationReceipt; ProducerRegistryVersion; status ENABLED, DISABLED or QUARANTINED; effective registry sequence.
- **Idempotency:** same owner + class ID + version + digest returns original receipt. Same identity with different digest returns IDEMPOTENCY_CONFLICT. Rebinding a class to a different owner/capability set requires explicit new version and supersession.
- **Errors:** UNKNOWN_OWNER, AUTHENTICATION_REQUIRED, CLASS_CONFLICT, UNSUPPORTED_SCHEMA, REGISTRY_INCOMPLETE, POLICY_DENIED.
- **Linearization point:** durable commit of registry version/status in authoritative D registry. Work admission must observe a committed enabled version.
- **Rules:** unknown class is never implicitly admitted. Disabling a class blocks new work but does not erase existing registrations; existing work remains in barrier until terminal. If registry completeness is unknown, Forget proof remains open.

### 3.2 RegisterProducerWork

- **Input:** ProducerWorkItemId; ProducerClassId + registry version; authenticated ProducerIdentity binding reference (validated by H/I, not payload claim); source EventRef and/or canonical TypedObjectRefs with exact revisions; source/transitive lineage digest or approved opaque token; ScopeRefs; ForgetOperation/correlation/causation refs; admission CanonicalCommitCursor or D-defined genesis; observed ForgetFenceCursor; current PermissionEpoch/authorization-decision reference; schema version; canonical request digest; optional initial AttemptId/LeaseId.
- **Output:** RegistrationReceipt binding identity fields, ProducerRegistrationSequence, ProducerRegistryVersion, admission fence observation, disposition ACCEPTED, REJECTED, QUARANTINED or CLEANUP_ONLY, and durable lookup key.
- **Idempotency:** same WorkItemId + same canonical digest returns same receipt/sequence. Same ID + different digest returns IDEMPOTENCY_CONFLICT and cannot mutate original registration. Retry does not create a second logical registration.
- **Errors:** UNKNOWN_PRODUCER_CLASS, CLASS_DISABLED, FENCE_CLOSED, FENCE_UNKNOWN, PERMISSION_STALE_OR_DENIED, SCOPE_INVALID, SOURCE_LINEAGE_INVALID, REGISTRY_INCOMPLETE, IDEMPOTENCY_CONFLICT.
- **Linearization point:** durable insertion/acceptance of work ledger row in the same serialization domain used by InstallForgetFence. Sequence is assigned only at this point.
- **Admission rule:** if an active fence covers any source ancestor, ordinary derivative work is rejected or quarantined. A caller-supplied current generation does not make a forgotten ancestor eligible. Only suppression/cleanup work may be admitted post-fence, and it cannot publish ordinary derivatives.
- **EventRef-only ingress:** registration may precede canonical MemoryRef creation. D records EventRef/opaque lineage token, producer, scope and security binding. When canonical refs become available, E must append/link exact refs/revisions before dependency registration/publication. Missing MemoryRef does not permit omitted lineage.

### 3.3 InstallForgetFence

- **Input:** durable ForgetOperationId; I authorization-decision reference; exact target TypedObjectRefs/version families; ScopeRefs; target-set digest; idempotency key + request digest; expected fence state where applicable.
- **Output:** durable ForgetFenceCursor; installation CanonicalCommitCursor; captured ProducerRegistryVersion; captured ProducerRegistrationHighWater; target inventory snapshot/watermark; fence receipt and recoverable outbox intent.
- **Idempotency:** same operation + same target/request digest returns same receipt/generation. Same operation ID with changed target digest returns IDEMPOTENCY_CONFLICT. Re-delivery does not allocate a new generation.
- **Errors:** AUTHORIZATION_REQUIRED, TARGET_SET_INVALID, IDEMPOTENCY_CONFLICT, FENCE_STATE_CONFLICT, REGISTRY_INCOMPLETE, SERIALIZATION_RETRY_EXHAUSTED.
- **Linearization point:** one durable canonical transaction/serializable commit that makes the fence effective and captures producer-registration high-water under the same admission/fence serialization order. The installation CanonicalCommitCursor is audit order, not fence generation.
- **Atomic effects:** suppress target lineage for ordinary reads/publication; allocate next D FenceGeneration; persist target digest and exact refs; capture ProducerRegistrationHighWater and ProducerRegistryVersion; persist inventory snapshot/watermark and outbox intent.
- **Rule:** if registry completeness cannot be shown, known targets may be suppressed but barrier status is BLOCKED_REGISTRY_INCOMPLETE; no canonical suppression completion claim is allowed.

### 3.4 CaptureProducerRegistrationHighWater

- **Input:** ForgetOperationId + ForgetFenceCursor; expected registry version; optional reconciliation checkpoint.
- **Output:** immutable BarrierSnapshotReceipt with captured high-water, registry version, target digest, fence generation and ledger consistency proof/reference.
- **Idempotency:** same fence + snapshot key returns same receipt. Repeated capture cannot advance the barrier for that fence. Later reconciliation checkpoints are explicitly versioned and cannot erase unresolved entries.
- **Errors:** FENCE_NOT_INSTALLED, FENCE_MISMATCH, REGISTRY_INCOMPLETE, LEDGER_GAP, SNAPSHOT_UNAVAILABLE.
- **Linearization point:** consistent snapshot read tied to fence installation transaction/version. If correspondence to installation serialization point cannot be proven, return unavailable, not an approximate high-water.
- **Rule:** this is not a second admission cutoff. InstallForgetFence establishes the immutable cutoff; capture retrieves/verifies it.

### 3.5 RegisterDerivedDependency

- **Input:** DependencyRegistrationId; DerivedArtifactRef/version; ProducerWorkItemId; DerivationRunId; AttemptId/LeaseId; ProducerClass; exact source refs/revisions and EventRefs; direct parent artifact refs + dependency receipt refs; complete lineage digest; ProvenanceRef; ScopeRefs; observed ForgetFenceCursor; current PermissionEpoch/authorization reference; schema version and canonical digest.
- **Output:** DependencyRegistrationReceipt with inventory position, artifact/version, work/run/attempt, source/parent refs and digests, scope, fence observation, permission evidence reference and status REGISTERED, REJECTED or QUARANTINED.
- **Idempotency:** same DependencyRegistrationId + same digest returns original receipt. Same ID + different digest returns IDEMPOTENCY_CONFLICT. Same immutable artifact/version and lineage returns same receipt; changed lineage requires a new immutable artifact version and registration identity.
- **Errors:** WORK_NOT_REGISTERED, WORK_TERMINAL, SOURCE_FENCED, FENCE_UNKNOWN, PERMISSION_STALE_OR_DENIED, LINEAGE_INCOMPLETE, SCOPE_MISMATCH, ARTIFACT_ID_CONFLICT, IDEMPOTENCY_CONFLICT.
- **Linearization point:** durable commit of artifact dependency record and all required edges in D inventory. If inventory spans stores, a proven durable prepare/commit protocol is required; partial edge set is not successful registration.
- **Visibility rule:** receipt is necessary but not sufficient for visibility. Artifact remains private until PublishDerivedIfFenceCurrent commits visibility.

### 3.6 PublishDerivedIfFenceCurrent

- **Input:** PublicationOperationId; DerivedArtifactRef/version; ProducerWorkItemId; DerivationRunId; AttemptId/LeaseId; ProducerClass; all DependencyRegistrationReceipt IDs and lineage digest; ScopeRefs; observed ForgetFenceCursor; current I PermissionEpoch + authorization-decision reference; RegistrationReceipt; request digest; private staging object/version reference.
- **Output:** durable PublicationReceipt binding WorkItem/Attempt, class, source MemoryVersion/Revision refs, ScopeRefs, RegistrationReceipt, observed and authoritative fence decision, PermissionEpoch decision reference, artifact identity, complete dependency evidence, visibility commit ID/cursor and disposition PUBLISHED, REJECTED_FENCED, REJECTED_PERMISSION, REJECTED_INCOMPLETE or QUARANTINED.
- **Idempotency:** same PublicationOperationId + same digest returns original receipt/outcome. Same key + changed digest returns IDEMPOTENCY_CONFLICT. Lost ACK is resolved by lookup of same operation ID; never issue a new key for uncertain commit.
- **Errors:** DEPENDENCY_NOT_DURABLE, REGISTRATION_NOT_DURABLE, WORK_NOT_ACTIVE, ATTEMPT_STALE, LEASE_STALE, FENCE_ADVANCED_OR_COVERS_ANCESTOR, FENCE_UNKNOWN, PERMISSION_EPOCH_STALE_OR_REVOKED, SCOPE_MISMATCH, ARTIFACT_ALREADY_PUBLISHED, IDEMPOTENCY_CONFLICT, STORAGE_ATOMICITY_UNAVAILABLE.
- **Linearization point:** single durable visibility commit at which current D fence and dependency/registration state are validated, I authorization is current/valid, and artifact becomes visible. Fence installation and this commit must serialize in the same consistency domain. If Publish wins, artifact is visible before fence and must be in dependency/barrier inventory. If Fence wins, publication is rejected. No successful gate receipt may precede an independent visibility write.
- **Storage requirement:** preferred semantics are one atomic transaction/CAS spanning gate validation and visibility marker. If stores are separate, the physical storage execution role under Owners D and I governance must provide and prove an equivalent protocol satisfying D's semantic contract: durable hidden prepare; fence/permission validation bound to prepare; commit token/record atomically consumed with visibility CAS; recovery keeps ambiguous artifacts hidden; fence installation serializes against same commit decision. A token replayable after fence advancement, or uncoordinated check-then-write, is invalid.
- **Permission rule:** PermissionEpoch is checked for current validity/equality under I's authoritative semantics, never numerically compared with FenceGeneration. If I cannot provide a current decision at visibility boundary, fail closed.
- **Lineage rule:** check every source ancestor and target scope, not merely immediate parent/artifact ID. New artifact ID or recompile cannot reset lineage eligibility.

### 3.7 CompleteProducerWork

- **Input:** ProducerWorkItemId; final AttemptId/LeaseId; disposition; all output artifact refs and dependency/publication receipts; canonical commit refs where applicable; terminal reason/error class; proof no further attempt can publish; producer owner binding; request digest.
- **Output:** ProducerWorkTerminalReceipt; barrier ledger state; unresolved-output count; reconciliation cursor.
- **Idempotency:** same work ID + same terminal digest returns same receipt. Conflicting terminal digest returns TERMINAL_CONFLICT; no silent overwrite/downgrade.
- **Errors:** WORK_UNKNOWN, WORK_NOT_REGISTERED, OUTPUT_UNRECONCILED, PUBLICATION_UNKNOWN, LEASE_STILL_VALID, REPLAY_STILL_POSSIBLE, TERMINAL_CONFLICT, EVIDENCE_INCOMPLETE.
- **Linearization point:** durable terminal disposition commit in D barrier ledger after evidence validation. Lease expiry, queue deletion, worker shutdown and DLQ parking are not terminal evidence.
- **Rule:** terminal disposition is monotonic. A later-discovered derivative/publication invalidates current barrier proof and reopens reconciliation without rewriting history.

### 3.8 ResolveProducerWork

- **Input:** ProducerWorkItemId + original registration digest; optional AttemptId/LeaseId; DependencyRegistrationId and/or PublicationOperationId; caller correlation ID.
- **Output:** authoritative RegistrationReceipt, dependency receipts, PublicationReceipt, terminal receipt, current lease/attempt status and barrier membership.
- **Idempotency:** read-only and repeatable; lookup never creates work or advances a fence.
- **Errors:** WORK_UNKNOWN, DIGEST_MISMATCH, RECEIPT_NOT_RETAINED, AUTHORIZATION_REQUIRED, LEDGER_UNAVAILABLE.
- **Linearization point:** consistent read from authoritative ledger/receipt store at defined snapshot. If current state cannot be established, return UNKNOWN; caller remains fail-closed.
- **Rule:** recovery reuses original IDs/digests. Timeout alone implies neither success nor failure.

### 3.9 ReconcileForgetBarrier

- **Input:** ForgetOperationId + ForgetFenceCursor; BarrierSnapshotReceipt; registry version; dependency inventory snapshot/cursor; reconciliation checkpoint; target inventory/watermark; terminal and publication receipts.
- **Output:** BarrierReconciliationReceipt with exact high-water, included work count, terminal count, open/expired/DLQ/unknown count, dependency inventory watermark, late derivative count, unresolved registry gaps and disposition DRAINED, OPEN_WORK, OPEN_DEPENDENCY, REGISTRY_GAP, LATE_DERIVATIVE or UNKNOWN.
- **Idempotency:** same snapshot/checkpoint returns same deterministic receipt. New evidence creates append-only reconciliation receipt; prior receipts remain auditable.
- **Errors:** FENCE_UNKNOWN, SNAPSHOT_MISMATCH, LEDGER_GAP, DEPENDENCY_INVENTORY_GAP, REGISTRY_INCOMPLETE, RECONCILIATION_UNAVAILABLE.
- **Linearization point:** consistent read/snapshot over barrier ledger, dependency inventory and target inventory at explicit versioned checkpoints. DRAINED is valid only for those immutable checkpoints; later-discovered pre-fence work or late derivative invalidates current completion and forces reconciliation.
- **Rule:** only D asserts D-local canonical barrier result. I decides whether it suffices for global Forget; it is not physical-erasure evidence.

## 4. Unified Registration / Fence / Publish State Machines (Canonical Single-Enum Convergence)

To eliminate dual-naming divergence between §4, Phase 3.6 §3, and Phase 3.6.2, this specification freezes **one canonical enum** per state machine across the entire document:

- **`ProducerClass`:** `UNREGISTERED -> ENABLED -> DISABLED | QUARANTINED`. New admission requires `ENABLED`; existing work remains tracked in all active barriers.
- **`ProducerWork` (Canonical 10-state enum; single authoritative table in Phase 3.6 §3.1):** `Registered`, `CapturedByBarrier`, `Staged`, `DependencyRegistered`, `PublishEligible`, `Published`, `Suppressed`, `Rejected`, `RetryPending`, `Terminal` (starting from logical `ABSENT` prior to durable `RegisterProducerWork`). Phase 3.6 §3.1 is the sole normative state table and defines the deterministic many-to-one projection from E's canonical compiler state machine (`04-memory-compiler/compiler-state-and-producer-admission.md` §2), aligned with `03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md` §3.
  - Execution sub-phases (`QUEUED`, `LEASED`, `RUNNING`) are execution-attempt sub-statuses owned by `AttemptId`/`LeaseId` within `Registered` or `RetryPending` and MUST NOT be modeled as conflicting top-level barrier states.
  - **Mandatory `PublishEligible` revocation edges:** `PublishEligible` is a revocable pre-commit evaluation, NEVER a durable bearer permit. Any change to `ForgetFenceCursor`, `PermissionEpoch`, lease liveness, or lineage prior to atomic visibility commit MUST transition `PublishEligible -> Suppressed | Rejected | RetryPending`.
  - Retry returns to `RetryPending -> Registered` with the same `WorkItemId` and a new `AttemptId`/`LeaseEpoch`. DLQ parking or retry-budget exhaustion alone remains barrier-open and is NEVER `Terminal`. **Active-`ForgetFence` auto-convergence for `DLQ_PARKED` (Issue #3094):** whenever an active `ForgetFence` covers the source lineage of a `DLQ_PARKED` work item (projected to `RetryPending` and tracked as a `barrier-open` `BarrierSnapshot` member), the producer MUST NOT wait for manual DLQ replay; after authorized fence-lineage suppression validation, it revokes all pending attempts/replay paths, transitions `DLQ_PARKED -> SUPPRESSED_QUARANTINED` (`Suppressed`), submits `CompleteProducerWork`, and enters `TERMINAL` (`Terminal`) upon D's immutable `ProducerWorkTerminalReceipt` (retaining fail-closed `UNKNOWN_RECONCILIATION` / `DLQ_PARKED` if fence, authorization, or rollback verification is unavailable), preventing permanent `BARRIER_OPEN` deadlock. Lease expiry is an attempt condition, not `Terminal`. Suppression/quarantine enters `Terminal` only after durable no-publication evidence. Recompile creates a new `DerivationRunId` explicitly linked to original lineage.
- **`ForgetOperation` (Canonical 8-state enum, aligned with Phase 3.6.2):** 6 happy-path progression states (`Requested -> FenceEstablished -> InventoryOpen -> BarrierDraining -> TargetReconciliation -> CanonicalSuppressionComplete`) plus 2 non-happy-path operational states: `Blocked` (reopenable upon reconciliation) and `Failed` (terminal failure disposition; distinct from `CanonicalSuppressionComplete`). Legacy shorthand `FENCE_INSTALLED`, `BARRIER_OPEN`, `BARRIER_DRAINED`, `D_CANONICAL_SUPPRESSION_PROVEN` map 1:1 to `FenceEstablished`, `InventoryOpen`, `BarrierDraining`, and `CanonicalSuppressionComplete`. Registry gap, late derivative, unknown lease/publication, or missing dependency transitions to `Blocked` and reopens proof.
- **`Publish` (Visibility commit boundary):** `PRIVATE_STAGED -> DEPENDENCIES_DURABLE -> FINAL_GATE_PENDING -> (atomic fence + permission + visibility commit via PublicationGateCommitProof) -> VISIBLE`. Any rejection remains private/quarantined (`ABORTED_HIDDEN`). There is no intermediate "gate approved, artifact visible later" permission state.

## 5. Registration/Fence race: only two legal outcomes

Registration and fence installation MUST serialize on a shared D consistency boundary or formally proven equivalent.

| Serialization winner | Required result | Barrier membership | Publication eligibility |
|---|---|---|---|
| RegisterProducerWork commits first | Durable receipt with sequence s; fence captures high-water H >= s | Included in immutable pre-fence barrier | May continue only subject to final gate; if fence covers source, suppress before publication |
| InstallForgetFence commits first | Fence effective and captures H; later registration observes fence | Not admitted as ordinary derivative work; reject/quarantine or cleanup-only | No ordinary publication |
| Concurrent/ambiguous commit | Resolve by stable ID/digest; authoritative order selects one of above | Included iff registration commit precedes fence point | Unknown remains private and cannot publish |

There is no valid result in which accepted registration is absent from captured high-water. There is no valid result in which post-fence ordinary work for a covered source is accepted. If implementation cannot prove which operation linearized first, return/retain UNKNOWN and block execution/publication until reconciliation.

<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
