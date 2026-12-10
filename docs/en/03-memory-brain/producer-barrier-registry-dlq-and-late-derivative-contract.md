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

- Source revision: 9f8f689ebcbb1928b0207b80e4976fb03d3a167e
- Source: [Canonical root contract](../../../03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md).
- Chinese counterpart: [生产者屏障注册表、DLQ 治理与迟到派生对账契约](../../zh-CN/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3468` / `SR20-01`; complements `03-memory-brain/forget-fence-operation-and-publication-gate.md` L54/L71/L105/L125/L159–189 with zero file collision, never touches `#3254`, consumes `SR19-02` `#3456` `authoritative_forget_fence_generation`, binds to `I-16`, `I-20`, `I-22`, `I-23`, `I-24`, `GOV-DOC-001`/`GOV-DOC-002`, introduces no `I-25` and 0 crate bindings; no tenth Owner outside Owners A–I).
- Cross-layer epoch isolation: `attempt_id` is strictly scoped to one `ProducerWork` unit and MUST NEVER be conflated, cast, or numerically compared with `barrier_epoch`, `fencing_epoch`, `authoritative_forget_fence_generation`, `PermissionEpoch`, or `CanonicalCommitCursor`.

## 1. Authoritative `ProducerClass` Registry Completeness & Fail-Closed Admission

Every producer capable of emitting canonical or derivative memory writes MUST register a durable `ProducerClassRegistryEntry` attested by Owner I before admission:

| Field | Type / Domain | Normative Constraint | Steward |
|---|---|---|---|
| `producer_class_id` | Opaque stable ID | Globally unique per producer class | Owner D |
| `owner_lane` | Enum (`Owner A`..`Owner I`) | Bound to authenticated module owner | Owner D / I |
| `registry_epoch` | Monotonic uint64 | Incremented on every registry mutation | Owner D |
| `status` | `{ACTIVE, DRAINING, RETIRED}` | Only `ACTIVE` admits new work; `DRAINING` drains in-flight only | Owner D |
| `max_lease_duration_ms` | Positive uint64 | Hard cap for any single lease grant or renewal | Owner E / D |
| `heartbeat_timeout_ms` | Positive uint64 | MUST satisfy `heartbeat_timeout_ms <= max_lease_duration_ms / 3` | Owner E / D |
| `dlq_channel_id` | Opaque channel ID | Mandatory durable DLQ binding for barrier accounting | Owner E |
| `attestation_signature` | Cryptographic signature | Owner I attestation over canonical entry digest | Owner I |

- **Fail-Closed Admission (`Owner G` / Storage Boundary)**: Any write or publish attempt from an unregistered, `RETIRED`, or unattested producer class MUST be rejected fail-closed (`ERR_UNREGISTERED_OR_RETIRED_PRODUCER`) with zero visible mutation.
- **Registry Completeness Gate (`I-20`)**: Missing `ACTIVE`/`DRAINING` in-flight inventory, unreachable classes, or `registry_epoch` drift holds the barrier in `BLOCKED_REGISTRY_INCOMPLETE` and blocks closure.

## 2. 10-State `ProducerWork` Legal Transition Matrix & Lease Fencing

Aligned with `03-memory-brain/forget-fence-operation-and-publication-gate.md` §4, each `ProducerWork` item traverses 10 states (`ABSENT`, `REGISTERED`, `QUEUED`, `LEASED`, `RUNNING`, `STAGED`, `DEPENDENCY_REGISTERED`, `PUBLISH_PENDING`, `PUBLISHED`, `TERMINAL`):

| Current State | Allowed Next State(s) | Guard & Fencing Semantics |
|---|---|---|
| `ABSENT` | `REGISTERED` | Valid `ACTIVE` registry entry + durable `RegistrationReceipt` persisting immutable `work_created_at_utc` |
| `REGISTERED` | `QUEUED`, `TERMINAL` | Enqueue for execution, or post-fence suppression with no-publish proof |
| `QUEUED` | `LEASED`, `TERMINAL` | Lease acquisition strictly increments `attempt_id`; or Auto-Fence Purge (`PURGED_WITH_PROOF`) |
| `LEASED` | `RUNNING`, `QUEUED`, `TERMINAL` | Active lease + `now_utc <= work_created_at_utc + max_total_work_ttl_ms`; expiry/failure retries via `QUEUED` or parks in DLQ (`BARRIER_OPEN`) |
| `RUNNING` | `STAGED`, `QUEUED`, `TERMINAL` | Private artifact staged, retry/DLQ parking, or fenced purge |
| `STAGED` | `DEPENDENCY_REGISTERED`, `QUEUED`, `TERMINAL` | Complete dependency lineage persisted durably before publish gate |
| `DEPENDENCY_REGISTERED` | `PUBLISH_PENDING`, `QUEUED`, `TERMINAL` | Ready for atomic 3-factor publish gate, or fenced quarantine/purge |
| `PUBLISH_PENDING` | `PUBLISHED`, `QUEUED`, `TERMINAL` | Commits `PUBLISHED` iff all 3 atomic fencing predicates pass; else fail-closed |
| `PUBLISHED` | `TERMINAL` | Durable visibility receipt recorded and barrier accounting completed |
| `TERMINAL` | *(none)* | Strictly absorbing; reactivation is forbidden |

- **Monotonic `attempt_id`, Immutable `work_created_at_utc` & Outer TTL Cap (`I-22`)**: `work_created_at_utc` (UTC timestamp, millisecond precision) is generated once by Owner D upon initial `ABSENT -> REGISTERED` admission, persisted durably in the `ProducerWork` ledger record and `RegistrationReceipt`, and bound immutably to the logical `ProducerWorkItemId` across all retries, lease renewals, DLQ parking, and redrives (never reassigned by later attempts). Entering `LEASED` monotonically increments `attempt_id`. Renewals extend `lease_expires_at_utc` by at most `max_lease_duration_ms` and NEVER reset `work_created_at_utc` or `now_utc <= work_created_at_utc + max_total_work_ttl_ms`.
- **Illegal Transition Rejection**: Any unlisted cross-state jump, illegal backward regression, or `TERMINAL` reactivation fails closed (`ERR_ILLEGAL_WORK_TRANSITION` / `ERR_TERMINAL_REACTIVATION_FORBIDDEN`).
- **3-Factor Atomic Publish Gate (`PUBLISH_PENDING -> PUBLISHED`)**: Commits iff `attempt_id == current_attempt_id` ∧ `now_utc <= lease_expires_at_utc` ∧ `fence_generation_seen >= authoritative_forget_fence_generation`; any violation aborts fail-closed with `ERR_STALE_ATTEMPT_FENCED` and zero-byte contamination (`I-16`, `I-20`).

## 3. DLQ `BARRIER_OPEN` Retention & Dual-Path Drain

Dead-lettered work carries `dlq_status ∈ {NONE, ENQUEUED_DLQ, REDRIVING, PURGED_WITH_PROOF}` orthogonal to the 10-state lifecycle:
- **Mandatory `BARRIER_OPEN` Invariant**: Any item in `ENQUEUED_DLQ` or `REDRIVING` MUST NOT enter `TERMINAL` and MUST hold `BARRIER_OPEN` to prevent Ghost Publication.
- **Exactly Two Legal Exit Paths**:
  1. **Auto-Fence Purge (`I-20`)**: When `fence_generation_seen < authoritative_forget_fence_generation` or covered by a forget scope, automated purge destroys payload with verifiable digest proof (`PURGED_WITH_PROOF`) and idempotently transitions to `TERMINAL`.
  2. **Rate-Limited Redrive**: Controlled redrive (`REDRIVING`) re-enqueues into `QUEUED -> LEASED` with a strictly newer `attempt_id`, refreshes `fence_generation_seen`, and re-runs the full §2 3-factor publish gate.

## 4. Immutable 6-State `BarrierReconciliationReceipt` Hash Chain & `LATE_DERIVATIVE` Reopen

Aligned with `03-memory-brain/forget-fence-operation-and-publication-gate.md` §3.9, `BarrierReconciliationReceipt` defines 6 `reconciliation_status` values (`DRAINED`, `OPEN_WORK`, `OPEN_DEPENDENCY`, `REGISTRY_GAP`, `LATE_DERIVATIVE`, `UNKNOWN`) paired with `barrier_effective_state ∈ {BARRIER_OPEN, BLOCKED_REGISTRY_INCOMPLETE, BARRIER_DRAINED, BARRIER_REOPENED, BARRIER_CLOSED_REVERIFIED}`:
- **Append-Only Immutability (`I-16`)**: Historical `receipt_version = k` (including `DRAINED`) is NEVER overwritten or downgraded in place.
- **Monotonic Reopen Chain (`k -> k + 1 -> k + 2`)**: Upon detecting a post-closure `LATE_DERIVATIVE`, Owner D atomically appends `k + 1` (`prev_receipt_hash = hash(receipt_k)`, `reconciliation_status = LATE_DERIVATIVE`, `barrier_effective_state = BARRIER_REOPENED`), monotonically advances `authoritative_forget_fence_generation`, and triggers compensating purge; only after full re-verification across all `ACTIVE`/`DRAINING` classes and DLQs may Owner D append `k + 2` (`DRAINED` / `BARRIER_CLOSED_REVERIFIED`).

## 5. Falsifiable Acceptance Gates (`GATE-SR20-01-01`..`06`)

- **`GATE-SR20-01-01`**: Unreachable/`registry_epoch`-drifted `ACTIVE`/`DRAINING` class or unregistered/`RETIRED` shadow producer holds `BLOCKED_REGISTRY_INCOMPLETE` 100% and fails closed at Owner G.
- **`GATE-SR20-01-02`**: Expired lease, stale `attempt_id = N < current_attempt_id`, or `fence_generation_seen < authoritative_forget_fence_generation` returns `ERR_STALE_ATTEMPT_FENCED` 100% with zero-byte contamination.
- **`GATE-SR20-01-03`**: Illegal 10-state cross-state/backward transitions and `TERMINAL` reactivation are rejected 100%; lease renewals never exceed `max_total_work_ttl_ms` (`I-22`), and `heartbeat_timeout_ms > max_lease_duration_ms / 3` fails registry validation.
- **`GATE-SR20-01-04`**: Unpurged `ENQUEUED_DLQ`/`REDRIVING` items block `DRAINED` (`BARRIER_OPEN`) 100%; Auto-Fence Purge (`PURGED_WITH_PROOF -> TERMINAL`) drains idempotently to zero, and Redrive enforces a fresh `attempt_id` through the 3-factor gate.
- **`GATE-SR20-01-05`**: Post-closure `LATE_DERIVATIVE` preserves `receipt_version = k` verbatim, appends `k + 1` (`LATE_DERIVATIVE` / `BARRIER_REOPENED`) with advanced `authoritative_forget_fence_generation`, and appends `k + 2` on re-closure.
- **`GATE-SR20-01-06`**: Pure-architecture compliance (0 `crates/**`/code/CI script edits, 0 `I-25`) and 1:1 `docs/{en,zh-CN}/` bilingual parity (`I-23`/`I-24`, `GOV-DOC-001`/`GOV-DOC-002`) pass 100%.
