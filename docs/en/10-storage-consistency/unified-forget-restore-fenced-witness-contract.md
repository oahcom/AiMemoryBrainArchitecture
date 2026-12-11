---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate joined D/I architecture contract pending bilateral Owner D and Owner I ratification (approver: null); implementation, crash-injection and production conformance have not been demonstrated."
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
    canonical_status: Candidate
    canonical_scope: "Backend-neutral multi-domain Forget, five-phase RESTORE_FENCED coordination, and independent anti-rollback witness contract"
    canonical_scope_id: "consistency-recovery/unified-forget-restore-fenced-witness"
    canonical_scope_keywords:
      - unified-forget
      - restore-fenced
      - five-domain-coordination
      - anti-rollback-witness
      - crash-recovery
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/unified-forget-restore-fenced-witness-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/unified-forget-restore-fenced-witness-contract.md"
---

# Unified Forget, RESTORE_FENCED and Independent Anti-Rollback Witness Contract

- Version: 1.0.0-draft
- Status: **Under-Review (Candidate joined D/I contract; non-normative pending bilateral Owner D + Owner I ratification per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4)**
- Source: [Candidate source specification](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md)
- Source revision: 4133567170aa9a651e163b7429f1cbabb5177013
- Scope: pure architecture convergence; no Rust code or runtime conformance is claimed (§10 registers all unfreeze-deferred work).

## 1. Authority Boundaries and End-to-End Chain

This document is a candidate joined D/I architecture contract (currently `Under-Review` and non-normative pending explicit bilateral Owner D and Owner I ratification per `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4; `approver: null`, `evidence_reference: []`) for backend-neutral five-domain Forget, five-phase `RESTORE_FENCED` recovery, and independent anti-rollback witness verification. It complements (and never weakens) #3178 (`five-domain-physical-consistency-and-lock-order.md`), #3064, #3094, #3096, #3114, #3118, and #3132.

1. **Authority split**: Owner D is the sole issuer of `ForgetOperationId`, `ForgetFenceCursor`, target-set digest, and monotonic `FenceEpoch`. Authorization authority (I) owns `PermissionEpoch`. Storage persists and enforces these values; it MUST NOT mint, lower, reinterpret, or independently advance them. A participant receipt proves physical durability only, never logical Forget or policy completion.
2. **Closed five-domain set & lock order**: `DomainId` has exactly five required participants (`required = 1` each): `primary_canonical` (**D1**, backend-neutral logical primary store including logical sub-surface **D1.b** `context_version_store`; mapped to `brain.sqlite` / `SqliteUnitOfWork` in Phase 1 and PostgreSQL or equivalent primary DB in Phase 2+), `fts5` (**D2**), `vector_index` (**D3**), `event_store` (**D4**), and `external_carrier` (**D5**). D1.b is NOT a sixth DomainId, receipt, or lock rank. Zero, duplicate, or unknown registrations reject admission. All multi-domain lock acquisitions MUST follow `D4 -> D1 -> D2 -> D3 -> D5`; reverse acquisition is forbidden.
3. **End-to-end chain (`Canonical Write → Context Build → Forget → Old-Backup Restore`)**:
   - *Canonical Write*: D4 ingresses source events and D1 commits canonical truth with D-issued `object_generation`; D2/D3/D5 are derived projections or content-addressed carriers that never override D1/D4.
   - *Context Build*: D1.b (`context_version_store`) pins context heads to D1 truth and checks the global barrier and applicable D-issued fence at its final commit/read boundary.
   - *Forget*: D serializes fence installation against producer admission/publication; the coordinator establishes a durable global admission-deny barrier before linearization, prepares and commits all five domains D1–D5, and keeps affected content hidden even before asynchronous physical purge completes.
   - *Old-Backup Restore*: An older snapshot is data, never authority. Restore executes under `RESTORE_FENCED` (all five gates closed), reconciles current D/I high-waters, seals against an independent `AntiRollbackWitness`, and fails closed (`ABORTED_ROLLBACK_DETECTED`) on any witness or authority regression.

## 2. Vocabulary and Identity

- **IdempotencyToken**: opaque token scoped to `(tenant_scope, operation_kind, DomainId)` with immutable canonical request digest. Never reused across tenants or operations.
- **FenceScopeKey & FenceEpoch**: `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)` (per #3178). `FenceEpoch` (`fence_generation`) is D-issued and monotonic **strictly within its exact `fence_scope_key`**. Generations from unrelated partitions or target scopes are independent and MUST NOT be compared. Never substitute commit cursors, timestamps, or permission epochs.
- **RestoreId & CoordinatorEpoch**: `RestoreId` identifies one restore lineage (reused across retries); `CoordinatorEpoch` is a strictly monotonic coordinator fencing token required on failover.
- **ParticipantReceipt**: durable, read-back acknowledgement binding `DomainId`, operation/restore ID, request digest, `fence_generation`, `CoordinatorEpoch`, participant-local durable position, disposition, and integrity digest.
- **Witness tuple**: `(tenant_scope, witness_epoch, fence_scope_key, fence_generation, state_digest)`. `witness_epoch` is strictly monotonic in the Witness's `tenant_scope` ledger domain; `fence_generation` is monotonic strictly per exact `fence_scope_key`; `state_digest` commits the canonical state.
- **Hidden**: inaccessible to every ordinary read, search, export, cache, snapshot, delivery, and derived-publication path.

## 3. Backend-Neutral Participant Ports (`memory-storage`)

`ForgetParticipant` and `RestoreParticipant` are normative abstractions placed at the backend-neutral `memory-storage` boundary (concrete adapters implement them; `memory-storage` MUST NOT depend on `memory-storage-sqlite`, `memory-event-store-sqlite`, `rusqlite`, or adapter error types).

```rust
trait ForgetParticipant: Send + Sync {
    fn domain_id(&self) -> DomainId;
    fn prepare_forget(&self, req: &ForgetRequest) -> Result<ForgetPreparedReceipt, ParticipantError>;
    fn commit_forget(&self, prepared: &ForgetPreparedReceipt) -> Result<ParticipantReceipt, ParticipantError>;
    fn resolve_forget(&self, id: &ForgetIdentity) -> Result<ForgetResolution, ParticipantError>;
}

trait RestoreParticipant: Send + Sync {
    fn domain_id(&self) -> DomainId;
    fn close_restore_gate(&self, req: &RestoreRequest) -> Result<ParticipantReceipt, ParticipantError>;
    fn stage_restore(&self, req: &RestoreRequest) -> Result<RestoreStageReceipt, ParticipantError>;
    fn reconcile_restore(&self, req: &RestoreRequest) -> Result<RestoreReconcileReceipt, ParticipantError>;
    fn commit_prepared_restore(&self, req: &RestoreRequest) -> Result<RestoreCommitPreparedReceipt, ParticipantError>;
    fn activate_restore(&self, req: &RestoreRequest) -> Result<ParticipantReceipt, ParticipantError>;
    fn release_restore_gate(&self, req: &RestoreRequest) -> Result<ParticipantReceipt, ParticipantError>;
    fn abort_restore(&self, req: &RestoreAbortRequest) -> Result<RestoreSafeAbortReceipt, ParticipantError>;
    fn release_restore_abort_gate(&self, req: &RestoreAbortRequest) -> Result<ParticipantReceipt, ParticipantError>;
    fn resolve_restore(&self, id: &RestoreIdentity) -> Result<RestoreResolution, ParticipantError>;
}
```

**Mandatory port & failure-closure rules**:
1. Every request carries `tenant_scope`, `DomainId`, `ForgetOperationId`/`RestoreId`, `IdempotencyToken`, canonical versioned request digest, authenticated issuer proof, `fence_scope_key`/`fence_generation`, `CoordinatorEpoch`, and trace ID. Local wall-clock timestamps are diagnostic only.
2. Canonical semantic `request_digest` covers immutable operation semantics (`tenant_scope`, `DomainId`, `ForgetOperationId`/`RestoreId`, `IdempotencyToken`, and target/manifest/state digests) and **excludes** per-tenure `CoordinatorEpoch`. Same identity + same semantic digest returns the original durable outcome without re-executing mutations: under the same `CoordinatorEpoch`, return the original durable receipt; after coordinator failover under a strictly newer `CoordinatorEpoch` (including `abort_restore` and `release_restore_abort_gate`), verify the monotonic `CoordinatorEpoch` fence (rejecting stale coordinators with `STALE_COORDINATOR`), do NOT return `IDEMPOTENCY_CONFLICT`, and re-attest/rebind a durable `ParticipantReceipt` carrying the current `CoordinatorEpoch` while preserving the original execution digest/outcome. Same identity + changed semantic digest returns `IDEMPOTENCY_CONFLICT`. `resolve_forget` / `resolve_restore` are strictly read-only and never mint operations or advance fences.
3. A participant may report success **only** after durable read-back of its intent/projection/receipt. Timeout, dropped connection, or missing acknowledgement is `PARTICIPANT_STATE_UNKNOWN` — **never** silently swallowed, never treated as success, and never treated as abort.
4. `activate_restore` records readiness only and MUST NOT open visibility. Visibility opens **only** via idempotent `release_restore_gate` (or an equivalent durable `READY`-observation boundary check) after durable `COMMIT`, all five activation receipts, final Witness verification, and durable `READY` + Witness seal read-back.
5. Idempotent `abort_restore` and `release_restore_abort_gate` are permitted **only** during Phases 1–3 (strictly forbidden after Phase-4 durable `COMMIT`); every call MUST bind `RestoreId`, `CoordinatorEpoch`, and `state_digest`. `abort_restore` discards private staging, proves the prior live image is intact, persists and reads back `RestoreSafeAbortReceipt`, and keeps the participant gate closed. Only after all five durable `RestoreSafeAbortReceipt` proofs, Witness consistency verification, and a durable pre-COMMIT abort decision are read back may the coordinator dispatch idempotent `release_restore_abort_gate` to D1–D5 while the global admission barrier remains `DENY` (unknown ACKs MUST be resolved read-only via `resolve_restore` under the same identity).

### 3.1 Deterministic Error Taxonomy and Closed Failure Transitions

Backend error strings are diagnostic only and MUST NOT alter coordinator state transitions; every failure maps deterministically to a closed fail-closed outcome:

| Error Code | Trigger | Mandatory Coordinator Transition (Zero Silent Swallowing) |
|---|---|---|
| `INVALID_REQUEST`, `UNKNOWN_DOMAIN`, `MISSING_REQUIRED_PARTICIPANT`, `DUPLICATE_REQUIRED_PARTICIPANT`, `UNAUTHENTICATED_ISSUER` | Malformed request, invalid D1–D5 registry, or invalid issuer proof | Reject before side effects; retain any active gate |
| `STALE_COORDINATOR` | `CoordinatorEpoch` older than durable epoch | Reject stale actor; retain all gates; zero mutation |
| `IDEMPOTENCY_CONFLICT` | Same `ForgetOperationId`/`RestoreId` or `IdempotencyToken` with a different canonical semantic `request_digest` | Reject conflicting request before side effects; MUST NOT transition or terminate the original operation (leave original durable record, receipts, phase/terminal state, fences, and all active gates/global `DENY` intact so an in-flight non-terminal operation remains recoverable under its original `request_digest` and an already-terminal operation remains permanently terminal) |
| `FENCE_REGRESSION`, `FENCE_CONFLICT`, `INTEGRITY_FAILURE` | Lower `fence_generation` in same `fence_scope_key`, equal pair with changed digest/target, or digest/MAC/schema integrity mismatch | Enter terminal `ABORTED_ROLLBACK_DETECTED`; preserve forensic evidence; deny all protected access |
| `PARTICIPANT_UNAVAILABLE`, `WITNESS_UNAVAILABLE`, `PARTICIPANT_STATE_UNKNOWN`, `DURABILITY_FAILURE` | Unreachable participant/witness, timeout, unknown ACK, or failed read-back | Enter `DEGRADED_FENCED`; retain global barrier & all gates; bounded retry with same identity (`resolve_*`), then escalate to operator |
| `RESTORE_VALIDATION_FAILED` | Staged image or authority projection fails Phase 2/3 validation | Discard private staging only after proof; keep live gate closed until proven safe abort or new lineage |
| `SERIALIZATION_CONFLICT` | Lost CAS against concurrent barrier/fence | Resolve original identity; never mint a replacement token |

## 4. Five-Domain Unified Forget and Global Admission Barrier

One durable, linearizable **global admission barrier** governs both Forget and Restore across D1–D5:
- **Single linearizable authority & monotonic `barrier_epoch`**: A single durable, linearizable barrier authority (co-located in D1 `primary_canonical` within the unified `SqliteUnitOfWork` in Phase 1 Local-First; in Phase 2+ split-DB deployments, the single coordinator/D1 linearizable control-plane authority reachable by D1–D5) holds the sole authoritative record `(barrier_state ∈ {DENY, OPEN}, barrier_epoch, operation_id, coordinator_epoch, state_digest)` with strictly monotonic `barrier_epoch`.
- **Establish before linearization & operation-specific atomic CAS release**: `DENY` MUST be durably committed (advancing `barrier_epoch`) before logical Forget or Restore linearizes and remain active until all five participant-local gates are durably installed and read back. Transitioning `DENY -> OPEN` MUST execute as one atomic compare-and-swap (CAS) advancing `barrier_epoch` strictly by `+1`, verifying current `operation_id`, `barrier_epoch`, and `CoordinatorEpoch` (a lost or stale CAS returns `SERIALIZATION_CONFLICT` and keeps `DENY`), under exactly one operation-specific release contract:
  - **Restore release CAS**: conditioned simultaneously on current `CoordinatorEpoch`, durable `READY`, exact Witness seal, all five durable participant `release_restore_gate` receipts, and matching `RestoreId`/`state_digest`.
  - **Restore pre-COMMIT abort CAS** *(Phases 1–3 only; forbidden after Phase-4 durable `COMMIT`)*: conditioned simultaneously on current `CoordinatorEpoch`, matching `RestoreId` and active `barrier_epoch`, all five durable `RestoreSafeAbortReceipt` proofs (confirming private staging discarded and prior live image intact), Witness consistency verification confirming no committed newer tuple, a durable pre-COMMIT abort decision, all five durable participant `release_restore_abort_gate` receipts read back while the global barrier remained `DENY`, and matching `state_digest` (any crash or unknown receipt keeps `DENY` and recovers idempotently under the same `RestoreId`).
  - **Forget release CAS**: conditioned simultaneously on current `CoordinatorEpoch`, matching `ForgetOperationId` and active `barrier_epoch`, durable D-issued `(fence_scope_key, fence_generation)`, all five durable participant `commit_forget` receipts verified via durable read-back, and matching `state_digest`.
  - **Forget pre-decision abort CAS** *(pre-decision only; forbidden after durable `commit_forget` decision)*: conditioned simultaneously on current `CoordinatorEpoch`, matching `ForgetOperationId` and active `barrier_epoch`, durable pre-decision abort proof confirming zero fence commit and every prepared participant rolled back or fenced, and matching `state_digest`.
- **Linearizable final-boundary enforcement (zero stale `OPEN`)**: Every protected read, write, search, export, snapshot, delivery, rebuild, and publication path in D1 (incl. D1.b)–D5 MUST read or synchronously validate the linearizable barrier authority and its current `barrier_epoch` (plus applicable fence) at its **final visibility/commit boundary**; admission-time-only checks, unverified local caches, and asynchronous/eventually consistent replicas MUST NEVER authorize `OPEN`. Any authority unavailability, network partition, unreadable state, or `barrier_epoch` mismatch fails closed as `DENY` (`DEGRADED_FENCED`).
- **No silent release**: Missing gate-closure ACK enters `DEGRADED_FENCED` with bounded same-identity retries followed by operator intervention; timeout or partial ACK MUST NEVER release the barrier.

**Forget lifecycle**:
1. Validate issuer, canonical request, and D1–D5 registrations; D serializes fence installation against producer admission/publication.
2. Coordinator durably records intent and dispatches `prepare_forget` to D1–D5; each participant durably fences visibility before returning its prepared receipt.
3. Only after all five prepared receipts match `(tenant_scope, ForgetOperationId, target_digest, fence_scope_key, fence_generation)` does the coordinator durably commit and dispatch `commit_forget` to D1–D5 (resolving unknown ACKs via `resolve_forget`).
4. Only after all five durable `commit_forget` receipts are verified via read-back does the coordinator execute the **Forget release CAS** (`DENY -> OPEN`, `barrier_epoch + 1`) bound to `(CoordinatorEpoch, ForgetOperationId, active barrier_epoch, D-issued fence, 5 durable commit receipts, state_digest)`. Lifting the global admission barrier reopens normal non-forgotten traffic only; forgotten objects remain permanently suppressed by the durable D-issued Fence across D1–D5 and MUST NEVER resurface. A crash before Forget release CAS keeps `DENY` (Fail-Closed) and rolls forward idempotently via `resolve_forget` followed by the CAS; any stale Forget CAS or concurrent operation mismatch returns `SERIALIZATION_CONFLICT` and keeps `DENY`.
5. Pre-decision failure may abort only with durable proof that no fence decision committed and every prepared participant rolled back or remains fenced (releasing `DENY` only via an atomic abort CAS bound to the same `ForgetOperationId`, `barrier_epoch`, and `CoordinatorEpoch` after durable abort proof). Post-decision failure is **roll-forward only**. Physical purge continues idempotently after visibility is fenced; purge delay never reopens visibility.

## 5. Five-Phase `RESTORE_FENCED` State Machine

### 5.1 Canonical State Space (Converged)

The coordinator state machine has **5 ordered phases**, **2 boundary states** (`IDLE`, `READY`), and **2 closed-gate fault states** (`DEGRADED_FENCED`, `ABORTED_ROLLBACK_DETECTED`). `RESTORE_FENCED` is the umbrella closed-gate invariant holding across all five phases and both fault states (not a redundant intermediate state).

`IDLE → PHASE_1_FENCE_SNAPSHOT → PHASE_2_STAGE_VALIDATE → PHASE_3_RECONCILE → PHASE_4_COMMIT_PREPARED → PHASE_5_ACTIVATE → READY`

| Phase | Entry Preconditions | Required Actions (Short Local Txns; Never Hold DB Lock Across RPC) | Exit Predicate (Durable Read-Back Required) |
|---|---|---|---|
| **1. `PHASE_1_FENCE_SNAPSHOT`** | Authenticated `RestoreRequest`; D1–D5 registered; Witness reachable; no conflicting `RestoreId` | Persist `RestoreId` & global deny barrier; close all five gates (in Phase 1 Local-First per V3 OD-01/#3178, co-located D4, D1 incl. D1.b & D2 in single-file `brain.sqlite` MUST commit barrier/gate closure atomically in one unified `SqliteUnitOfWork` `BEGIN IMMEDIATE` transaction before external RPCs); capture source snapshot IDs, authority watermarks, participant high-waters & prior Witness tuple; seal Phase-1 digest | All 5 gates durably closed; snapshot manifest & Phase-1 Witness seal read back |
| **2. `PHASE_2_STAGE_VALIDATE`** | Phase-1 receipts & Witness seal verified; gates closed | Privately stage D1–D5 restore images; validate schema, integrity, tenant scope, cross-domain refs, event/context lineage & watermark bounds | All 5 stage receipts bind identical `RestoreId`/manifest digest; zero staged visibility; Phase-2 Witness verification passes |
| **3. `PHASE_3_RECONCILE`** | Phase-2 complete; D & I authorities reachable; gates closed | Replay authoritative D Forget fences/projections & I `PermissionEpoch`; reconcile producer barriers & canonical watermarks; rebuild D2/D3 from eligible rows; sweep/suppress ineligible D5 refs; reject post-fence derivatives | Every domain proves applied high-waters >= required authority values; zero ledger gaps/unknowns; all 5 reconcile receipts match common digest |
| **4. `PHASE_4_COMMIT_PREPARED`** | Phase-3 complete; Witness tuple monotonic; current `CoordinatorEpoch` | Persist single coordinator `COMMIT` decision; seal commit-intent tuple in Witness; dispatch idempotent `commit_prepared_restore` to D1–D5 while gates stay closed | Durable `COMMIT` decision, Witness seal & all 5 commit-prepared receipts read back with identical `RestoreId`, `CoordinatorEpoch` & digest |
| **5. `PHASE_5_ACTIVATE`** | Phase-4 complete; Witness verifies committed tuple; no fork/regression | Dispatch `activate_restore` to D1–D5; after all 5 activation receipts are durable & final Witness verification passes, persist & read back durable `READY` + Witness seal; dispatch `release_restore_gate` to D1–D5 **while the single global admission barrier remains `DENY`**; **only after all 5 release receipts are read back** execute the atomic CAS (`barrier_epoch + 1`) flipping the authoritative global admission barrier `DENY -> OPEN` conditioned on `(CoordinatorEpoch, durable READY, exact Witness seal, all 5 release receipts, RestoreId, state_digest)` | All 5 activation receipts, durable `READY` + Witness seal, all 5 participant gate releases, and atomic global barrier lift verified for committed epoch & digest |

### 5.2 Transition Invariants and Crash Recovery

- **Monotonic & no-skip**: Transitions never skip a phase, lower an epoch, or infer missing receipts from elapsed time.
- **Commit point**: Before durable `COMMIT` (Phases 1–3), proven safe abort executes `abort_restore` (discarding private staging and preserving the prior live image with gates still closed), verifies all five durable `RestoreSafeAbortReceipt` proofs and Witness consistency, persists the pre-COMMIT abort decision, dispatches idempotent `release_restore_abort_gate` to D1–D5 while the global barrier remains `DENY`, and returns to `IDLE` **only** via the §4 **Restore pre-COMMIT abort CAS** (`DENY -> OPEN`, `barrier_epoch + 1`) once all five durable abort-gate-release receipts are read back (any crash/unknown keeps `DENY` in fenced recovery). After durable `COMMIT` (Phases 4–5), recovery is **roll-forward only**; abort or rollback to the old image is forbidden.
- **`DEGRADED_FENCED` (retryable fault)**: Entered from any non-terminal phase on availability/unknown errors. Retains all closed gates; resumes the exact interrupted phase under the same `RestoreId` and a strictly newer `CoordinatorEpoch` only after re-proving all predicates from durable receipts and Witness read-back (using §3 rule 2 epoch-rebind for already-executed idempotent steps, including partial `abort_restore`/`release_restore_abort_gate` with lost ACK, without mutating state twice or triggering `IDEMPOTENCY_CONFLICT`). Unaffected tenant scopes may continue only with explicit, durable, independently verified isolation.
- **`ABORTED_ROLLBACK_DETECTED` (terminal fault)**: Strictly reserved for and entered from any phase on Witness rollback/fork, invalid signature, integrity digest mismatch, or authority regression (`FENCE_REGRESSION`, `FENCE_CONFLICT`, `INTEGRITY_FAILURE`); rejected `IDEMPOTENCY_CONFLICT` duplicate requests MUST NOT trigger `ABORTED_ROLLBACK_DETECTED` or mutate the original operation's durable state, receipts, or gates. Terminal for that `RestoreId`; no auto-retry, local backup override, or clock comparison may release it. Requires operator forensic review and a newly authorized `RestoreId` with a strictly newer Witness tuple.
- **Strict `READY` & atomic global visibility**: Durable `READY` + Witness seal MUST be persisted and read back strictly **before** any `release_restore_gate` command, and external visibility MUST remain denied by the single global admission barrier until **all 5** participant gate-release receipts are durable and the linearizable barrier authority commits the atomic CAS (`barrier_epoch + 1`) flipping `DENY -> OPEN` bound to `(CoordinatorEpoch, READY, Witness seal, all 5 release receipts, RestoreId, state_digest)` (no single participant's release or stale cached `OPEN` may expose partial cross-domain state). A crash between `READY`, partial gate release, and barrier CAS keeps the barrier `DENY` (Fail-Closed) and replays only idempotent remaining releases followed by the atomic CAS.

## 6. Five-Domain Specific Enforcement Delta (D1–D5)

Every domain enforces the shared rules of §§3–5 (final-boundary barrier check, private staging, identical `RestoreId`/`CoordinatorEpoch`/digest binding, `resolve_*` read-back recovery, and no local gate release before global `READY` + Witness seal — or, for Phases 1–3 pre-COMMIT safe abort only, before durable pre-COMMIT abort decision + Witness consistency verification via `release_restore_abort_gate`). Domain-specific obligations:

| Domain | Authoritative Role | Specific Forget & Restore Gate Delta |
|---|---|---|
| **D1 `primary_canonical`** *(incl. D1.b `context_version_store`; Phase 1 adapter `brain.sqlite`, Phase 2+ PostgreSQL/equivalent)* | Canonical primary truth, operation ledger, and D1.b context versions/heads/pinned-truth refs | Close read/write/query/snapshot/export before staging; validate D fence generation, commit cursor & `PermissionEpoch`; reject candidates below authority/Witness high-water; unified D1 projection overrides legacy `context_forget_fences` (legacy state cannot lower fence); in Phase 1 Local-First (V3 OD-01/#3178), D1 (incl. D1.b) MUST participate atomically with co-located D4 & D2 inside the unified `SqliteUnitOfWork` (`BEGIN IMMEDIATE`) for Phase-1 barrier/gate persistence without holding DB locks across RPC. |
| **D2 `fts5`** | Derived full-text index (never authority) | Fence search/export/rebuild; verify staged index against D1 snapshot or rebuild strictly from post-Forget/post-permission eligible rows; never publish before READY + release. |
| **D3 `vector_index`** | Derived embeddings & watermarks (never authority) | Durable `restore_gate_state` MUST reject `begin_write` (before opening txn), `search` (before reading vectors/hits), bulk import, compaction, rebuild, and watermark mutation whenever gate is closed, stale, unknown, or mismatched. |
| **D4 `event_store`** | Authoritative event ingress & Forget projections | Fence payload reads, ingress, outbox replay, and rebuild; unify `authoritative_forget_projections` and `authoritative_target_fences` with coordinator identity; reject empty/unbound projections, gaps, unknown outcomes, and post-fence derivatives. |
| **D5 `external_carrier`** | Content-addressed external objects, backups & manifests (presence is never authority) | Quarantine staged manifests/objects; reconcile full reference graph in Phase 3; idempotently suppress and physically sweep forgotten, expired, revoked, or orphaned objects and all reachable refs; never infer validity or success from object existence. |

## 7. Independent `AntiRollbackWitness`

### 7.1 Fault-Domain Separation, Monotonicity Keys, and Port

`AntiRollbackWitness` MUST reside in an independent fault domain (separate trust root, credentials, and durable monotonic storage — never co-located solely in any DB, backup, snapshot, volume, or control plane rollbackable with D1–D5).

- **Separated monotonicity namespaces (aligning with #3178)**:
  - `witness_epoch`: unsigned strictly monotonic counter within the Witness's `tenant_scope` ledger domain (independent of D's fence generation). Every new accepted tuple MUST have strictly greater `witness_epoch` in `tenant_scope`.
  - `fence_generation`: unsigned monotonic counter scoped **strictly** to exact `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`. A new tuple MUST have `fence_generation >= last_accepted[fence_scope_key]`. A higher `fence_generation` on Partition A / Scope X MUST NOT reject a legitimate lower `fence_generation` on Partition B / Scope Y in the same tenant.
  - Equal `(witness_epoch, fence_scope_key, fence_generation)` is accepted **only** on exact idempotent replay (identical operation ID, tuple, and `state_digest`). Any regression, changed digest, fork, duplicate nonce with changed payload, or invalid MAC/signature fails closed (`ABORTED_ROLLBACK_DETECTED`).
  - `seal`, `verify`, and crash-recovery read-back MUST use the exact same `(tenant_scope, fence_scope_key)` keys.
- **Cryptographic binding**: Every `seal` and `verify` proof MUST cover canonical bytes binding `(d_authority_ledger_id, namespace_or_partition_id, forget_target_scope_digest, d_checkpoint_id, d_checkpoint_digest, witness_profile_id)` plus operation ID, `CoordinatorEpoch`, `witness_epoch`, `fence_scope_key`, `fence_generation`, and domain-separated `state_digest` (committing D1–D5 receipt digests, manifest, authority high-waters, `PermissionEpoch`, phase, prior tuple, and state root). Cross-ledger, cross-partition, cross-target-scope, cross-checkpoint, changed-digest, or cross-profile substitution MUST fail even with a valid signature/MAC. Key rotation is monotonic and retains verification for unexpired proofs; secret keys never enter receipts or logs.

```rust
trait AntiRollbackWitness: Send + Sync {
    fn seal(&self, req: &WitnessSealRequest) -> Result<WitnessSeal, WitnessError>;
    fn verify(&self, proof: &WitnessProof) -> Result<VerifiedWitnessTuple, WitnessError>;
}
```

No Witness API may support decrement, reset, restore-from-backup, or caller-selected lower epochs.

### 7.2 Witness Profiles, Quorum, and Timing Bounds

1. **`LocalHardwareWitness`**: Uses TPM 2.0 NV monotonic counter with authenticated policy (or equivalent isolated hardware monotonic medium; NV increment is the linearization point; non-exportable sealing keys where supported). OS Keychain / Secure Enclave may hold signing keys only when paired with a hardware monotonic counter. Plain files, software keychains, or co-located counters are invalid. Hardware reset/clear/loss of attestation invalidates the profile (no bootstrap from backup; device migration requires authenticated handover proving a strictly newer tuple).
   - **TPM 2.0 NV increment rate-limiting & flash wear protection**: Implementations MUST enforce bounded `TPM2_NV_Increment` rate-limiting and coalesced epoch/batching budgets so high-frequency operations or retry loops cannot exhaust TPM NV flash write endurance or cause NV wear-out DoS, while never skipping or weakening durability of committed Forget/Restore linearization points. Concrete rate-limit and write-budget thresholds are `[TO_VALIDATE]` pending Owner I hardware-profile calibration in open Issue `#3582`; rate-limit or NV-write-budget exhaustion MUST fail closed into `DEGRADED_FENCED` (never bypassing hardware monotonicity).
   - **Dictionary Attack (DA) lockout handling & recovery**: Any `TPM_RC_LOCKOUT` or hardware Dictionary Attack lockout event MUST fail closed immediately into `DEGRADED_FENCED` with zero fallback to software counters, local files, or unverified state. Automated callers MUST apply bounded backoff / circuit-breaking so retries do not extend lockout duration. Recovery MUST require an authenticated, policy-authorized DA lockout reset (`TPM2_DictionaryAttackLockReset` or equivalent hardware-attested recovery) followed by monotonic NV counter and attestation read-back verification before resuming operations (tracked in open Issue `#3582`).
   - **Capability-tier offline lease restrictions**: Offline lease eligibility and permitted duration MUST be strictly gated by verified hardware capability tier aligned with Owner I's four-tier taxonomy in open Issue `#3582`:
     - `TIER_1_HW_MONOTONIC_NV` (TPM 2.0 NV / dedicated hardware monotonic counter): only tier eligible for full local anti-rollback offline leases within Owner I policy bounds.
     - `TIER_2_HW_KEY_ATTESTED_NO_NV` (hardware-attested keys without application-level NV counter, e.g., Secure Enclave / StrongBox): MUST be restricted to shorter Owner I-governed online-reconciliation lease ceilings (when paired with a hardware-verifiable non-rollback monotonic clock) and MUST NOT claim standalone local snapshot-rollback protection without online `CloudExternalWitness` reconciliation.
     - `TIER_3_OS_KEYCHAIN_ONLY` (OS Keychain / DPAPI only, lacking a hardware-verifiable non-rollback monotonic clock): offline lease upper bound MUST be `0` (offline leases prohibited; MUST require online `CloudExternalWitness` verification or fail closed into `DEGRADED_FENCED` when disconnected).
     - `TIER_4_UNTRUSTED_SOFTWARE` (software-only storage without hardware root of trust): offline lease upper bound MUST be `0` (offline mode prohibited; high-sensitivity Forget proofs forbidden).
2. **`CloudExternalWitness`**: External KMS/HSM signing authority + CFT consensus quorum ledger independent of D1–D5 and their backups (a single eventually consistent object store is invalid):
   - Voting membership `N = 2f + 1` (`N >= 3`, fault budget `f = floor((N - 1) / 2)`); fail closed if `> f` unavailable.
   - Explicit monotonic `membership_epoch` and membership set bound to every seal/read/lease/reconfiguration; stale-epoch responses are invalid.
   - Strict quorum intersection `Q_r + Q_w > N` with `Q_w > N/2`; seal acknowledged only after `Q_w` durable commit.
   - Leader change advances a monotonic term/epoch fencing token; members reject stale-leader proposals/commits.
   - Reconfiguration preserves full monotonic history via joint consensus or single-server-at-a-time membership change; no truncation or fork.
   - Quorum loss, uncertain membership, stale term, or unverified history keeps scopes `DEGRADED_FENCED` (zero single-member or local-cache fallback).
3. **Normative timing & offline lease bounds (unified)**:
   - Witness RPC deadline: `<= 5s`; timeout returns `WITNESS_UNAVAILABLE` (never success or negative proof).
   - Online lease: `<= 30s`, renewed before remaining validity drops to `2 * max_clock_skew + 1 * rpc_deadline`; max admitted coordinator–witness clock skew is `2s` (exceeding invalidates lease). Lease expiry uses Witness authoritative monotonic/consensus time (coordinator wall clock is advisory only); a lease never authorizes a lower epoch.
   - Offline sync lease (when disconnected from `CloudExternalWitness`): bounded by explicitly configured finite `max_offline_witness_sync_lease_ms` validated against deterministic per-tier hard ceilings `policy_upper_bound_ms(capability_tier)`: `TIER_1_HW_MONOTONIC_NV <= 86_400_000` ms (24h), `TIER_2_HW_KEY_ATTESTED_NO_NV <= 3_600_000` ms (1h), `TIER_3_OS_KEYCHAIN_ONLY = 0` ms (offline leases prohibited without a hardware-verifiable non-rollback monotonic clock; requires online `CloudExternalWitness` verification or fail-closed `DEGRADED_FENCED`), and `TIER_4_UNTRUSTED_SOFTWARE = 0` ms (offline mode prohibited; any future tier-ceiling adjustment requires versioned Owner I policy ratification tracked in open Issue `#3582`). Tiers 1–2 MUST satisfy strict two-sided validation `0 < max_offline_witness_sync_lease_ms <= policy_upper_bound_ms(capability_tier)`, and Tiers 3–4 MUST enforce `max_offline_witness_sync_lease_ms == 0`. Any configuration where `policy_upper_bound_ms(capability_tier)` is unavailable, uncalibrated, non-finite, or invalid, or where `max_offline_witness_sync_lease_ms` is absent, malformed, non-finite, out of range (`<= 0` or `> policy_upper_bound_ms` for Tiers 1–2; `!= 0` for Tiers 3–4), MUST be rejected fail-closed (disabling offline mode and entering `DEGRADED_FENCED` if disconnected). Implementation conformance suites MUST include boundary tests covering `0`, `policy_upper_bound_ms(tier)`, `policy_upper_bound_ms(tier) + 1` for Tiers 1–2, Tiers 3–4 non-zero rejection, and missing/uncalibrated/invalid policy bounds. The lease MUST be cryptographically bound to the proof tuple, device attestation, capability tier, and last acknowledged Witness high-water, and measured by a hardware-verifiable non-rollback monotonic clock continuous across suspend/resume and reboot. Expiry, missing/out-of-range bound, or unverifiable post-reboot clock continuity fails closed into `DEGRADED_FENCED` until online Witness reconciliation succeeds (zero wall-clock fallback or lease reset).

## 8. Cross-Domain Concurrency and Observability Invariants

1. Fence installation serializes with producer admission and final publication; every retry, DLQ replay, and rebuild preserves original lineage identity and rechecks current fence and `PermissionEpoch`.
2. Structured, tenant-redacted append-only evidence records operation/restore ID, `DomainId`, phase, `CoordinatorEpoch`, `fence_scope_key`, `fence_generation`, disposition, receipt digest, `witness_epoch`, `state_digest`, transition result, and bounded error code (zero raw payloads, keys, credentials, or sensitive target data).
3. Metrics distinguish participant unavailable, witness unavailable, integrity failure, stale authority, unknown outcome, degraded-fenced duration, and rollback detection. Dashboards MUST NEVER interpret low error rate or elapsed timeout as permission to release a gate.

## 9. Conformance and Crash-Injection Verification Matrix (Future Implementation Gate)

These vectors are required future conformance tests (not claimed as executed). Passing requires durable evidence for every domain/phase and rejection before protected visibility for every negative vector (in-memory mocks are insufficient).

### 9.1 Forget E2E (`F-01`–`F-09`) and Five-Phase Crash-Injection (`R-01`–`R-14`)

| ID | Fault / Scenario | Required Outcome |
|---|---|---|
| `F-01` | Target spans D1 (incl. D1.b), D2, D3, D4, D5 | All 5 prepare & commit one D fence; D1.b covered by D1; zero domain omitted |
| `F-02` | Crash after participant prepare, before coordinator commit | All 5 stay fenced or resolve to proven abort; same token resumes |
| `F-03` | Lost participant commit ACK after durable commit | `resolve_forget` returns original receipt; zero duplicate logical effect |
| `F-04` / `F-05` | Replay same token with identical digest (`F-04`) vs conflicting duplicate with same `ForgetOperationId`/`RestoreId` and changed semantic `request_digest` (`F-05`) | Identical receipts (`F-04`); reject conflicting duplicate with `IDEMPOTENCY_CONFLICT` without triggering `ABORTED_ROLLBACK_DETECTED`, proving zero pollution of the original `ForgetOperationId`/`RestoreId` durable record and receipts, continued recoverability/completion of a non-terminal original operation under its original `request_digest` (while an already-terminal operation stays terminal), and zero visibility change or global `DENY` bypass (`F-05`) |
| `F-06` | Race producer admission/final publication with fence install | One serialized order; zero post-fence visible derivative |
| `F-07` / `F-08` | Missing/duplicate/stale participant (`F-07`); retry/DLQ/late result on forgotten ancestry (`F-08`) | Admission rejected or fenced, never partial success (`F-07`); reject/quarantine, zero publication (`F-08`) |
| `F-09` | Crash before/after Forget `DENY -> OPEN` barrier CAS, concurrent Forget/Restore operation, or stale Forget CAS | Barrier stays `DENY` until 5 durable `commit_forget` read-backs & matching `(ForgetOperationId, barrier_epoch, CoordinatorEpoch)` CAS succeed; stale/concurrent CAS fails with `SERIALIZATION_CONFLICT`; forgotten targets remain fence-suppressed after lift |
| `R-01` / `R-02` / `R-03` | Crash before Phase-1 intent (`R-01`), before all 5 gates close (`R-02`), or before Phase-1 Witness ACK (`R-03`) | Repeat Phase 1 with same `RestoreId` (`R-01`); close remaining gates (`R-02`); verify/retry exact seal, gates stay closed (`R-03`) |
| `R-04` / `R-05` | Crash during Phase-2 staging (`R-04`) or before coordinator records stage receipt (`R-05`) | Discard/reuse private staging with zero visibility (`R-04`); `resolve_restore` recovers exact receipt (`R-05`) |
| `R-06` / `R-07` | Crash during Phase-3 replay (`R-06`) or after reconcile receipts before Phase 4 (`R-07`) | Idempotently replay authority projections & reject regression (`R-06`); verify high-waters & resume Phase 4 (`R-07`) |
| `R-08` / `R-09` | Crash after Phase-4 Witness seal before commit-prepared record (`R-08`), or after durable `COMMIT` before activation (`R-09`) | Verify exact Witness tuple without conflicting seal (`R-08`); roll forward only, abort forbidden (`R-09`) |
| `R-10` / `R-11` / `R-12` | Crash after 1–4 activations (`R-10`), after 5 activations before `READY` (`R-11`), or after `READY` during partial gate release / before atomic `DENY -> OPEN` barrier CAS (`R-12`) | Keep all gates closed until 5th activation + `READY` (`R-10`); read back & publish `READY` idempotently (`R-11`); barrier stays `DENY`, reject stale release/CAS, replay remaining releases then execute atomic CAS (`R-12`) |
| `R-13` | Pre-COMMIT safe abort (Phases 1–3) via `abort_restore` + `release_restore_abort_gate` with partial completion, lost ACK / idempotent retry, crash between abort decision, abort-gate release, and Restore pre-COMMIT abort CAS, or stale/concurrent abort CAS | Unknown `abort_restore`/`release_restore_abort_gate` ACKs resolve read-only via `resolve_restore` and retry idempotently; barrier stays `DENY` until all 5 durable `RestoreSafeAbortReceipt` proofs + Witness consistency check + durable pre-COMMIT abort decision + all 5 durable `release_restore_abort_gate` receipts + matching `(RestoreId, barrier_epoch, CoordinatorEpoch)` abort CAS succeed; stale/concurrent CAS returns `SERIALIZATION_CONFLICT`; forbidden after Phase-4 `COMMIT` |
| `R-14` | Coordinator failover (strictly newer `CoordinatorEpoch`) mid-restore or mid-abort after partial `abort_restore`/`release_restore_abort_gate`, lost old-epoch ACK, and concurrent stale-coordinator retry | New coordinator resolves via read-only `resolve_restore`, replays idempotent calls with unchanged semantic `request_digest` (no `IDEMPOTENCY_CONFLICT`, no duplicate mutation) to obtain epoch-rebound `ParticipantReceipt`s carrying current `CoordinatorEpoch`, completes remaining participants + atomic CAS; stale coordinator is rejected with `STALE_COORDINATOR` and zero mutation |

### 9.2 Domain Negative (`D-01`–`D-11`) and Witness Attack (`W-01`–`W-12`) Vectors

| ID | Attack / Fault | Required Fail-Closed Rejection |
|---|---|---|
| `D-01` / `D-02` / `D-03` | D3 `begin_write` (`D-01`), `search` (`D-02`), or rebuild/import/compaction (`D-03`) while fenced | Reject before txn/read/hit emission; zero watermark advancement |
| `D-04` / `D-05` / `D-06` | D1.b `commit_version` (`D-04`) or `load_version`/`load_latest_head` (`D-05`) during restore; legacy `context_forget_fences` conflict (`D-06`) | Reject before commit/read (`D-04`/`D-05`); unified D projection wins, legacy cannot lower fence (`D-06`) |
| `D-07` / `D-08` / `D-09` | D4 empty/unbound projections (`D-07`); D2 rebuild with forgotten rows (`D-08`); D1 candidate below Witness/authority high-water (`D-09`) | Fail validation (`D-07`); exclude forgotten rows & stay fenced (`D-08`); reject candidate & record rollback (`D-09`) |
| `D-10` | D5 read, export, delivery, or activation while gate closed/stale/below high-water | Reject before carrier access; never expose old or forgotten artifacts |
| `D-11` | Phase 2+ split-DB domain reads stale cached/async-replicated `OPEN`, mismatched `barrier_epoch`, or loses barrier authority under network partition | Fail closed as `DENY` at final visibility boundary (`DEGRADED_FENCED`); zero partial cross-domain visibility |
| `W-01` / `W-02` / `W-03` | Validly authenticated older DB+local anchor (`W-01`); replay old signed proof (`W-02`); same tuple with different `state_digest` (`W-03`) | `ABORTED_ROLLBACK_DETECTED`; retain all gates |
| `W-04` / `W-05` / `W-06` | Cloud Witness outage (`W-04`); clock skew `> 2s` or lease expiry (`W-05`); TPM NV clear/lost attestation (`W-06`) | `DEGRADED_FENCED` + retry same identity (`W-04`); reject lease/activation (`W-05`); profile unavailable, no backup bootstrap (`W-06`) |
| `W-07` / `W-08` | Witness key rotation (`W-07`); stale `CoordinatorEpoch` during Forget or any restore phase (`W-08`) | Verify with retained key version, reject revoked roots (`W-07`); `STALE_COORDINATOR`, zero mutation/release (`W-08`) |
| `W-09` | Validly signed proof substituted across `d_authority_ledger_id`, `namespace_or_partition_id`, `forget_target_scope_digest`, `d_checkpoint_id`/digest, or `witness_profile_id` | Reject as tuple-binding mismatch |
| `W-10` / `W-11` | `LocalHardwareWitness` crash after NV increment before ACK (`W-10`); offline lease reaches `max_offline_witness_sync_lease_ms` or unverifiable post-reboot clock (`W-11`) | Unknown outcome; read back hardware counter/tuple & resolve same identity without decrement (`W-10`); `DEGRADED_FENCED` until online Witness reconciliation (`W-11`) |
| `W-12` | Cross-partition / cross-target-scope out-of-order `fence_generation`: Partition A / Scope X seals `20`, Partition B / Scope Y legitimately seals `4` with strictly greater `witness_epoch`, then A/X attempts `19` or B/Y attempts `3` | B/Y (`4`) accepted with zero false rollback because `fence_generation` is keyed strictly by `fence_scope_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`; subsequent regressions (`19` on A/X, `3` on B/Y) fail closed as rollback |

## 10. Unfreeze-Deferred Rust Implementation Debt Register & Acceptance Boundary

All entries below are deferred until formal repository unfreeze (crate-layering rules remain normative: `memory-storage` defines ports, adapters implement them, zero downward adapter imports):

| Debt ID | Target Path | Deferred Work |
|---|---|---|
| `UFD-01` | `crates/memory-storage/` | Define `DomainId`, Forget/Restore request/receipt/error types, and `ForgetParticipant` / `RestoreParticipant` ports |
| `UFD-02` | `crates/memory-storage-sqlite/src/restore_gate.rs` | Adapt restore validation, authenticated anchor, and staged activation to five-phase `RestoreParticipant` |
| `UFD-03` | `crates/memory-event-store-sqlite/src/authoritative_fence.rs` | Adapt `AuthoritativeForgetFence`, `AuthorityRestoreGate`, `authoritative_forget_projections`, and `authoritative_target_fences` to coordinator receipts |
| `UFD-04` | `crates/memory-storage-sqlite/src/context_version_store.rs` | Replace standalone `context_forget_fences` with unified D1 fence projection; gate commit/load/head |
| `UFD-05` | `crates/memory-storage-sqlite/src/vector_index.rs` | Persist and enforce `restore_gate_state` before `begin_write`, `search`, rebuild, import, and watermark mutation |
| `UFD-06` | `crates/memory-storage-sqlite/src/` (primary & FTS5) | Implement D1/D2 participant registrations, prepare/commit receipts, visibility suppression, and restore gates |
| `UFD-07` | Adapter composition (D1–D5) | Wire exactly one authoritative participant per `DomainId` into coordinator without upward dependencies |
| `UFD-08` | Witness adapter module | Implement `LocalHardwareWitness` & `CloudExternalWitness` with separated `(tenant_scope, fence_scope_key)` monotonicity, leases, and key rotation |
| `UFD-09` | Coordinator module | Implement durable journal, five-phase transitions, `CoordinatorEpoch`, crash recovery, and fail-closed states |
| `UFD-10` | Integration & fault tests | Implement all §9 vectors (`F-01`–`F-09`, `R-01`–`R-14`, `D-01`–`D-11`, `W-01`–`W-12`) with deterministic crash hooks |

**Evidence boundary**: Passing doc/bilingual checks proves document structure, source-blob pointer integrity, and link integrity only — not Rust implementation, physical purge, hardware attestation, quorum behavior, or runtime conformance.
