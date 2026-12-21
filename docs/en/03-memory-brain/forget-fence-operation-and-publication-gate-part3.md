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
      last_verification_note: "Split reading copy (Part 3, English) of the root canonical source artifact 03-memory-brain/forget-fence-operation-and-publication-gate.md. Ownership is aligned to Owners A–I per system-boundaries.md §16.3 (Owner D for canonical Fence/Cursor & publish gate; Owner I for anti-rollback Witness; no tenth Owner). Implementation and conformance verification remain OPEN/Unverified."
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
    canonical_scope_id: "memory-brain/forget-fence-publication-gate-part3"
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
    zh-CN: "docs/zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate-part3.md"
  steward: "Owner D (canonical Fence/Cursor & publish gate) & Owner I (anti-rollback Witness & global Forget); no tenth Owner outside Owners A–I"
---

# Forget Fence Atomicity — Part 3: Phase 3.6 Linearization and Proof Matrix

- Document ID: D-FORGET-GATE-001-P3
- Source revision: fad6fd70915f35656ad8ac8c14fa6e2410eed470
- Source: [Complete root-level source document](../../../03-memory-brain/forget-fence-operation-and-publication-gate.md) — Part 3 of the four-part split reading set derived from the root-level canonical source artifact; it corresponds to the Phase 3.6 linearization and proof-matrix material. The root-level file remains the canonical source artifact; this split reading copy does not replace or supersede it.
- Historical lineage: The root-level canonical source artifact `../../../03-memory-brain/forget-fence-operation-and-publication-gate.md` is currently represented by source revision `fad6fd70915f35656ad8ac8c14fa6e2410eed470`. The earlier source revision `f333d17d520658ec07ad95c85f99fbdaef384a66` is retained as historical lineage evidence (commit `bb79adc92cf186bbd3acc7c081b1dff6561b1422`, 80,203 bytes; 626 lines (`wc -l`)); its historical source-body Blob `4da0b61ba3656a768ea56b4a2a24e09da4e21cd5` is preserved as lineage evidence, not as the current source revision or as evidence that the canonical source artifact is missing.
- Chinese counterpart: [第 3 部分 — Phase 3.6 线性化与证明矩阵](../../zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate-part3.md)

# Phase 3.6 — Forget Fence Linearization & Atomicity Semantics

**Owner:** Session D — Memory Brain Principal Architect  
**Status:** D-owned domain semantics DECIDED; E/Storage enforcement, I authorization freshness and cross-module conformance OPEN.  
**Authority:** This addendum is normative for D's Canonical Forget semantics. It does not select a database, claim a deployed transaction protocol, or assert implementation/test success.

## 1. Forget Atomicity Invariants

### 1.1 Unique safety invariant

For every derivative-capable Producer Work item W and every artifact A derived directly or transitively from W:

> **A must never enter any retrievable, deliverable, indexable, inferable, externally enumerable or otherwise consumer-visible state unless W is durably registered, W is accounted for by every applicable installed Forget barrier, the complete dependency lineage is durably registered, and the final visibility decision validates the current applicable ForgetFence and current I authorization/PermissionEpoch for the exact Principal, Scope and artifact.**

Equivalent fail-closed form:

> Any Producer Work that is not captured by an applicable Forget Barrier, or that has not passed the current Fence and Authorization checks at the final visibility boundary, MUST NOT cause a derivative to become visible.

No queue, lease, worker-local state, staged object, accepted event, dependency receipt, gate response, cached authorization result, outbox message, replay token or historical publication receipt independently grants visibility.

### 1.2 Distinct durable stages

| Stage | Meaning | Required durable evidence | Does not mean |
|---|---|---|---|
| Work Registration | D admits one stable logical ProducerWorkItemId with source/lineage/scope binding | RegistrationReceipt, request digest, ProducerRegistryVersion, ProducerRegistrationSequence, disposition | Work has been captured by a later fence |
| Barrier Capture | InstallForgetFence snapshots all accepted work ordered before its linearization point | ForgetFenceCursor, immutable BarrierSnapshotReceipt, ProducerRegistrationHighWater, registry version and target digest | Captured work is allowed to publish |
| Dependency Registration | Complete artifact identity and required direct/transitive source edges are committed to D's dependency inventory | DependencyRegistrationReceipt(s), complete-set/lineage digest and inventory position | Artifact is visible |
| Staging | E or another producer writes immutable candidate bytes/metadata into a private namespace | ArtifactRef/version, payload digest, private-stage identity and WorkItemId | Artifact is registered or visible |
| Publish Authorization | Final gate verifies work, attempt/lease, dependencies, current fence, current PermissionEpoch and Principal/Scope authorization | Immutable gate decision bound to exact IDs, digests and current authority decisions | Visibility has committed |
| Durable Commit | One externally observable commit makes the publication decision and authoritative visibility state durable together, or a proven equivalent protocol completes | PublicationReceipt, commit identity/cursor, authoritative visibility marker and recovery evidence | All consumers have refreshed their caches |
| Artifact Visibility | Consumers can discover/read/deliver the artifact through the authoritative visibility predicate | Committed PUBLISHED receipt and current fence/authorization enforcement at protected reads | Physical erasure or global Forget completion |
| Terminal Disposition | D closes the logical work item only after every output and every future publication path is accounted for (including authorized active-`ForgetFence` auto-convergence of `DLQ_PARKED` items via `Suppressed -> Terminal`) | ProducerWorkTerminalReceipt, final attempt/lease epoch, output/dependency/publication inventory and no-future-publication evidence | Queue deletion, lease expiry, DLQ parking alone, retry-budget exhaustion alone, or worker exit |

Stage ordering is normative, but not every work item must reach every stage. Rejected, suppressed or cleanup-only work may terminate without staging or publication. A stage receipt is not a substitute for a later stage's receipt.

### 1.3 Barrier and visibility rules

1. Registration is durable before enqueue, lease acquisition, protected payload dereference, execution, retry, DLQ replay or publication.
2. Registration and fence installation share one linearizable ordering domain per affected Canonical Memory authority and applicable lineage.
3. Every accepted registration ordered before fence installation is included in the immutable captured high-water. A registration ordered after the fence is rejected/quarantined or explicitly admitted as cleanup-only with no ordinary publication capability.
4. Barrier capture makes pre-fence work accountable; it does not grant permission to publish.
5. Complete dependency registration precedes visibility. Incomplete, partial or unknown dependency registration leaves the artifact private.
6. Final publication validates every source ancestor, target, ScopeRef, current fence and current I authorization at the visibility linearization point.
7. Any uncertain commit, missing receipt, unavailable authority, stale lease, stale PermissionEpoch, unknown fence, incomplete lineage or unresolved idempotency outcome is non-visible and unresolved.
8. Lease expiry, DLQ parking alone, retry-budget exhaustion alone, retry delay, process disappearance and queue deletion never close the logical work item; however, when an active `ForgetFence` covers a `DLQ_PARKED` item's source lineage, authorized fence-suppression auto-convergence (`DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`) revokes all replay paths and commits `ProducerWorkTerminalReceipt` so the barrier drains without manual DLQ replay.
9. A late derivative or newly discovered lineage edge invalidates the current barrier proof and requires suppression plus reconciliation; history is not silently rewritten.
10. No consumer may bypass the authoritative visibility predicate by reading staging storage, object paths, caches, indexes, outbox payloads, delivery queues or stale snapshots directly.

## 2. Operation Linearization Table

A linearization point is the single durable event that determines the externally observable order. The evidence below is a required contract, not a claim that the current system already emits it.

| Operation / race | Linearization point | Only legal outcomes | Minimum durable evidence |
|---|---|---|---|
| RegisterProducerWork vs InstallForgetFence | Commit of either operation under the same authority/lineage serialization domain | Registration first: accepted sequence s is included with s <= captured H. Fence first: ordinary work is rejected/quarantined or cleanup-only. No accepted-but-uncaptured work | RegistrationReceipt + sequence + digest; ForgetFence receipt + generation + immutable H + install cursor; shared ordering/commit evidence |
| RegisterDerivedDependency vs InstallForgetFence | Commit of complete dependency set under the same applicable fence serialization domain | Dependency first: complete artifact/edges are durable and included in fence reconciliation; fence first: covered lineage registration is rejected/quarantined and artifact remains private | DependencyRegistrationReceipt + complete lineage digest + inventory position; fence receipt/H; commit order |
| PublishDerivedIfFenceCurrent vs InstallForgetFence | Atomic/linearizable visibility commit ordered against fence installation | Publish first: artifact was visible before fence and is in dependency/barrier inventory for suppression/reconciliation. Fence first: publish rejects/quarantines. No third state | PublicationReceipt + visibility commit identity; authoritative fence receipt/generation; dependency receipts; serialized commit trace |
| PublishDerivedIfFenceCurrent vs Permission Revocation | Phase 1 Mode A: shared `brain.sqlite` `BEGIN IMMEDIATE` serialization point (`authz_revocation_fence(policy_domain_id PK, current_revocation_epoch, current_authz_fence_token)`) where Owner I revocation advances `current_revocation_epoch`/`current_authz_fence_token` and Txn 2 executes the atomic CAS `current_revocation_epoch <= attested_revocation_epoch` AND `current_authz_fence_token == authz_fence_token` | Revocation first (CAS fails): reject/abort fail-closed with zero visibility. Publication first (CAS succeeds): publication linearized strictly before revocation; subsequent revocation applies prospectively under I policy. Any expiry, clock-domain/lease-epoch mismatch, or unverifiable state remains hidden | I `permission_attestation` (`attested_revocation_epoch`, `authz_fence_token`, `attestation_mode`, `boot_id`, `clock_epoch`, `lease_epoch`, `expires_at_mono_ms`, `valid_at_intent_id`), `authz_revocation_fence` CAS trace, and `PublicationGateCommitProof`. Phase 1 Mode A spec SPEC_CONVERGED; Phase 2+ cross-service distributed ordering `PHASE2_DEFERRED`; runtime verification `NOT RUN` |
| CompleteProducerWork vs Crash Recovery | Commit of immutable terminal disposition in D barrier ledger | Terminal commit first: recovery returns same terminal receipt. Crash before terminal commit: work remains open and recovery reconciles same WorkItemId. Never infer terminal from disappearance | ProducerWorkTerminalReceipt + final AttemptId/LeaseEpoch + output accounting digest + terminal commit cursor |
| ResolveProducerWork after uncertain outcome | Consistent authoritative read of the original stable ID/digest | Return original receipt/state or UNKNOWN; lookup never creates a second operation | Lookup key, original digest, authoritative ledger snapshot/version and returned receipt |
| ReconcileForgetBarrier | Consistent read over immutable barrier/dependency/target checkpoints | DRAINED only for exact named checkpoints; later evidence creates a new checkpoint or reopens proof | BarrierSnapshotReceipt, registry version, high-water, dependency inventory position, reconciliation receipt and unresolved counts |

**Permission race qualification (Phase 1 Mode A Closed Linearization):** D does not own I's PermissionEpoch or revocation policy. Under Phase 1 Mode A (`SQLiteDurabilityProfile-V1`), the cross-boundary serialization contract between Owner I revocation and Txn 2 visibility commit is closed at the shared `brain.sqlite` `authz_revocation_fence` row via atomic CAS (`SPEC_CONVERGED`; zero TOCTOU). A stale cached ALLOW, caller-supplied epoch, or numeric comparison with `ForgetFenceGeneration` is never sufficient. Phase 2+ multi-service distributed revocation ordering remains `PHASE2_DEFERRED`, and Tier 2 runtime fault-injection proof remains `NOT RUN / RUNTIME_UNVERIFIED` (fail-closed until verified).

**Phase 1 Txn 2 Closed Authorization Linearization & Atomic CAS Contract (Issue #4245):** Under Phase 1 Mode A `SQLiteDurabilityProfile-V1` (Txn 1 prepare hidden intent -> Rank 0 lock-free Owner I authorization -> Txn 2 atomic visibility commit with zero outbound RPCs inside `BEGIN IMMEDIATE`), a local `PermissionEpoch` high-water mark alone MUST NOT be treated as proof of Owner I's latest authoritative state at Txn 2 commit. Every Owner I revocation for `policy_domain_id` MUST atomically advance `authz_revocation_fence.current_revocation_epoch` and rotate `current_authz_fence_token` in `brain.sqlite` before completing. Txn 2 MUST consume an Owner I signed `permission_attestation` (`{ policy_domain_id, permission_epoch_opaque, attested_revocation_epoch, authz_fence_token, decision_ref, decision_nonce, valid_at_intent_id, boot_id, clock_epoch, lease_epoch, expires_at_mono_ms, attestation_mode }`) explicitly bound to `(boot_id, clock_epoch, lease_epoch)` under one of two mutually explicit modes: (a) `CONTIGUOUS_WATERMARK` (gap-free `revocation_seq_watermark` within Owner I's bounded freshness window materialized into `authz_revocation_fence`), or (b) `SYNC_REVALIDATION_CREDENTIAL` (used whenever local stream continuity has any gap, lag, disconnect, or expiry, where Rank 0 synchronous authoritative revalidation issues a short-lived `intent_id`-bound credential pinning `attested_revocation_epoch`, `authz_fence_token`, `(boot_id, clock_epoch, lease_epoch)`, and monotonic `expires_at_mono_ms`, without requiring a contiguous local stream). Inside Txn 2 `BEGIN IMMEDIATE`, the gate MUST verify signature, `valid_at_intent_id == intent_id`, exact clock-domain and lease-epoch equality (`permission_attestation.boot_id == storage_clock_domain.current_boot_id`, `permission_attestation.clock_epoch == storage_clock_domain.clock_epoch`, and `permission_attestation.lease_epoch == current_intent.lease_epoch` — and for compile-outbox-backed publications, full end-to-end identity, immutable outbox/payload-digest, and lease equality: `incoming.compile_intent_id == current_outbox.compile_intent_id == current_intent.intent_id == permission_attestation.valid_at_intent_id`, `incoming.outbox_id == current_outbox.outbox_id`, `incoming.payload_digest == current_outbox.payload_digest`, and `incoming.lease_fence_token == current_outbox.lease_fence_token == current_intent.lease_epoch == permission_attestation.lease_epoch` per the atomic 1:1 binding invariant in `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` §2, immediately failing closed and rejecting any mismatch or divergence with `LEASE_EPOCH_STALE`), unexpired monotonic bound (`now_mono_ms <= expires_at_mono_ms` strictly within that `(boot_id, clock_epoch)` domain), mode-specific freshness (contiguous stream only for `CONTIGUOUS_WATERMARK`), AND the shared atomic CAS assertion `authz_revocation_fence.current_revocation_epoch <= attested_revocation_epoch` AND `authz_revocation_fence.current_authz_fence_token == authz_fence_token` (zero TOCTOU). Any restart (`boot_id` or `clock_epoch` change) or lease renewal/re-lease (`lease_epoch` increment) invalidates prior attestations and forces fresh Rank 0 re-authorization, eliminating cross-restart or post-renewal monotonic clock reset false-valid windows. Any CAS mismatch, clock-domain/lease-epoch mismatch, expiry, or unverifiable state MUST fail closed and keep the staged artifact and intent hidden (non-visible; MUST NOT publish).

## 3. Producer Work State Machine

### 3.1 States (Single Authoritative `ProducerWork` Table & Deterministic Many-to-One E Projection)

This table is the **single authoritative `ProducerWork` state definition** across §4, Phase 3.6, and Phase 3.6.2, and establishes the deterministic many-to-one projection from E's canonical compiler state machine (`04-memory-compiler/compiler-state-and-producer-admission.md` §2) onto D's 10-state enum (aligned with `03-memory-brain/forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md` §3). Pre-registration E states (`RECEIVED`, `VALIDATING`, `ACCEPTED`, `D_REGISTRATION_PENDING`) project to D logical `ABSENT` prior to durable `RegisterProducerWork`.

| State (D Canonical 10-State Enum) | Meaning | Publication capability | Deterministic Many-to-One E State Projection (`compiler-state-and-producer-admission.md` §2) |
|---|---|---|---|
| `Registered` | Stable WorkItemId and durable D registration receipt exist | None until later checks | `REGISTERED` (with attempt/execution sub-phases `QUEUED`, `LEASED`, `RUNNING` owned by `AttemptId`/`LeaseId`) |
| `CapturedByBarrier` | Canonical top-level state entered via `Registered -> CapturedByBarrier` when an installed fence's immutable `BarrierSnapshot` captures the registration sequence (`ProducerRegistrationSequence <= ProducerRegistrationHighWater`) | None by virtue of capture (`CapturedByBarrier -> Staged` allowed solely for already-running pre-fence work without conferring publish permission) | Pre-fence `REGISTERED` / in-flight `RUNNING` captured in `BarrierSnapshot` (existing pre-fence `AttemptId`/`LeaseId` only; later pre-terminal states `Staged`, `DependencyRegistered`, `PublishEligible`, `RetryPending` remain tracked as `barrier-open` snapshot members so every canonical E state projects unambiguously to a single D enum value) |
| `Staged` | Candidate artifact exists only in private staging | Forbidden | `STAGED_PRIVATE`, `DEPENDENCY_REGISTRATION_PENDING` |
| `DependencyRegistered` | Complete dependency set is durably recorded | Forbidden until final gate | `DEPENDENCIES_COMPLETE` |
| `PublishEligible` | All preconditions currently appear satisfied; this is a revocable evaluation, not a durable permit | No standalone capability; must revalidate at commit | `PREPARE_HIDDEN`, `DECISION_PENDING`, `COMMIT_DECIDED`, `OWNER_COMMIT_PENDING` (all remain hidden/revocable until visibility commit readback) |
| `Published` | Exact artifact/version has a committed PUBLISHED receipt and authoritative visibility marker | Only while current read-time fence/authorization checks permit | `PUBLISHED` |
| `Suppressed` | Work/output is durably prevented from ordinary publication or exposure | Forbidden | `ABORT_DECIDED`, `SUPPRESSED_QUARANTINED` |
| `Rejected` | Admission, dependency or publication was durably denied | Forbidden | `REJECTED` |
| `RetryPending` | Same logical WorkItemId remains open; a new attempt may be issued after fresh checks | Forbidden for stale/currently unvalidated attempt | `RETRY_QUEUED`, `DLQ_PARKED` |
| `Terminal` | Durable final disposition proves no unresolved or future publication path remains | Forbidden except a separately registered, authorized new work item not derived from a fenced lineage | `TERMINAL` |

> **Fail-closed `UNKNOWN_RECONCILIATION` projection (aligned with `forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md` §3):** E's `UNKNOWN_RECONCILIATION` (corresponding to D Phase 3.6.2 `OUTCOME_UNKNOWN`) MUST NOT project to `RetryPending` as a retryable state that mints a new `AttemptId`/`LeaseEpoch`. Instead, it projects as a fail-closed, `barrier-open` reconciliation hold preserving the pre-ambiguity D state (`PublishEligible` / `RetryPending` / `CapturedByBarrier` / Phase 3.6.2 `OUTCOME_UNKNOWN`) with attempts frozen (no new `AttemptId`/`LeaseEpoch`, zero visibility, nonterminal) until the owning authority (D / I / Coordinator) resolves the original operation ID and digest.

### 3.2 Allowed transitions and guards

- ABSENT -> Registered: only after durable RegisterProducerWork acceptance.
- Registered -> CapturedByBarrier: only when a committed fence snapshot includes the registration sequence.
- Registered -> Staged: only after valid receipt and current pre-execution authorization/fence checks.
- CapturedByBarrier -> Staged: may occur for already-running pre-fence work, but does not confer publish permission; the final gate still applies.
- Staged -> DependencyRegistered: only after the complete required dependency set has durable receipts.
- DependencyRegistered -> PublishEligible: only after current work/attempt/lease, source revisions, Scope, Fence and Permission checks pass.
- PublishEligible -> Published: only at the atomic/linearizable visibility commit with a committed `PublicationReceipt` and `PublicationGateCommitProof` (`intent_state = COMMITTED_VISIBLE`).
- PublishEligible -> Suppressed | Rejected | RetryPending: mandatory revocation/rollback transition whenever `ForgetFenceCursor` advances, `PermissionEpoch` revokes/stales, lease expires, or lineage fails validation before atomic visibility commit (leaving `intent_state = ABORTED_HIDDEN`).
- Any nonterminal state -> Suppressed: only with durable suppression/quarantine evidence and proof that no attempt can later publish.
- Any admission/gate state -> Rejected: only with a durable typed rejection receipt.
- Registered/CapturedByBarrier/Staged/DependencyRegistered -> RetryPending: only while preserving WorkItemId and lineage; old attempt/lease is invalidated.
- **RetryPending (`DLQ_PARKED`) -> Suppressed -> Terminal (active-`ForgetFence` auto-convergence, Issue #3094):** when an active `ForgetFence` covers a `DLQ_PARKED` item's source lineage, authorized fence-suppression validation revokes all DLQ/outbox replay paths, isolates staged data, transitions directly to `Suppressed`, and submits `CompleteProducerWork` to commit `ProducerWorkTerminalReceipt` (`Terminal`) without requiring manual DLQ replay.
- RetryPending -> Registered: same logical registration is resolved, then a fresh AttemptId/LeaseEpoch is established; it is not a new admission.
- Published/Suppressed/Rejected -> Terminal: only after all outputs and future publication paths are accounted for and D commits terminal evidence.
- Terminal is immutable for that work identity. Late evidence does not rewrite it; it invalidates/reopens the applicable Forget proof and creates an audited reconciliation obligation.

No transition from an unregistered, unknown, partially registered, stale-authorization, stale-fence or incomplete-dependency state may enter Published. PublishEligible is not a bearer token and expires whenever any bound precondition changes.

### 3.3 Retry, lease and replay identity

WorkItemId is the root barrier identity across retry, lease replacement, DLQ replay and worker recovery. AttemptId, LeaseId and monotonic LeaseEpoch identify executions only. A replaced or expired attempt cannot register dependencies, publish or terminalize using stale lease evidence. Recompile creates a new DerivationRunId explicitly linked to the original source lineage and requires an explicit D admission/re-admission decision; it cannot reset lineage or bypass an active fence.

## 4. Fence / Permission Dual Validation Contract

FenceGeneration and PermissionEpoch are independent typed namespaces owned by different authorities.

Before the final visibility commit, all of the following must be true:

1. **Current Fence:** D establishes the latest applicable ForgetFence for the artifact, every source ancestor and the exact target/version family. Unknown or unavailable fence means deny.
2. **Current Permission:** I establishes the current PermissionEpoch and authorization decision under its policy-domain semantics; at Phase 1 Mode A Txn 2 final commit, the gate MUST consume an `intent_id`-bound `permission_attestation` in either `CONTIGUOUS_WATERMARK` or `SYNC_REVALIDATION_CREDENTIAL` mode and atomically pass the shared `authz_revocation_fence` CAS (`current_revocation_epoch <= attested_revocation_epoch` AND `current_authz_fence_token == authz_fence_token`, zero TOCTOU); a local `PermissionEpoch` high-water mark alone is insufficient. Stale, revoked, CAS-mismatched, expired, unknown, or unavailable decision means deny and keep the artifact hidden (fail-closed; MUST NOT publish).
3. **Principal binding:** the authenticated Principal/ProducerIdentity is validated by I/H trust mechanisms; payload identity is not proof.
4. **Scope authorization:** every source and target ScopeRef is valid and authorized for the authenticated Principal and producer operation. Scope mismatch or missing binding means deny.
5. **Work state:** the WorkItemId is durably registered, nonterminal, in the correct Forget barrier disposition, and its producer class is enabled for the operation.
6. **Attempt/lease state:** AttemptId and LeaseId (when used) are current; the LeaseEpoch has not been superseded or expired.
7. **Dependency state:** every required direct and transitive dependency receipt is durable, complete, immutable and bound to the exact artifact/version, WorkItemId and lineage digest.
8. **Artifact binding:** the staged artifact identity/version and payload digest match the publication request and dependency receipts.
9. **Atomic visibility:** the above predicates and the transition to visible are one externally observable linearization point or a proven equivalent crash-safe protocol.

Forbidden:
- comparing, incrementing, converting or substituting PermissionEpoch and ForgetFenceGeneration;
- treating admission-time authorization or observed fence as final authorization;
- treating a D fence receipt as I permission;
- treating an I permission decision as exemption from a D fence;
- accepting an old single-use token without revalidating the current fence and permission at visibility commit;
- relying on a local `PermissionEpoch` high-water mark alone at Txn 2 commit or omitting the shared `authz_revocation_fence` atomic CAS (`current_revocation_epoch <= attested_revocation_epoch` and `current_authz_fence_token == authz_fence_token`);
- exposing an artifact while any required check is unknown.

## 5. Storage Semantic Requirements (implementation-neutral)

D specifies observable semantics only. Storage may choose a database transaction, linearizable conditional write/CAS, coordinator, durable prepare/commit protocol, distributed transaction or another mechanism, provided it proves the same externally observable behavior.

Storage MUST demonstrate:

1. A durable total order between RegisterProducerWork and InstallForgetFence for each applicable authority/lineage.
2. Fence installation and captured ProducerRegistrationHighWater are one indivisible observable decision; retries return the same generation and H.
3. Complete dependency registration is durable before visibility; partial/unknown sets are not publishable.
4. Final fence + permission + work/lease + dependency validation is bound to the visibility commit. A prior check followed by an unrelated write is insufficient.
5. The successful PublicationReceipt and authoritative visibility marker cannot disagree after crash, failover, retry or restore.
6. Stable IDs and canonical request digests make all operations idempotent; same ID/digest returns the original result; same ID/different digest conflicts.
7. Unknown commit outcomes are queryable by the original ID and remain hidden until resolved.
8. Lease replacement has a monotonic fencing epoch or equivalent condition that rejects stale workers.
9. Outbox delivery is replayable/idempotent but is not itself the safety serialization mechanism.
10. Every consumer path uses the authoritative visibility predicate; staging bytes, object URLs, indexes, caches, delivery queues and rebuilds cannot bypass it.
11. Restore/rebuild begins quarantined and reapplies the current independent Forget and revocation control state before serving.
12. Durability, replication, failover, isolation, read consistency, retention and backup behavior are evidenced for the actual deployed configuration.

D does not mandate a particular database, SQL isolation level, lock type, vendor feature or physical topology. A proposed mechanism is not accepted merely because its description sounds serializable.

### 5.1 Explicit rejection criteria

D rejects any proposed realization that permits:
- local fence read followed by independent visibility write;
- queue ordering or process-local mutex as the sole registration/fence order;
- accepted work omitted from captured H;
- partial dependency set followed by visible artifact;
- gate ACK followed by a separately exposed artifact without a commit-bound protocol;
- replayable/stale publication token after fence advancement or permission revocation;
- lease expiry or DLQ parking to close the barrier;
- direct object-store/index/cache/delivery reads that bypass committed visibility;
- recovery from an older snapshot that serves before current control-ledger replay;
- unknown outcome interpreted as success.

The current Storage proposal's shared transactional coordinator is directionally compatible with these requirements, but remains PROPOSED / NOT IMPLEMENTED / NOT VERIFIED. D does not certify it.

## 6. Fault / Race Proof Matrix

All rows below are required conformance scenarios. Evidence names are required artifacts to retain; they are not claims that such evidence currently exists.

| # | Scenario and operation sequence | Required linearized result | Required durable evidence | Forbidden result |
|---:|---|---|---|---|
| 1 | Registration and fence installation start concurrently; both contend for the same authority/lineage order | Registration first => accepted sequence <= captured H and work remains barrier-open. Fence first => reject/quarantine or cleanup-only. Exactly one order | RegistrationReceipt/digest/sequence; FenceReceipt/generation/H/snapshot; authoritative ordering trace | Accepted work outside H but able to execute/publish |
| 2 | Fence commit succeeds; response/ACK is lost; caller retries InstallForgetFence | Same ForgetOperationId/digest resolves to the same generation, H and snapshot; no recapture | Durable fence row/receipt, operation digest, original H, lookup result, outbox event ID | New generation or later H allocated on retry; caller assumes failure and forks operation |
| 3 | Complete dependency registration commits; process crashes before receiving ACK or before publish | Dependency receipt/edges remain durable; artifact remains private; recovery resolves same DependencyRegistrationId/digest and rechecks fence/permission | DependencyRegistrationReceipt, complete edge-set digest, inventory position, private visibility state, recovery lookup | Crash causes partial visible artifact or duplicate dependency identity |
| 4 | Publish visibility commit succeeds; response/ACK is lost | Same PublicationOperationId/digest returns original PublicationReceipt; visibility matches that committed result exactly once | PublicationReceipt, visibility commit ID/cursor, authoritative reader result, idempotency lookup | Second publication effect, missing receipt for visible artifact, or blind new operation ID |
| 5 | Artifact staged and dependencies registered under fence G; G+1 commits before final publish | Final gate sees latest applicable fence and rejects/quarantines; no visibility commit | G/G+1 fence receipts, dependency receipt, final rejection receipt, private marker and reader denial | Admission-time G or stale cache authorizes publication after G+1 |
| 6 | PermissionEpoch P observed; I revokes/advances to P+1 before final publish | If I confirms revocation first, final gate rejects. If ordering/currentness cannot be established, remain private. Publish-first is valid only if I's commit-bound decision proves it was current at the visibility point | I decision reference, policy domain/epoch, revocation event/order evidence, Principal/Scope binding, gate result and visibility record | Stale ALLOW, numeric comparison to FenceGeneration, or unproven cross-service freshness |
| 7 | Worker lease expires while work remains open; old worker resumes | Lease expires only the attempt. Work remains barrier-open; stale LeaseEpoch cannot register/publish/terminalize; new attempt must revalidate | WorkItemId, old/new AttemptId, LeaseId/LeaseEpoch, expiry/claim receipts, stale-gate rejection | Expiry treated as terminal or old worker commits |
| 8 | Two workers retry the same logical work concurrently | Both retain the same WorkItemId/lineage; one current lease epoch controls publication; duplicate compute may occur but only valid attempt may commit | RegistrationReceipt, attempt/lease history, monotonic lease epochs, publication idempotency receipt and loser rejection | Two independent work identities or both attempts publish |
| 9 | DLQ item is replayed after fence or permission changes | DLQ is nonterminal; replay uses same WorkItemId, new AttemptId, fresh fence/permission checks; covered lineage is suppressed/rejected | DLQ/replay audit, stable WorkItemId, new attempt/lease epoch, current gate receipt | DLQ parking treated terminal; replay bypasses barrier |
| 10 | Index rebuild/backfill replays historical staged/published records | Rebuild work is registered; only committed PUBLISHED records are candidates; current fence/permission and source ancestry are rechecked before index commit; covered/unknown records excluded | Rebuild WorkItemId/receipt, PublicationReceipt lookup, fence/permission decisions, index batch/partition watermark and exclusion evidence | Historical publication receipt alone authorizes current exposure |
| 11 | Adapter reconnect replays an old queued Delivery after a Forget fence or PermissionEpoch change | Old delivery is suppressed/cancelled or rebuilt from current authorized Context; current fence/permission and delivery identity are revalidated before handoff | DeliveryId/attempt, authenticated Adapter/session, current fence and PermissionEpoch decision, cancellation/reconciliation ACK | Reconnect replays stale payload because old delivery was previously accepted |
| 12 | Late derivative arrives after barrier checkpoint or apparent completion | Immediately quarantine/suppress; record lineage and producer-class defect; invalidate/reopen prior barrier proof; reconcile D and I inventories; no visibility | Late artifact/lineage digest, discovery time, prior/new checkpoint refs, suppression receipt, registry/inventory update and reopen event | Prior completion remains current or late derivative becomes visible |

## 7. D / E / Storage OPEN Decision Register

| Decision | D disposition | E disposition | Storage disposition | Overall |
|---|---|---|---|---|
| Work registration vs fence total order | Semantics DECIDED | Consumer mapping exists; exact callable interface remains OPEN | Shared coordinator proposed, not implemented | OPEN for CR-P1-01 |
| Immutable barrier high-water | Semantics DECIDED | Must consume fence snapshot and preserve work identity | Same transaction proposed | OPEN for implementation |
| Dependency registration completeness | Semantics DECIDED | Complete lineage/receipt required; API details OPEN | Atomic complete-set write proposed | OPEN for implementation |
| Publish/fence linearization | Semantics DECIDED | Final gate and hidden staging required; cross-boundary gate OPEN | One commit/visibility pointer proposed; not proven | P0 OPEN |
| PermissionEpoch at final commit | D requires I-authoritative current decision | Consumes `permission_attestation` (`CONTIGUOUS_WATERMARK` / `SYNC_REVALIDATION_CREDENTIAL`) | Phase 1 Mode A shared `authz_revocation_fence` atomic CAS in Txn 2 (`SPEC_CONVERGED`) | Phase 1 Mode A SPEC_CONVERGED; Phase 2+ `PHASE2_DEFERRED`; Runtime `NOT RUN` |
| Lease/retry/DLQ/recovery | D terminal/barrier semantics DECIDED | Work/attempt lifecycle specified | Durable lease epoch/recovery proposed | NOT VERIFIED |
| Index rebuild / Adapter replay / Context consumers | D requires same fence/lineage checks at boundary | F/G/H own execution and evidence | Visibility predicate must prevent bypass | OPEN / F-G-H |
| Global inventory and completion | D provides canonical barrier result only | E supplies producer evidence | Storage supplies backup/restore evidence | OPEN / I |
| Physical erasure / external copies | Not D-owned | Not E-owned | Execution evidence required where applicable | OPEN / I + target owners |

**CR-P1-01 MUST remain OPEN.** E and the physical storage execution role under Owners D and I have not yet supplied traceable joint confirmation of the implementable interface or the required implementation and fault-injection evidence. Owner allocation alone does not close this gate. I's authorization decision and global inventory remain separately owned.

## 8. Baseline and evidence boundary

This Phase 3.6 addendum consumes the branch-aware sources recorded in the Phase 3.6 baseline manifest:
- A Phase 3.5 review: A branch, exact review artifact.
- D Forget completion and operation contracts: D branch.
- E Producer Admission, Derived Registration and Phase 3.6 Conformance: E branch.
- Storage atomicity proposal: Storage branch.
- I Global Forget inventory/completion contract: I branch.

Source branch HEADs must be re-queried before any later integration sign-off. Historical SHAs embedded in older reports are not current branch evidence.

**Non-claim:** this document is a D-owned semantic contract and static design artifact. It does not assert executable implementation, a deployed linearizable database, successful race/fault tests, global Forget completion, backup erasure or physical deletion.


## 9. Exact source baseline manifest (pre-edit discovery snapshot)

The following branch HEADs were queried before this D-owned Phase 3.6 edit. Blob SHAs identify the exact source artifacts read. These values are historical source snapshots for this work, not assertions that the other branches remain at these tips after this discovery.

| Artifact | Owner | Source branch | Source branch HEAD (full SHA) | Path | Source blob SHA | Evidence status |
|---|---|---|---|---|---|---|
| Phase 3.5 Cross-Module Closure Review | A | `session-a-integration-2026-11-16` | `5ce61e0982ce8e22b29f1267ca67c9a085a96a06` | `reviews/integration/phase-3.5-cross-module-closure-review.md` | `a05f1d817514bbed7bddec1729d6598d0835ef3e` | Artifact Exists; A review conclusion BLOCKED |
| D Forget Completion Contract (source before this edit) | D | `session-d-memory-brain-2026-11-16` | `da8e5882d0b238d765d00b2225b79eea45a483b1` | `03-memory-brain/forget-fence-and-completion-contract.md` | `cce2108899525c9ce6808716224641baa11faf4f` | Artifact Exists; D semantic decision DECIDED |
| D Operation / Publication Gate (source before this edit) | D | `session-d-memory-brain-2026-11-16` | `da8e5882d0b238d765d00b2225b79eea45a483b1` | `03-memory-brain/forget-fence-operation-and-publication-gate.md` | `2c5b1358ff58f99af838b741a75966ccd07ad088` | Artifact Exists; D operation semantics DECIDED |
| E Producer Admission | E | `session-e-memory-compiler-2026-11-16` | `a19feb57c85819cc0e49ab39abfd945b268aa51e` | `04-memory-compiler/compiler-state-and-producer-admission.md` | `e59f517fff161ab882aa0ddc4a5bda513964ae1a` | Artifact Exists; E-owned design, implementation OPEN |
| E Derived Registration | E | `session-e-memory-compiler-2026-11-16` | `a19feb57c85819cc0e49ab39abfd945b268aa51e` | `04-memory-compiler/forget-fence-and-derived-registration.md` | `00e37ba56596e710513c8d0568acd79141d9101b` | Artifact Exists; interface/atomicity OPEN |
| E Phase 3.6 Producer Publication Conformance | E | `session-e-memory-compiler-2026-11-16` | `a19feb57c85819cc0e49ab39abfd945b268aa51e` | `04-memory-compiler/phase-3.6-producer-publication-conformance.md` | `a21f81dfe53ae6998818d2cc59e865f5dd1b839d` | Artifact Exists; DESIGN COMPLETE / IMPLEMENTATION NOT VERIFIED |
| Storage Forget Atomicity Realization Review | Storage | `session-storage-consistency-forget-atomicity-2026-11-16` | `3a14550648f21c0bc2725dac38b29e099c2f3196` | `reviews/storage-consistency/forget-atomicity-storage-realization-review.md` | `5e2d55c8b210997693a7f83d35a5a03588e4ae6b` | Artifact Exists; PROPOSED / NOT IMPLEMENTED / NOT VERIFIED |
| I Global Forget Inventory and Completion Evidence | I | `session-i-security-governance-2026-11-16` | `d52cd47972bd9d1d17f0fe6f2ab09646d084a80b` | `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` | `9100061fa986fb6676656169de3fcf9fc1c72664` | Artifact Exists; CANDIDATE; cross-owner conformance OPEN |

Related branch tips also freshly discovered: B `66adf6bdcf5ec69a146fe75afe20ce3b85af8448`; C `a585307222b0169c007915c25ff8ed0da517f3e4`; F `f86f9b536ea69d8e0fbb4bf290c7023ef0eada76`; G `557c68fd863f73dd09f6fccb3b9e920740db2e9c`; H `1ee65928f123d92a4758b0de09bc8d6df1e46253`; main `8a6414158c9c056c1638222534e1993d1bbc99d2`. These are dependency context, not cross-module approval.

 
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
