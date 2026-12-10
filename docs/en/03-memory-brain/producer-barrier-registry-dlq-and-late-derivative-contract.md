---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3468 (SR20-01): English mirror of producer barrier registry, 10-state ProducerWork attempt fencing, DLQ BARRIER_OPEN governance, and immutable BarrierReconciliationReceipt late-derivative chain"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3468 (SR20-01); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "Authoritative ProducerClassRegistryEntry completeness, 10-state ProducerWork transition matrix & attempt fencing, DLQ BARRIER_OPEN drain, and immutable BarrierReconciliationReceipt late-derivative chain"
    canonical_scope_id: "memory-brain/producer-barrier-registry-dlq-late-derivative"
    canonical_scope_keywords:
      - "producer-barrier"
      - "attempt-fencing"
      - "dlq-purge"
      - "late-derivative"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
  steward: "Owner D (Primary: Memory Brain / ForgetFence), Owner E (Memory Compiler), Owner G (Context / Admission Boundary), Owner I (Security / Attestation)"
---

# Producer Barrier Registry, DLQ Governance, and Late-Derivative Reconciliation Contract (`SR20-01`)

- Source revision: 90e2339cf31353ed11f5972353852741ae312fd5
- Source: [Canonical root contract](../../../03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md).
- Chinese counterpart: [生产者屏障注册表、DLQ 治理与迟到派生对账契约](../../zh-CN/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3468` / `SR20-01`; complements `03-memory-brain/forget-fence-operation-and-publication-gate.md` (producer-barrier, DLQ, and late-derivative gaps) via a zero-collision Stage-1 standalone contract, never touches `#3254`, consumes `SR19-02` `#3456` `authoritative_forget_fence_generation`, strictly binds to canonical invariants `I-16` idempotent state-changing protocol retries, `I-20` forget/retention governance over derivatives and secondary representations, `I-22` no unmeasured runtime performance/SLA claims with lease/TTL/redrive parameters as configurable safety bounds, `I-23`/`I-24`, and `GOV-DOC-001`/`GOV-DOC-002`; introduces **no new canonical invariants** beyond the existing catalog and **0** physical Rust/crate line bindings; no tenth Owner exists outside Owners A–I).
- Cross-layer epoch isolation: `attempt_id` is strictly scoped to a single `ProducerWork` unit and MUST NEVER be conflated, cast, or numerically compared with `barrier_epoch`, `fencing_epoch`, `authoritative_forget_fence_generation`, `PermissionEpoch`, or `CanonicalCommitCursor`.

## 1. Authoritative `ProducerClass` Registry Completeness & Fail-Closed Admission

Every producer capable of emitting canonical or derivative memory writes MUST register a durable `ProducerClassRegistryEntry` attested by Owner I before admission.

| Field | Type / Domain | Normative Constraint | Steward |
|---|---|---|---|
| `producer_class_id` | Opaque stable ID | Globally unique per producer class | Owner D |
| `owner_lane` | Enum (`Owner A`..`Owner I`) | Bound to authenticated module owner | Owner D / I |
| `registry_epoch` | Monotonic uint64 | Incremented on every registry mutation | Owner D |
| `status` | `{ACTIVE, DRAINING, RETIRED}` | Lifecycle state mapped to §3.1/§4 below | Owner D |
| `max_lease_duration_ms` | Positive uint64 | Hard cap for any single lease grant or renewal | Owner E / D |
| `heartbeat_timeout_ms` | Positive uint64 | MUST satisfy `heartbeat_timeout_ms <= max_lease_duration_ms / 3` | Owner E / D |
| `dlq_channel_id` | Opaque channel ID | Mandatory durable DLQ binding for barrier accounting | Owner E |
| `attestation_signature` | Cryptographic signature | Owner I attestation over canonical entry digest | Owner I |

- **Compatibility Mapping to `forget-fence-operation-and-publication-gate.md` §3.1/§4**:
  - `ACTIVE` maps 1:1 to `ENABLED` (admits new work and participates in barrier inventory).
  - `DRAINING` maps to `DISABLED` or `QUARANTINED` while in-flight or DLQ work remains (blocks new admission; existing work stays in barrier accounting until `TERMINAL`).
  - `RETIRED` maps to terminal `DISABLED` after all in-flight and DLQ items reach `TERMINAL` (zero remaining work; permanently denied admission/publication).
- **Fail-Closed Admission (`Owner G` / Storage Boundary)**: Any write or publish attempt from an unregistered, `RETIRED`, or unattested producer class MUST be rejected fail-closed (`ERR_UNREGISTERED_OR_RETIRED_PRODUCER`) with zero visible mutation.
- **Registry Completeness Gate (`I-20`)**: During a ForgetFence barrier drain, if any `ACTIVE` or `DRAINING` producer class fails to report its in-flight inventory, is unreachable, or exhibits `registry_epoch` drift against the barrier snapshot, the barrier MUST remain in `BLOCKED_REGISTRY_INCOMPLETE` and MUST NOT close.

## 2. 10-State `ProducerWork` Legal Transition Matrix & Lease Fencing

Aligned with `03-memory-brain/forget-fence-operation-and-publication-gate.md` §4, each `ProducerWork` item traverses a deterministic 10-state lifecycle: `ABSENT`, `REGISTERED`, `QUEUED`, `LEASED`, `RUNNING`, `STAGED`, `DEPENDENCY_REGISTERED`, `PUBLISH_PENDING`, `PUBLISHED`, and `TERMINAL`.

| Current State | Allowed Next State(s) | Guard & Fencing Semantics |
|---|---|---|
| `ABSENT` | `REGISTERED` | Valid `ACTIVE` registry entry + durable `RegistrationReceipt` persisting immutable `work_created_at_utc` |
| `REGISTERED` | `QUEUED`, `TERMINAL` | Enqueue for execution, or post-fence suppression to `TERMINAL` only with durable no-publication proof |
| `QUEUED` | `LEASED`, `TERMINAL` | Lease acquisition requires `now_utc < work_created_at_utc + max_total_work_ttl_ms`, strictly increments `attempt_id` (`current_attempt_id + 1`), and persists a fresh lease with `now_utc < lease_expires_at_utc <= work_created_at_utc + max_total_work_ttl_ms` and `(lease_expires_at_utc - now_utc) <= max_lease_duration_ms`; or fenced purge (`PURGED_WITH_PROOF`) with durable no-publication proof |
| `LEASED` | `RUNNING`, `QUEUED`, `TERMINAL` | Active lease (`lease_expires_at_utc > now_utc`) + `now_utc < work_created_at_utc + max_total_work_ttl_ms`; expiry/failure retries via `QUEUED` or parks in DLQ atomically as `(QUEUED, ENQUEUED_DLQ)` (`BARRIER_OPEN`); `TERMINAL` requires durable no-publication proof |
| `RUNNING` | `STAGED`, `QUEUED`, `TERMINAL` | Private artifact staged, retry via `QUEUED` / DLQ parking atomically as `(QUEUED, ENQUEUED_DLQ)`, or fenced purge with durable no-publication proof |
| `STAGED` | `DEPENDENCY_REGISTERED`, `QUEUED`, `TERMINAL` | Complete dependency lineage persisted durably before publish gate, retry/DLQ parking as `(QUEUED, ENQUEUED_DLQ)`, or fenced purge with durable no-publication proof |
| `DEPENDENCY_REGISTERED` | `PUBLISH_PENDING`, `QUEUED`, `TERMINAL` | Ready for atomic publish gate, retry/DLQ parking as `(QUEUED, ENQUEUED_DLQ)`, or fenced quarantine/purge with durable no-publication proof |
| `PUBLISH_PENDING` | `PUBLISHED`, `QUEUED`, `TERMINAL` | Commits `PUBLISHED` iff §3.6 prerequisites and all 3 fencing predicates pass atomically, retry/DLQ parking as `(QUEUED, ENQUEUED_DLQ)`, or `TERMINAL` without publish requiring durable no-publication proof |
| `PUBLISHED` | `TERMINAL` | Durable `PublicationReceipt` and `ProducerWorkTerminalReceipt` recorded and barrier accounting completed |
| `TERMINAL` | *(none)* | Strictly absorbing; any reactivation attempt is forbidden |

- **Uniform Terminal Evidence Rule (aligned with §3.7 & §4)**: Every non-publish transition into `TERMINAL` (suppression, quarantine, or Auto-Fence Purge) MUST persist a durable `ProducerWorkTerminalReceipt` plus durable no-publication proof (proving no staged artifact became visible and no further attempt can publish). The `PUBLISHED -> TERMINAL` path MUST persist both `PublicationReceipt` and `ProducerWorkTerminalReceipt`.
- **Monotonic `attempt_id`, Immutable `work_created_at_utc` & Outer TTL Cap**: `work_created_at_utc` (UTC timestamp, millisecond precision) is generated once by Owner D upon initial `ABSENT -> REGISTERED` admission, persisted durably in the `ProducerWork` ledger record and `RegistrationReceipt`, and bound immutably to the logical `ProducerWorkItemId` across all retries, lease renewals, DLQ parking, and redrives (never reassigned by later attempts). Every lease acquisition (`QUEUED -> LEASED`, including initial acquisition, non-Redrive retries, and Redrive) and every lease renewal MUST satisfy `now_utc < work_created_at_utc + max_total_work_ttl_ms` (failing closed whenever `now_utc >= work_created_at_utc + max_total_work_ttl_ms`, leaving zero or negative remaining outer TTL) and persist `lease_expires_at_utc > now_utc` bounded by `(lease_expires_at_utc - now_utc) <= max_lease_duration_ms` and `lease_expires_at_utc <= work_created_at_utc + max_total_work_ttl_ms`. Entering `LEASED` MUST monotonically increment `attempt_id` for that `ProducerWork` unit; lease renewals MUST NEVER reset `work_created_at_utc` or exceed the outer TTL cap. (Per `I-22`, these bounds are safety invariants, not unmeasured performance claims.)
- **Illegal Transition Rejection**: Any unlisted cross-state jump, backward regression outside explicit retry paths, or reactivation from `TERMINAL` MUST be rejected fail-closed (`ERR_ILLEGAL_WORK_TRANSITION` / `ERR_TERMINAL_REACTIVATION_FORBIDDEN`).
- **3-Factor Atomic Publish Gate (`PUBLISH_PENDING -> PUBLISHED`, additive to §3.6)**: In addition to—and never replacing—all existing prerequisites in `03-memory-brain/forget-fence-operation-and-publication-gate.md` §3.6 (valid `RegistrationReceipt`, complete durable `DependencyRegistrationReceipt`, current Owner I `PermissionEpoch` and authorization decision, and single linearizable fence-plus-visibility commit), publication commits if and only if all three attempt-fencing predicates also hold atomically at that same linearizable boundary:
  1. `attempt_id == current_attempt_id`,
  2. `now_utc < lease_expires_at_utc`, and
  3. `fence_generation_seen >= authoritative_forget_fence_generation`.
  Any violation MUST abort fail-closed and return `ERR_STALE_ATTEMPT_FENCED` with zero-byte visible contamination and idempotent stale-retry rejection (`I-16`, `I-20`).

## 3. DLQ `BARRIER_OPEN` Retention & Dual-Path Drain

Dead-lettered work carries an explicit `dlq_status ∈ {NONE, ENQUEUED_DLQ, REDRIVING, PURGED_WITH_PROOF}` orthogonal to the 10-state lifecycle, subject to the **DLQ Parking Lifecycle Invariant**: parking any item from `{LEASED, RUNNING, STAGED, DEPENDENCY_REGISTERED, PUBLISH_PENDING}` into DLQ MUST atomically transition its 10-state lifecycle along the legal `-> QUEUED` edge while setting `dlq_status = ENQUEUED_DLQ`, so every parked DLQ item canonically rests at `(state = QUEUED, dlq_status = ENQUEUED_DLQ)`.

- **Mandatory `BARRIER_OPEN` Invariant (`I-20`)**: Any `ProducerWork` with `dlq_status ∈ {ENQUEUED_DLQ, REDRIVING}` is strictly forbidden from transitioning to `TERMINAL` and MUST hold the ForgetFence barrier in `BARRIER_OPEN`, preventing Ghost Publication.
- **Exactly Two Legal Exit Paths**:
  1. **Auto-Fence Purge (`I-16`, `I-20`)**: When `fence_generation_seen < authoritative_forget_fence_generation` or the work lineage falls under an active forget scope, the automated sweeper idempotently purges the payload, persists a verifiable digest proof and durable no-publication proof, sets `dlq_status = PURGED_WITH_PROOF`, releases the DLQ barrier hold, and transitions `ProducerWork -> TERMINAL`.
  2. **Rate-Limited Redrive (`I-16`, `I-20`)**: Controlled operator/scheduler redrive MUST carry a stable `RedriveOperationId` (idempotency key bound to `ProducerWorkItemId`) and a `canonical_request_digest` (covering `ProducerWorkItemId`, `dlq_channel_id`, redrive parameters, and actor/policy scope). Upon admission, Owner D atomically verifies the guard `(state == QUEUED && dlq_status == ENQUEUED_DLQ)` (rejecting any other state fail-closed), persists the Redrive ledger record, transitions `(QUEUED, ENQUEUED_DLQ) -> (QUEUED, REDRIVING)`, and then executes the legal §2 `QUEUED -> LEASED` transition: at `QUEUED -> LEASED`, Owner D atomically allocates **exactly one** strictly newer monotonic `attempt_id` bound 1:1 to that `RedriveOperationId` (never double-incremented across redrive admission and lease acquisition), persists a fresh durable execution lease with `lease_expires_at_utc = min(now_utc + granted_lease_duration_ms, work_created_at_utc + max_total_work_ttl_ms)` where `0 < granted_lease_duration_ms <= max_lease_duration_ms` and `lease_expires_at_utc > now_utc` (if `now_utc >= work_created_at_utc + max_total_work_ttl_ms`, leaving zero or negative remaining outer TTL, redrive MUST fail closed and follow Auto-Fence Purge with durable no-publication proof), refreshes `fence_generation_seen`, and re-executes the full §2 publish gate (including §3.6 prerequisites):
     - **Idempotent Retry & Conflict (`I-16`)**: Re-submitting the same `(RedriveOperationId, canonical_request_digest)` MUST NOT allocate another `attempt_id` or start a second execution; it MUST return the original persisted outcome (`IN_PROGRESS`, `SUCCEEDED` with `RedriveCompletionReceipt`, `FENCED_PURGED` with `ProducerWorkTerminalReceipt` and no-publication proof, or `FAILED_REENQUEUED`). Re-submitting the same `RedriveOperationId` with a different `canonical_request_digest` MUST fail closed with `ERR_IDEMPOTENCY_CONFLICT` and zero state mutation.
     - **Uncertain ACK Query Recovery (`I-16`)**: Aligned with `03-memory-brain/forget-fence-operation-and-publication-gate.md` §5, if a Redrive request loses its ACK or has an uncertain commit outcome, the caller MUST query the Redrive operation ledger by the original `RedriveOperationId` (or retry with the identical `RedriveOperationId` and `canonical_request_digest`) to recover the authoritative outcome; while unresolved (`UNKNOWN`), any staged artifact MUST remain hidden (`BARRIER_OPEN`) and MUST NEVER be assumed succeeded. A subsequent redrive after a confirmed `FAILED_REENQUEUED` outcome requires a fresh `RedriveOperationId` to allocate a new `attempt_id`.
     - **On Redrive Publish Success**: Atomically with the `PUBLISHED` commit, record `RedriveOperationId` as `SUCCEEDED`, persist a durable `RedriveCompletionReceipt` bound to `RedriveOperationId`, transition `dlq_status: REDRIVING -> NONE`, release the DLQ barrier hold, and permit `PUBLISHED -> TERMINAL`.
     - **On Redrive Fenced/Suppressed**: Record `RedriveOperationId` as `FENCED_PURGED` and follow Auto-Fence Purge (`REDRIVING -> PURGED_WITH_PROOF -> TERMINAL`) with durable no-publication proof.
     - **On Redrive Failure/Timeout**: Record `RedriveOperationId` as `FAILED_REENQUEUED` and atomically return via the legal §2 `-> QUEUED` edge to `(state = QUEUED, dlq_status = ENQUEUED_DLQ)` while maintaining `BARRIER_OPEN`.

## 4. Immutable 6-State `BarrierReconciliationReceipt` Hash Chain & `LATE_DERIVATIVE` Reopen

Aligned with `03-memory-brain/forget-fence-operation-and-publication-gate.md` §3.9, `BarrierReconciliationReceipt` exposes 6 normative `reconciliation_status` values (`DRAINED`, `OPEN_WORK`, `OPEN_DEPENDENCY`, `REGISTRY_GAP`, `LATE_DERIVATIVE`, `UNKNOWN`) paired with `barrier_effective_state ∈ {BARRIER_OPEN, BLOCKED_REGISTRY_INCOMPLETE, BARRIER_DRAINED, BARRIER_REOPENED, BARRIER_CLOSED_REVERIFIED}`.

- **Append-Only Immutability & Idempotent Reconciliation (`I-16`, `I-20`)**: A historical receipt at `receipt_version = k` (including `reconciliation_status = DRAINED`) MUST NEVER be overwritten, mutated, or downgraded in place. Re-running reconciliation on an identical checkpoint idempotently returns the same receipt (`I-16`).
- **Monotonic Reopen Chain (`k -> k + 1 -> k + 2`)**:
  1. **Detection (`k + 1`)**: If a `LATE_DERIVATIVE` artifact is detected after barrier closure at `receipt_version = k`, Owner D MUST atomically append `receipt_version = k + 1` linked via `prev_receipt_hash = hash(receipt_k)` with `reconciliation_status = LATE_DERIVATIVE` and `barrier_effective_state = BARRIER_REOPENED`, monotonically advance `authoritative_forget_fence_generation`, and trigger compensating quarantine/purge (`I-20`).
  2. **Re-Closure (`k + 2`)**: Only after compensating cleanup completes and full re-verification passes across all `ACTIVE`/`DRAINING` producer classes and DLQ channels may Owner D append `receipt_version = k + 2` (`prev_receipt_hash = hash(receipt_{k+1})`, `reconciliation_status = DRAINED`, `barrier_effective_state = BARRIER_CLOSED_REVERIFIED`).

## 5. Falsifiable Acceptance Gates (`GATE-SR20-01-01`..`06`)

- **`GATE-SR20-01-01`**: If any `ACTIVE`/`DRAINING` producer class is unreachable or exhibits `registry_epoch` drift, or if an unregistered/`RETIRED` shadow producer attempts a write/publish, the barrier holds `BLOCKED_REGISTRY_INCOMPLETE` 100% of the time and Owner G rejects fail-closed.
- **`GATE-SR20-01-02`**: A late commit from an expired lease (including the exact expiry boundary `now_utc >= lease_expires_at_utc`), a stale `attempt_id = N < current_attempt_id`, or `fence_generation_seen < authoritative_forget_fence_generation` returns `ERR_STALE_ATTEMPT_FENCED` 100% of the time with zero-byte contamination, while preserving all §3.6 dependency, registration, and Owner I `PermissionEpoch` checks.
- **`GATE-SR20-01-03`**: Illegal cross-state/backward jumps across the 10-state `ProducerWork` machine, `TERMINAL` transitions lacking durable no-publication/visibility proof, and `TERMINAL` reactivation are rejected 100% of the time; general lease acquisition (initial acquisition and non-Redrive retries) and lease renewals reject `now_utc >= work_created_at_utc + max_total_work_ttl_ms` fail-closed 100% of the time, enforce `now_utc < lease_expires_at_utc <= work_created_at_utc + max_total_work_ttl_ms` and `(lease_expires_at_utc - now_utc) <= max_lease_duration_ms`, and never reset `work_created_at_utc`; `heartbeat_timeout_ms > max_lease_duration_ms / 3` fails registry validation.
- **`GATE-SR20-01-04`**: Any unpurged `ENQUEUED_DLQ` or `REDRIVING` item blocks `DRAINED` (`BARRIER_OPEN`) 100% of the time; parking into DLQ canonically places the item at `(QUEUED, ENQUEUED_DLQ)`; Auto-Fence Purge (`PURGED_WITH_PROOF -> TERMINAL`) drains idempotently to zero; successful Redrive (including a previously lease-expired DLQ item with `now_utc < work_created_at_utc + max_total_work_ttl_ms`) transitions `(QUEUED, ENQUEUED_DLQ) -> (QUEUED, REDRIVING) -> (LEASED, REDRIVING)`, atomically binds a single incremented `attempt_id` and fresh durable `lease_expires_at_utc` (`now_utc < lease_expires_at_utc <= work_created_at_utc + max_total_work_ttl_ms` and `(lease_expires_at_utc - now_utc) <= max_lease_duration_ms`) to the fresh `RedriveOperationId`, and clears `REDRIVING -> NONE` with durable `RedriveCompletionReceipt` to release the barrier (while zero/negative remaining outer TTL fails closed to Auto-Fence Purge, and failed Redrive records `FAILED_REENQUEUED` and returns to `(QUEUED, ENQUEUED_DLQ)` with `BARRIER_OPEN`); duplicate submission of the same `(RedriveOperationId, canonical_request_digest)` returns the original persisted result without allocating a new `attempt_id` 100% of the time, mismatched digests for the same `RedriveOperationId` fail closed with `ERR_IDEMPOTENCY_CONFLICT` 100% of the time, and lost/uncertain Redrive ACKs recover deterministically by querying `RedriveOperationId` while keeping unresolved artifacts hidden (`BARRIER_OPEN`).
- **`GATE-SR20-01-05`**: Injecting `LATE_DERIVATIVE` post-closure preserves `receipt_version = k` verbatim, appends `k + 1` (`LATE_DERIVATIVE` / `BARRIER_REOPENED`) with incremented `authoritative_forget_fence_generation`, and appends `k + 2` upon re-verification.
- **`GATE-SR20-01-06`**: Pure-architecture compliance (0 `crates/**`/code/CI script edits, 0 unapproved new invariant additions, accurate `I-16`/`I-20`/`I-22` bindings) and 1:1 `docs/{en,zh-CN}/` bilingual parity (`I-23`/`I-24`, `GOV-DOC-001`/`GOV-DOC-002`) pass 100%.
