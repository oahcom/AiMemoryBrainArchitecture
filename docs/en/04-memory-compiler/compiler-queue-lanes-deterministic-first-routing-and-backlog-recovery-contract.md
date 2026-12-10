---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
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
      last_verification_note: null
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
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-queue-lanes-deterministic-first-routing-and-backlog-recovery-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/compiler-queue-lanes-deterministic-first-routing-and-backlog-recovery-contract.md"
---

- Source: [04-memory-compiler/compiler-queue-lanes-deterministic-first-routing-and-backlog-recovery-contract.md](../../../04-memory-compiler/compiler-queue-lanes-deterministic-first-routing-and-backlog-recovery-contract.md)
- Source revision: 896b141d5504d58614d10c41be437bee642a62ae

# Memory Compiler Queue Lanes, Deterministic-First Tier Routing (12–16 GB VRAM) & Stage-Journal Backlog Recovery Contract (CM15-03)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3419` (`CM15-03`) defining three runtime contracts for `04-memory-compiler/compiler-overview.md`: 4-lane priority scheduling & backpressure, deterministic-first Tier 0 -> Tier 1a/1b routing under 12–16 GB VRAM budgets, and idempotent Stage Journal backlog recovery with dual-point compliance re-checks. Zero overlap with `CM13` (`#3342`) and `SR17` (`#3414`).
- **Owners**: Primary `Owner E` (Memory Compiler); co-sign `Owner D` (Governance, `ForgetFence` re-check) and `Owner A` (Runtime Architecture, 12–16 GB resource envelope).
- **Invariants**: Enforces `I-05`, `I-12`, `I-13`, `I-16`, `I-20`, `I-22`, and `I-23`/`I-24`. Stage-2 back-pointers into `04-memory-compiler/compiler-overview.md` are deferred until overlapping Open PRs merge.

## 2. `CompilerQueueLaneContract` (4 Lanes, Backpressure & Safe Coalescing)
- **Four Isolated Lanes & Quotas**:
  - `CRITICAL_OUTCOME`: guaranteed floor `>= 40%` (coalescing and silent drop are FORBIDDEN).
  - `INTERACTIVE_EVENT`: guaranteed floor `>= 35%` (coalescing is FORBIDDEN).
  - `BULK_IMPORT`: ceiling `<= 30%` (first to back off under overload).
  - `REPLACEABLE_TELEMETRY`: ceiling `<= 15%` (sole lane permitted to coalesce).
- **Pre- vs Post-`Accepted` Boundary**:
  - Before `Accepted`: full queues MUST return retryable rejection (`RETRYABLE_DEPENDENCY_UNAVAILABLE` + `retry_after_ms`); silent drop is FORBIDDEN.
  - After `Accepted`: durable non-drop commitment applies; overload MAY only transition work to `DEFERRED` persisted in the Stage Journal.
- **Unified Denominator, Idle Borrowing & Saturation**: Quotas share `effective_worker_slot_capacity` over sliding `scheduling_window_ms [TO_VALIDATE]` (`CRITICAL_OUTCOME` `40%` + `INTERACTIVE_EVENT` `35%` = `75%` guaranteed floor, leaving `25%` elastic headroom; `BULK_IMPORT <= 30%` and `REPLACEABLE_TELEMETRY <= 15%` are hard caps). Idle floor capacity MAY be borrowed by lower lanes via preemptible slots ONLY; under 4-lane saturation, pre-`Accepted` admissions MUST return `RETRYABLE_DEPENDENCY_UNAVAILABLE` + `retry_after_ms` and post-`Accepted` lower lanes MUST transition to `DEFERRED`.
- **Sole Legal Coalescing Rule (`I-05`)**: Permitted ONLY when `lane == REPLACEABLE_TELEMETRY && coalesceable == true && coalesce_key != null`, and the coalesced artifact MUST record all `superseded_event_ids[]`.

## 3. `DeterministicFirstModelRoutingContract` (Tier 0 -> Tier 1a/1b & 12–16 GB VRAM)
- **Tier 0 (Mandatory Zero-LLM Gate, `I-12`)**: Performs `DATA_ONLY` sanitization and deterministic rule/schema extraction, emitting `det_confidence in [0.0, 1.0]`. Escalation to Tier 1 is permitted ONLY when `det_confidence < tau_det [TO_VALIDATE]`.
- **Tier 1 Escalation & Local VRAM Envelope (`I-22`)**:
  - Tier 1a (lightweight 3B quantized, e.g., Q4_K_M ~2.60 GiB / Q6_K ~3.47 GiB) handles routine structured extraction; Tier 1b (8B Q4_K_M ~4.92 GiB) runs ONLY when `tier1a_confidence < tau_1a [TO_VALIDATE]`, `schema_validation_failed`, or `ambiguous_entity_conflict`.
  - **Hard VRAM Redline**: Always preserve `>= 2.0–2.5 GiB` headroom; enforce `vram_free_after_weights_and_headroom >= max_parallel_slots * per_slot_kv_cache_budget` with `max_parallel_slots <= 2` (12 GB VRAM) or `<= 4` (16 GB VRAM with KV-cache quantization). On memory/latency overload, NEVER hard-kill or silently drop—transition to `DEFERRED` in Stage Journal.

## 4. `StageJournalBacklogRecoveryContract` (Idempotent Replay & Dual-Point Re-Check)
- **Atomic Stage Journal, Canonical FSM Alignment & Fencing (`I-16`)**: Persists `{ work_item_id, stage_name, journal_state, attempt_no, lease_generation, input_digest, stage_output_ref, next_stage_intent, idempotency_key, forget_fence_generation, permission_epoch, deferred_reason }` where `durable stage result + next_stage_intent` MUST commit atomically. Aligned with `04-memory-compiler/compiler-state-and-producer-admission.md` (§2/§3 & Phase 3.5 §B–§C), Journal FSM is `QUEUED -> IN_PROGRESS -> STAGE_COMMITTED | DEFERRED` with canonical recovery/exit paths:
  - **`DEFERRED` Recovery Path**: `DEFERRED -> QUEUED -> IN_PROGRESS` (non-terminal; Owner D producer registration remains open). Resuming from `DEFERRED` MUST preserve `work_item_id`, allocate a fresh `AttemptId` (`attempt_no` incremented) and `LeaseId` (`lease_generation` incremented), and synchronously re-verify `ForgetFence` and `PermissionEpoch` before re-entering `IN_PROGRESS`.
  - **`DLQ_PARKED` & Authorized Replay**: Exceeding `max_retry_attempts [TO_VALIDATE]` MUST transition to non-terminal `DLQ_PARKED` (mapped to `DeadLettered` / `FAILED_PARKED`; D barrier stays open). Authorized replay transitions `DLQ_PARKED -> RETRY_QUEUED` (mapped to `Retry -> Queued`), preserving `work_item_id`, resolving the existing D registration receipt by `(ProducerWorkItemId, digest)`, minting a fresh `AttemptId` + `LeaseId`, and re-checking `ForgetFence` and `PermissionEpoch` prior to dispatch.
  - **`SUPPRESSED_QUARANTINED` & Owner D Terminal Acceptance**: `FORGET_FENCE_BLOCKED` and `STALE_PERMISSION_EPOCH` transition the record to `SUPPRESSED_QUARANTINED` (mapped to `Suppressed` / `SUPPRESSED_NO_PUBLICATION`), quarantining staged outputs as non-visible and disabling future publication. Closing the D barrier (`Terminal`) MUST submit durable no-future-publication evidence (`work_item_id`, registration receipt, `SUPPRESSED_NO_PUBLICATION`, `AttemptId`s, output inventory digest, observed fence/permission refs, evidence digest) and obtain Owner D terminal acceptance; E MUST NOT close a D barrier item from local journal state alone.
  - **Fencing & Idempotency**: Stale `lease_generation` writes MUST be rejected; same `idempotency_key` with differing `input_digest` MUST fail closed (`IDEMPOTENCY_CONFLICT`); lost Commit-success responses MUST replay committed `stage_output_ref` idempotently.
- **Mandatory Synchronous Dual-Point Re-Check & Precedence**: Both **before entering Tier 1 inference** and **before final Commit**, the compiler MUST synchronously bind and re-verify `forget_fence_generation` (Owner D, `I-20`) and `permission_epoch` (Owner I, `I-13`). Final Commit MUST atomically verify both generations remain unchanged; authority timeout or `UNKNOWN` MUST fail closed (`AUTHORITY_UNAVAILABLE_FAIL_CLOSED`, zero writes), with precedence `FORGET_FENCE_BLOCKED` > `STALE_PERMISSION_EPOCH` > `AUTHORITY_UNAVAILABLE_FAIL_CLOSED`.

## 5. Falsifiable Verification Gates (`GATE-CM-CMP-01..06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM-CMP-01` | 4-lane quotas & `Accepted` boundary | `CRITICAL_OUTCOME >= 40%`, `INTERACTIVE_EVENT >= 35%`, `BULK_IMPORT <= 30%`, `REPLACEABLE_TELEMETRY <= 15%`; pre-/post-`Accepted` semantics enforced. |
| `GATE-CM-CMP-02` | Coalescing guard (`I-05`) | Restricted strictly to `REPLACEABLE_TELEMETRY` with `coalesceable == true && coalesce_key != null` and `superseded_event_ids[]`. |
| `GATE-CM-CMP-03` | Tier 0 mandatory gate (`I-12`) | `DATA_ONLY` sanitization precedes all LLM calls; `det_confidence < tau_det` is sole Tier 1 trigger. |
| `GATE-CM-CMP-04` | 12–16 GB VRAM envelope (`I-22`) | `>= 2.0–2.5 GiB` headroom, `max_parallel_slots <= 2/4`, overload transitions to `DEFERRED` with hardware/quant baseline declared. |
| `GATE-CM-CMP-05` | Dual-point recovery & canonical FSM (`I-13`/`I-20`) | `DEFERRED -> QUEUED -> IN_PROGRESS`, `DLQ_PARKED -> RETRY_QUEUED`, and `SUPPRESSED_QUARANTINED` (Owner D terminal acceptance) enforce fresh Attempt/Lease + synchronous `ForgetFence`/`PermissionEpoch` checks. |
| `GATE-CM-CMP-06` | Bilingual parity (`I-23`/`I-24`) | `100%` semantic and identifier alignment across `docs/en/` and `docs/zh-CN/`. |
