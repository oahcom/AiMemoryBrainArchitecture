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
        - "Issue #3468 (SR20-01): Producer class registry, 10-state attempt fencing, DLQ barrier gate, and immutable late-derivative reconciliation receipt chain"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3468 (SR20-01); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
    canonical_scope: "Authoritative ProducerClassRegistryEntry inventory, 10-state ProducerWork attempt fencing, DLQ barrier retention, and immutable BarrierReconciliationReceipt chain"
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
    source: null
    en: "docs/en/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
  steward: "Owner D (Primary: Memory Brain / ForgetFence), Owner E (Memory Compiler), Owner G (Storage / Admission), Owner I (Security / Attestation)"
---

# Producer Barrier Registry, DLQ Governance, and Late-Derivative Reconciliation Contract (`SR20-01`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3468` / `SR20-01`)
> **Authority & Boundaries**: Complements `03-memory-brain/forget-fence-operation-and-publication-gate.md` (deferred Stage-2 back-link for zero file collision) and consumes `SR19-02` (`#3456`) `authoritative_forget_fence_generation`. Never touches `#3254`. Strictly binds to canonical invariants `I-16`, `I-20`, `I-22`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce `I-25`. `attempt_id` is strictly scoped to a single `ProducerWork` item and MUST NEVER be conflated with `barrier_epoch` or `fencing_epoch`.

## 1. Authoritative Producer Class Registry (`ProducerClassRegistryEntry`)

Every producer capable of emitting canonical or derivative memory writes MUST register a durable `ProducerClassRegistryEntry` attested by Owner I:
- Required fields: `producer_class_id`, `owner_lane`, `registry_epoch`, `status` (`ACTIVE | DRAINING | RETIRED`), `max_lease_duration_ms`, `heartbeat_timeout_ms` (strictly `<= max_lease_duration_ms / 3`), `dlq_channel_id`, and Owner I `attestation_signature`.
- **Admission Enforcement (`Owner G`)**: Any write or publish attempt from an unregistered or `RETIRED` producer class MUST be rejected fail-closed at the storage/publication boundary.
- **Registry Completeness Gate**: During a ForgetFence barrier drain, if any `ACTIVE` or `DRAINING` producer class is absent from the reconciliation inventory or exhibits `registry_epoch` drift, the barrier MUST hold in `BLOCKED_REGISTRY_INCOMPLETE` and MUST NOT close (`I-20`).

## 2. 10-State `ProducerWork` Lifecycle & 3-Factor Atomic Publish Gate

Each `ProducerWork` unit traverses a deterministic 10-state machine (`QUEUED -> LEASED -> EXECUTING -> PUBLISH_PENDING -> PUBLISHED -> TERMINAL`, plus `RETRY_BACKOFF`, `ENQUEUED_DLQ`, `REDRIVING`, `PURGED_WITH_PROOF`):
- Entering `LEASED` monotonically increments `attempt_id` (`attempt_id` belongs exclusively to that `ProducerWork` unit).
- Lease renewals extend `lease_expires_at_utc` by at most `max_lease_duration_ms` and MUST NEVER reset the hard outer cap `max_total_work_ttl_ms` (`I-22`).
- **`PUBLISH_PENDING -> PUBLISHED` 3-Factor Atomic Check**: Publication commits if and only if all three predicates hold atomically in one transaction:
  1. `attempt_id == current_attempt_id`,
  2. `now_utc <= lease_expires_at_utc`, and
  3. `fence_generation_seen >= authoritative_forget_fence_generation`.
  Any violation MUST abort fail-closed and return `ERR_STALE_ATTEMPT_FENCED` (`I-16`, `I-20`).

## 3. DLQ Barrier Governance (`ENQUEUED_DLQ | REDRIVING`)

Items in `ENQUEUED_DLQ` or `REDRIVING` within a forgotten scope MUST hold the ForgetFence barrier in `BARRIER_OPEN`. A DLQ entry may exit barrier-blocking state ONLY through two legal paths:
1. **Auto-Fence Purge**: When `item.fence_generation_seen < authoritative_forget_fence_generation`, automated sweeper purges payload and transitions `ENQUEUED_DLQ -> PURGED_WITH_PROOF -> TERMINAL` with a durable digest proof (`I-20`).
2. **Rate-Limited Redrive**: Controlled operator/scheduler redrive (`REDRIVING`) that allocates a strictly new monotonic `attempt_id`, refreshes `fence_generation_seen`, and re-enters the 3-factor publish gate.

## 4. Immutable `BarrierReconciliationReceipt` Hash Chain & Late Derivatives

A closed `BarrierReconciliationReceipt` (`receipt_version = k`) is strictly **append-only / immutable** and MUST NEVER be overwritten in place (`I-16`):
- If a `LATE_DERIVATIVE` artifact is detected after barrier closure at `receipt_version = k`, Owner D MUST append `receipt_version = k + 1` (linked via `prev_receipt_hash`) with status `BARRIER_REOPENED`, atomically advance `authoritative_forget_fence_generation`, and quarantine/purge the late derivative.
- Only after re-verification passes across all `ACTIVE`/`DRAINING` producer classes and DLQ channels may Owner D append `receipt_version = k + 2` (`BARRIER_CLOSED_REVERIFIED`).

## 5. Falsifiable Acceptance Gates (`GATE-SR20-01-01`..`06`)

- `GATE-SR20-01-01`: Unregistered or `RETIRED` producer class publish attempts fail closed at Owner G; missing `ACTIVE`/`DRAINING` entry or epoch drift holds `BLOCKED_REGISTRY_INCOMPLETE`.
- `GATE-SR20-01-02`: Stale `attempt_id`, expired lease, or `fence_generation_seen < authoritative_forget_fence_generation` returns `ERR_STALE_ATTEMPT_FENCED` 100% of the time.
- `GATE-SR20-01-03`: Repeated lease renewals cannot exceed `max_total_work_ttl_ms` (`I-22`), and `heartbeat_timeout_ms > max_lease_duration_ms / 3` fails registry validation.
- `GATE-SR20-01-04`: Presence of `ENQUEUED_DLQ` or `REDRIVING` items holds `BARRIER_OPEN` until `PURGED_WITH_PROOF -> TERMINAL` or fresh-`attempt_id` redrive completes.
- `GATE-SR20-01-05`: Injected `LATE_DERIVATIVE` preserves `receipt_version = k` verbatim, appends `k + 1` (`BARRIER_REOPENED`) with incremented `authoritative_forget_fence_generation`, and appends `k + 2` on re-close.
- `GATE-SR20-01-06`: Full EN/zh-CN mirror parity, zero `I-25` reference, and zero physical crate bindings pass `GOV-DOC-001` and `GOV-DOC-002`.
