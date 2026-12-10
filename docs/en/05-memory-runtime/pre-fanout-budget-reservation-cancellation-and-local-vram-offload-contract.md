---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract"
    canonical_scope_id: "memory-runtime/pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md"
---

# Pre-Fanout Budget Reservation, Cooperative Cancellation Propagation, and Local 12-16 GB VRAM Offload Admission Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md](../../../05-memory-runtime/pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md)
- Source revision: 337274e27c17b4e9e69022a0966f7faa3a366462

## 1. Scope and Normative Authority

This normative contract resolves `SR22-04` (`I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`) by defining acquire-before-fanout atomic budget reservation, `H <-> F` cooperative cancellation checkpoints `C1..C6`, and anti-thrashing `12-16 GB VRAM` offload admission control. Planned Stage-2 back-link anchor: `05-memory-runtime/runtime-scheduling.md` (L54, L69, L90, L123, L138).

## 2. `PreFanoutBudgetReservationContract` (`I-13`, `I-16`, `I-20`)

1. Every multi-channel fanout MUST atomically acquire a `BudgetReservationToken` in state `RESERVED` prior to dispatch:
   `reservation_id`, `workload_class`, `principal_quota_id`, `scope_id`, `reserved_cpu_units`, `reserved_ram_bytes`, `reserved_vram_bytes`, `reserved_io_ops`, `deadline_utc`, `lease_ttl_ms` (`TO_VALIDATE`), and `state` in `{RESERVED, RELEASED, EXPIRED_RECLAIMED}`.
2. Token release MUST use RAII + CAS idempotency; duplicate release or post-expiry release MUST return `ALREADY_RELEASED` with zero quota leak (`I-16`).
3. Budget exhaustion MUST return typed `BUDGET_EXHAUSTED_PARTIAL` (`exhausted_dimension`, `omitted_stages[]`, `completed_stages[]`, `safety_fence_verified: true`); returning unverified results by skipping `I-13`/`I-20` fences is strictly prohibited.

## 3. `CooperativeCancellationPropagationContract` (`H <-> F`)

1. Standard cancellation codes: `CANCELLED_CLIENT_ABORT`, `CANCELLED_DEADLINE_EXCEEDED`, and `CANCELLED_PREEMPTED_BY_SAFETY`.
2. Six mandatory cooperative cancellation checkpoints (`C1..C6`) span protocol ingress (`C1`), pre-fanout admission (`C2`), per-channel dispatch (`C3`), fusion/hydration (`C4`), activation packing (`C5`), and pre-emission handoff (`C6`), bounded by `cancellation_delay_ms` (`TO_VALIDATE`).
3. Cancellation abort paths MUST release tokens atomically and MUST NEVER bypass `I-13`/`I-20` security checks or leak unfenced partial payloads.

## 4. `LocalVramOffloadAdmissionContract` (`12-16 GB VRAM`, `I-22`)

1. Local GPU VRAM offload is strictly optional and gated by `vram_headroom_reserve_bytes` (`TO_VALIDATE`).
2. Offload admission MUST prevent host RAM paging thrash; when free VRAM is below `vram_headroom_reserve_bytes`, the runtime MUST deterministically and cleanly degrade to `OFFLOAD_FALLBACK_CPU_ONLY` with zero errors.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR22-04-01` | Every multi-channel fanout holds a valid `RESERVED` `BudgetReservationToken` prior to dispatch. |
| `GATE-SR22-04-02` | Concurrent duplicate release and lease-expiry races return idempotent `ALREADY_RELEASED` with zero quota leak (`I-16`). |
| `GATE-SR22-04-03` | `BUDGET_EXHAUSTED_PARTIAL` responses maintain `safety_fence_verified == true` (`I-13`, `I-20`). |
| `GATE-SR22-04-04` | Injecting cancellation at any `C1..C6` checkpoint terminates within bounded `cancellation_delay_ms` and reclaims tokens. |
| `GATE-SR22-04-05` | Free VRAM below `vram_headroom_reserve_bytes` triggers zero-error `OFFLOAD_FALLBACK_CPU_ONLY`; all uncalibrated thresholds carry `TO_VALIDATE` (`I-22`). |
| `GATE-SR22-04-06` | Bilingual EN/zh-CN mirrors and Stage-1 zero-collision checks pass 100% (`I-23`, `I-24`). |
