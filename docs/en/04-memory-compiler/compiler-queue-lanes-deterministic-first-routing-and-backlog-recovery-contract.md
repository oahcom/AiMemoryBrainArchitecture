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
- Source revision: 5bcd055319c13bc961ebd0ef937cecf435ed6f56

# Memory Compiler Queue Lanes, Deterministic-First Tier Routing (12–16 GB VRAM) & Stage-Journal Backlog Recovery Contract (CM15-03)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3419` (`CM15-03`) defining three runtime contracts for `04-memory-compiler/compiler-overview.md`: 4-lane priority scheduling & backpressure, deterministic-first Tier 0 -> Tier 1a/1b routing under 12–16 GB VRAM budgets, and idempotent Stage Journal backlog recovery with dual-point compliance re-checks. Zero overlap with `CM13` (`#3342`) and `SR17` (`#3414`).
- **Owners**: Primary `Owner E` (Memory Compiler); co-sign `Owner D` (Governance, `ForgetFence` re-check) and `Owner A` (Runtime Architecture, 12–16 GB resource envelope).
- **Invariants**: Enforces `I-05`, `I-12`, `I-13`, `I-16`, `I-20`, `I-22`, and `I-23`/`I-24`. Stage-2 back-pointers into `04-memory-compiler/compiler-overview.md` are deferred until overlapping Open PRs merge.

## 2. `CompilerQueueLaneContract` (4 Lanes, Backpressure & Safe Coalescing)
- **Four Isolated Lanes & Non-Contradictory Quotas**:
  - `CRITICAL_OUTCOME`: guaranteed floor `>= 40%` (coalescing and silent drop are FORBIDDEN).
  - `INTERACTIVE_EVENT`: guaranteed floor `>= 35%` (coalescing is FORBIDDEN).
  - `BULK_IMPORT`: saturated non-preemptible cap `<= 15%` (idle-borrowing burst ceiling `<= 30%`; first to back off under overload).
  - `REPLACEABLE_TELEMETRY`: saturated non-preemptible cap `<= 10%` (idle-borrowing burst ceiling `<= 15%`; sole lane permitted to coalesce).
- **Pre- vs Post-`Accepted` Boundary**:
  - Before `Accepted`: full queues MUST return retryable rejection (`RETRYABLE_DEPENDENCY_UNAVAILABLE` + `retry_after_ms`); silent drop is FORBIDDEN.
  - After `Accepted`: durable non-drop commitment applies; overload MAY only transition work to `DEFERRED` persisted in the Stage Journal.
- **Unified Denominator, Idle Borrowing & Saturation**: Quotas share `effective_worker_slot_capacity` over sliding `scheduling_window_ms = 5000` (valid range `[1000, 30000]`). `CRITICAL_OUTCOME` (`40%`) + `INTERACTIVE_EVENT` (`35%`) = `75%` guaranteed floor, leaving `25%` unreserved base capacity (`15% + 10% = 25%` under saturated high-lane demand), subject to the hard joint invariant `sum(active_lane_allocations) <= 100%`. Idle floor capacity MAY be borrowed by lower lanes via preemptible slots ONLY (up to their `30%`/`15%` burst ceilings); under 4-lane saturation, pre-`Accepted` admissions MUST return `RETRYABLE_DEPENDENCY_UNAVAILABLE` + `retry_after_ms` and post-`Accepted` lower lanes MUST transition to `DEFERRED`.
- **Sole Legal Coalescing Rule (`I-05`)**: Permitted ONLY when `lane == REPLACEABLE_TELEMETRY && coalesceable == true && coalesce_key != null`, and the coalesced artifact MUST record all `superseded_event_ids[]`.

## 3. `DeterministicFirstModelRoutingContract` (Tier 0 -> Tier 1a/1b & 12–16 GB VRAM)
- **Tier 0 (Mandatory Zero-LLM Gate, `I-12`)**: Performs `DATA_ONLY` sanitization and deterministic rule/schema extraction, emitting `det_confidence in [0.0, 1.0]`. Escalation to Tier 1 is permitted ONLY when `det_confidence < tau_det` with `tau_det = 0.85` (valid range `[0.70, 0.95]`).
- **Tier 1 Escalation, KV-Cache Baseline & Missing-Config Fail-Closed (`I-22`)**:
  - Tier 1a (`3B` `Q4_K_M` ~`2.60 GiB` weights, `per_slot_kv_cache_budget = 0.50 GiB` at `4096` context) handles routine structured extraction; Tier 1b (`8B` `Q4_K_M` ~`4.92 GiB` weights, `per_slot_kv_cache_budget = 0.80 GiB` at `4096` context) runs ONLY when `tier1a_confidence < tau_1a` with `tau_1a = 0.78` (valid range `[0.65, 0.90]`), `schema_validation_failed`, or `ambiguous_entity_conflict`.
  - **Hard VRAM Redline & Fail-Closed Config Guard**: Always preserve `reserved_headroom >= 2.0 GiB` (12 GB VRAM) or `>= 2.5 GiB` (16 GB VRAM with `Q8_0` KV-cache quantization); enforce `vram_free_after_weights_and_headroom >= max_parallel_slots * per_slot_kv_cache_budget` with `max_parallel_slots <= 2` (12 GB VRAM) or `<= 4` (16 GB VRAM). On memory/latency overload, NEVER hard-kill or silently drop—transition to `DEFERRED` in Stage Journal. If any of `scheduling_window_ms`, `tau_det`, `tau_1a`, `max_retry_attempts`, or `per_slot_kv_cache_budget` is missing, `null`, `NaN`, or out of range, the compiler MUST fail closed (`ERR_COMPILER_CONFIG_INVALID_FAIL_CLOSED`), refusing Tier 1 dispatch and new `Accepted` admissions with `0` silent fallback.

## 4. `StageJournalBacklogRecoveryContract` (Idempotent Replay & Dual-Point Re-Check)
- **Atomic Stage Journal, Complete 7-State FSM & Fencing (`I-16`)**: Persists `{ work_item_id, stage_name, journal_state, attempt_no, lease_generation, input_digest, stage_output_ref, next_stage_intent, idempotency_key, forget_fence_generation, permission_epoch, deferred_reason }` where `durable stage result + next_stage_intent` MUST commit atomically. Aligned with `04-memory-compiler/compiler-state-and-producer-admission.md` (§2/§3 & Phase 3.5 §B–§C), the complete FSM defines 5 non-terminal states (`QUEUED`, `IN_PROGRESS`, `DEFERRED`, `RETRY_QUEUED`, `DLQ_PARKED`) and 2 terminal states (`STAGE_COMMITTED`, `SUPPRESSED_QUARANTINED`), with legal transitions `QUEUED -> IN_PROGRESS`, `IN_PROGRESS -> STAGE_COMMITTED | DEFERRED | RETRY_QUEUED | DLQ_PARKED | SUPPRESSED_QUARANTINED`, `DEFERRED -> QUEUED`, `DLQ_PARKED -> RETRY_QUEUED`, and `RETRY_QUEUED -> IN_PROGRESS`:
  - **`DEFERRED` & `RETRY_QUEUED` Recovery Paths**: `DEFERRED -> QUEUED -> IN_PROGRESS` and `IN_PROGRESS -> RETRY_QUEUED -> IN_PROGRESS` (when `attempt_no < max_retry_attempts = 3`, valid range `[1, 5]`; non-terminal, Owner D producer registration stays open) MUST preserve `work_item_id`, allocate a fresh `AttemptId` (`attempt_no` incremented) and `LeaseId` (`lease_generation` incremented), atomically roll back partial outputs, and synchronously re-verify `ForgetFence` and `PermissionEpoch` before entering `IN_PROGRESS`.
  - **`DLQ_PARKED` & Authorized Replay**: Reaching `attempt_no >= max_retry_attempts` (`3`) or non-retryable execution failure MUST transition to non-terminal `DLQ_PARKED` (mapped to `DeadLettered` / `FAILED_PARKED`; D barrier stays open). Authorized replay transitions `DLQ_PARKED -> RETRY_QUEUED` (mapped to `Retry -> Queued`), preserving `work_item_id`, resolving the existing D registration receipt by `(ProducerWorkItemId, digest)`, minting a fresh `AttemptId` + `LeaseId`, and re-checking `ForgetFence` and `PermissionEpoch` prior to dispatch.
  - **`SUPPRESSED_QUARANTINED` & Owner D Terminal Acceptance**: `FORGET_FENCE_BLOCKED` and `STALE_PERMISSION_EPOCH` transition the record to terminal `SUPPRESSED_QUARANTINED` (mapped to `Suppressed` / `SUPPRESSED_NO_PUBLICATION`), quarantining staged outputs as non-visible and disabling future publication. Closing the D barrier (`Terminal`) MUST submit durable no-future-publication evidence (`work_item_id`, registration receipt, `SUPPRESSED_NO_PUBLICATION`, `AttemptId`s, output inventory digest, observed fence/permission refs, evidence digest) and obtain Owner D terminal acceptance; E MUST NOT close a D barrier item from local journal state alone.
  - **Terminal Immutability, Rollback & Idempotency**: Any transition out of `STAGE_COMMITTED` or `SUPPRESSED_QUARANTINED` (or bypassing `ForgetFence`/`PermissionEpoch` re-check) is FORBIDDEN (`ERR_STAGE_JOURNAL_ILLEGAL_TRANSITION`). Every failed/deferred/suppressed transition MUST atomically roll back partial writes (`0` uncommitted `stage_output_ref`, `0` `next_stage_intent` advance); stale `lease_generation` writes MUST be rejected; same `idempotency_key` with differing `input_digest` MUST fail closed (`IDEMPOTENCY_CONFLICT`); duplicate `(work_item_id, stage_name, idempotency_key)` with matching `input_digest` when `STAGE_COMMITTED` MUST replay committed `stage_output_ref` idempotently.
- **Mandatory Synchronous Dual-Point Re-Check & Precedence**: Both **before entering Tier 1 inference** and **before final Commit**, the compiler MUST synchronously bind and re-verify `forget_fence_generation` (Owner D, `I-20`) and `permission_epoch` (Owner I, `I-13`). Final Commit MUST atomically verify both generations remain unchanged; authority timeout or `UNKNOWN` MUST fail closed (`AUTHORITY_UNAVAILABLE_FAIL_CLOSED`, zero writes), with precedence `FORGET_FENCE_BLOCKED` > `STALE_PERMISSION_EPOCH` > `AUTHORITY_UNAVAILABLE_FAIL_CLOSED`.

## 5. Falsifiable Verification Gates (`GATE-CM-CMP-01..06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM-CMP-01` | 4-lane quotas & `Accepted` boundary | `CRITICAL_OUTCOME >= 40%`, `INTERACTIVE_EVENT >= 35%`, `BULK_IMPORT <= 15%` (`30%` burst), `REPLACEABLE_TELEMETRY <= 10%` (`15%` burst), `sum(allocations) <= 100%` over `scheduling_window_ms = 5000`; pre-/post-`Accepted` semantics enforced. |
| `GATE-CM-CMP-02` | Coalescing guard (`I-05`) | Restricted strictly to `REPLACEABLE_TELEMETRY` with `coalesceable == true && coalesce_key != null` and `superseded_event_ids[]`. |
| `GATE-CM-CMP-03` | Tier 0 gate & config guard (`I-12`) | `DATA_ONLY` sanitization precedes all LLM calls; `tau_det = 0.85` / `tau_1a = 0.78`; invalid/missing config triggers `ERR_COMPILER_CONFIG_INVALID_FAIL_CLOSED`. |
| `GATE-CM-CMP-04` | 12–16 GB VRAM envelope (`I-22`) | `>= 2.0/2.5 GiB` headroom, `per_slot_kv_cache_budget` (`0.50`/`0.80 GiB`), `max_parallel_slots <= 2/4`, overload transitions to `DEFERRED`. |
| `GATE-CM-CMP-05` | Complete 7-state FSM & dual-point recovery (`I-13`/`I-20`) | Enforces 7-state FSM, `max_retry_attempts = 3`, `ERR_STAGE_JOURNAL_ILLEGAL_TRANSITION`, atomic rollback, fresh Attempt/Lease, and synchronous `ForgetFence`/`PermissionEpoch` checks. |
| `GATE-CM-CMP-06` | Bilingual parity (`I-23`/`I-24`) | `100%` semantic and identifier alignment across `docs/en/` and `docs/zh-CN/`. |
