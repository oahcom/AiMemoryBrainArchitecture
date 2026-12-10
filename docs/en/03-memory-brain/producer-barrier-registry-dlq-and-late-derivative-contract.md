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
        - "Issue #3468 (SR20-01): English mirror of producer barrier registry, DLQ governance, and late-derivative reconciliation contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3468 (SR20-01); runtime verification remains OPEN/Unverified."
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
    source: "03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md"
  steward: "Owner D (Primary: Memory Brain / ForgetFence), Owner E (Memory Compiler), Owner G (Storage / Admission), Owner I (Security / Attestation)"
---

# Producer Barrier Registry, DLQ Governance, and Late-Derivative Reconciliation Contract (`SR20-01`)

- Source specification: [Canonical root contract](../../../03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- Source revision: ab398a1cb417fab85779ec454e2bdda12d13c2a0
- Chinese counterpart: [生产者屏障注册表、DLQ 治理与迟到派生对账契约](../../zh-CN/03-memory-brain/producer-barrier-registry-dlq-and-late-derivative-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3468` / `SR20-01`; binds to `I-16`, `I-20`, `I-22`, `GOV-DOC-001`/`002`; does not introduce `I-25`).

## 1. Producer Registry & 10-State `ProducerWork` Attempt Fencing

- Every producer class requires an Owner I-attested `ProducerClassRegistryEntry` (`producer_class_id`, `owner_lane`, `registry_epoch`, `status ∈ {ACTIVE, DRAINING, RETIRED}`, `max_lease_duration_ms`, `heartbeat_timeout_ms <= max_lease_duration_ms / 3`, `dlq_channel_id`, `attestation_signature`). Owner G rejects unregistered/`RETIRED` writers; incomplete `ACTIVE`/`DRAINING` inventory or epoch drift holds `BLOCKED_REGISTRY_INCOMPLETE`.
- `attempt_id` is strictly scoped to one `ProducerWork` item (never mixed with `barrier_epoch`/`fencing_epoch`), increments monotonically on `LEASED`, respects `max_total_work_ttl_ms` (renewals do not reset), and enforces a 3-factor atomic check on `PUBLISH_PENDING -> PUBLISHED` (`attempt_id == current_attempt_id` ∧ `now_utc <= lease_expires_at_utc` ∧ `fence_generation_seen >= authoritative_forget_fence_generation`), returning `ERR_STALE_ATTEMPT_FENCED` on failure.

## 2. DLQ Barrier Gate & Immutable `BarrierReconciliationReceipt` Chain

- `ENQUEUED_DLQ` / `REDRIVING` items hold `BARRIER_OPEN` and exit only via Auto-Fence Purge (`PURGED_WITH_PROOF -> TERMINAL`) or rate-limited Redrive with a fresh `attempt_id`.
- `BarrierReconciliationReceipt` is an append-only hash chain (`receipt_version = k` never overwritten): `LATE_DERIVATIVE` appends `k + 1` (`BARRIER_REOPENED`), advances `authoritative_forget_fence_generation`, and appends `k + 2` on re-closure.

## 3. Falsifiable Acceptance Gates (`GATE-SR20-01-01`..`06`)

- `GATE-SR20-01-01..06` verify: unregistered/`RETIRED` rejection & `BLOCKED_REGISTRY_INCOMPLETE`, 3-factor `ERR_STALE_ATTEMPT_FENCED`, `max_total_work_ttl_ms` & heartbeat ratio cap, DLQ `BARRIER_OPEN` retention & purge/redrive exit, immutable `k -> k+1 -> k+2` late-derivative chain, and `GOV-DOC-001`/`002` parity.
