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
- Source revision: 9c27d7e17b6360d415422d2a4540de7f2ee0f3ce

# Memory Compiler Queue Lanes, Deterministic-First Tier Routing (12–16 GB VRAM) & Stage-Journal Backlog Recovery Contract (CM15-03)

## 1. Scope, Owners, Invariants & Non-Overlap
- **Scope**: Closes `#3419` (`CM15-03`) defining three runtime contracts for `04-memory-compiler/compiler-overview.md`: 4-lane priority scheduling & backpressure, deterministic-first Tier 0 -> Tier 1a/1b routing under 12–16 GB VRAM budgets, and idempotent Stage Journal backlog recovery with dual-point compliance re-checks. Zero overlap with `CM13` (`#3342`) and `SR17` (`#3414`).
- **Owners**: Primary `Owner E` (Memory Compiler); co-sign `Owner D` (Governance, `ForgetFence` re-check) and `Owner A` (Runtime Architecture, 12–16 GB resource envelope).
- **Invariants**: Enforces `I-05`, `I-12`, `I-13`, `I-16`, `I-20`, `I-22`, and `I-23`/`I-24`. Stage-2 back-pointers into `04-memory-compiler/compiler-overview.md` are deferred until overlapping Open PRs merge.

## 2. `CompilerQueueLaneContract` (4 Lanes, Backpressure & Safe Coalescing)
- **Four Isolated Lanes & Quotas**:
  - `CRITICAL_OUTCOME`: guaranteed floor `>= 40%` (coalescing and silent drop FORBIDDEN).
  - `INTERACTIVE_EVENT`: guaranteed floor `>= 35%` (coalescing FORBIDDEN).
  - `BULK_IMPORT`: ceiling `<= 30%` (first to back off under overload).
  - `REPLACEABLE_TELEMETRY`: ceiling `<= 15%` (sole lane permitted to coalesce).
- **Pre- vs Post-`Accepted` Boundary**:
  - Before `Accepted`: full queues MUST return retryable rejection (`RETRYABLE_DEPENDENCY_UNAVAILABLE` + `retry_after_ms`); silent drop is FORBIDDEN.
  - After `Accepted`: durable non-drop commitment applies; overload MAY only transition work to `DEFERRED` persisted in the Stage Journal.
- **Sole Legal Coalescing Rule (`I-05`)**: Permitted ONLY when `lane == REPLACEABLE_TELEMETRY && coalesceable == true && coalesce_key != null`, and the coalesced artifact MUST record all `superseded_event_ids[]`.

## 3. `DeterministicFirstModelRoutingContract` (Tier 0 -> Tier 1a/1b & 12–16 GB VRAM)
- **Tier 0 (Mandatory Zero-LLM Gate, `I-12`)**: Performs `DATA_ONLY` sanitization and deterministic rule/schema extraction, emitting `det_confidence`. Escalation to Tier 1 is permitted ONLY when `det_confidence < tau_det`.
- **Tier 1 Escalation & Local VRAM Envelope (`I-22`)**:
  - Tier 1a (lightweight 3B quantized, e.g., Q4_K_M ~2.60 GiB / Q6_K ~3.47 GiB) handles routine structured extraction; Tier 1b (8B Q4_K_M ~4.92 GiB) runs ONLY when Tier 1a confidence is insufficient or complex disambiguation is required.
  - **Hard VRAM Redline**: Always preserve `>= 2.0–2.5 GiB` headroom; enforce `max_parallel_slots <= 2` (12 GB VRAM) or `<= 4` (16 GB VRAM with KV-cache quantization). On memory/latency overload, NEVER hard-kill or silently drop—transition to `DEFERRED` in Stage Journal.

## 4. `StageJournalBacklogRecoveryContract` (Idempotent Replay & Dual-Point Re-Check)
- Persists per-stage records `{ work_item_id, stage_name, input_digest, stage_output_ref, idempotency_key, deferred_reason }` enabling idempotent resume from the last confirmed stage (`I-16`).
- **Mandatory Synchronous Dual-Point Re-Check**: Both **before entering Tier 1 inference** and **before final Commit**, the compiler MUST synchronously re-verify Owner D `ForgetFence` (`I-20`) and Owner I `PermissionEpoch` (`I-13`). Any failure immediately aborts to `FORGET_FENCE_BLOCKED` or `STALE_PERMISSION_EPOCH` with zero residual writes.

## 5. Falsifiable Verification Gates (`GATE-CM-CMP-01..06`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM-CMP-01` | 4-lane quotas & `Accepted` boundary | `CRITICAL_OUTCOME >= 40%`, `INTERACTIVE_EVENT >= 35%`, `BULK_IMPORT <= 30%`, `REPLACEABLE_TELEMETRY <= 15%`; pre-/post-`Accepted` semantics enforced. |
| `GATE-CM-CMP-02` | Coalescing guard (`I-05`) | Restricted strictly to `REPLACEABLE_TELEMETRY` with `coalesceable == true && coalesce_key != null` and `superseded_event_ids[]`. |
| `GATE-CM-CMP-03` | Tier 0 mandatory gate (`I-12`) | `DATA_ONLY` sanitization precedes all LLM calls; `det_confidence < tau_det` is sole Tier 1 trigger. |
| `GATE-CM-CMP-04` | 12–16 GB VRAM envelope (`I-22`) | `>= 2.0–2.5 GiB` headroom, `max_parallel_slots <= 2/4`, overload transitions to `DEFERRED` with hardware/quant baseline declared. |
| `GATE-CM-CMP-05` | Dual-point recovery re-check (`I-13`/`I-20`) | Synchronous `ForgetFence` and `PermissionEpoch` checks enforced before Tier 1 and before Commit. |
| `GATE-CM-CMP-06` | Bilingual parity (`I-23`/`I-24`) | `100%` semantic and identifier alignment across `docs/en/` and `docs/zh-CN/`. |
