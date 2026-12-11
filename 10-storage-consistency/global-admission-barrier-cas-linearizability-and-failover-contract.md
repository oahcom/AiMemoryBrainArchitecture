---
document_metadata:
  domain: "consistency-recovery"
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
        - "Issue #3473 (SR20-06): Global admission barrier linearizable read budgets, Forget-vs-Restore lock-free arbitration, 5-stage transition journal, and DEGRADED_FENCED recovery"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3473 (SR20-06); runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "Global admission barrier linearizability budgets, Forget-vs-Restore lock-free CAS arbitration, 5-stage barrier_transition_journal failover replay, and DEGRADED_FENCED auto-exit"
    canonical_scope_id: "consistency-recovery/global-admission-barrier-cas-linearizability-failover"
    canonical_scope_keywords:
      - "global-admission-barrier"
      - "linearizability-budget"
      - "forget-restore-arbitration"
      - "barrier-transition-journal"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md"
    zh-CN: "docs/zh-CN/10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md"
  steward: "Owner G (Primary: Storage / Consistency), Owner D (Memory Brain / ForgetFence), Owner I (Security / Governance), Owner A (Runtime Admission)"
---

# Global Admission Barrier CAS, Linearizability, and Failover Contract (`SR20-06`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3473` / `SR20-06`)
> **Authority & Boundaries**: Complements `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` (deferred Stage-2 back-link for zero file collision). Maintains strict orthogonality across three distinct epochs: `barrier_epoch` (this contract) ≠ `fencing_epoch` (`#3459`) ≠ `authoritative_forget_fence_generation` (`#3456`). Strictly binds to canonical invariants `I-13`, `I-16`, `I-20`, `I-22`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce new top-level invariants beyond `I-24`.

## 1. Linearizable Final-Boundary Check & `I-22` Latency Budgets

Authorizing `barrier_state == OPEN` at the final admission boundary MUST use a linearizable read; local caches or weak `serializable` reads MUST NOT authorize `OPEN` (`I-20`):
- **Phase 1 (`SqliteUnitOfWork`)**: Zero-RPC local linearizable transaction check; latency budget `P99 <= 0.80 ms`.
- **Phase 2+ Default (Batched Raft `ReadIndex`)**: Micro-batch window `<= 0.5 ms` with leader term no-op confirmation; latency budget `P99 <= 4.50 ms`.
- **Phase 2+ Optional (`LeaseRead` with Bounded Clock)**: Latency budget `P99 <= 2.00 ms`. If observed peer clock skew exceeds `80% * max_clock_offset`, the leader MUST immediately revoke the lease and transition admission to `DEGRADED_FENCED`.

## 2. Forget vs. Restore Lock-Free Arbitration (0 ms Ghost Window)

- **Pre-Commit Preemption**: If a Forget request arrives while Restore is in `PRE_COMMIT`, Forget atomically advances `barrier_epoch + 1` via CAS, preempting Restore into `PREEMPTED_BY_FORGET`.
- **Post-Commit Roll-Forward Handoff**: Once Restore crosses `COMMIT` (`COMMITTED_ROLLING_FORWARD`), it MUST NOT roll back. A concurrent Forget records `pending_forget_op_id` and sets `barrier_lift_inhibited = true` via CAS; Restore completes gate release, skips the `OPEN` lift, and hands off directly under `DENY` with a **0 ms ghost admission window** (`I-20`).

## 3. 5-Stage `barrier_transition_journal` & Failover Replay

Every barrier lift/handoff persists a durable 5-stage `barrier_transition_journal` (`I-16`):
1. `S0: SEALED_READY` -> `S1: RELEASING_GATES` (tracks 5-bit `released_mask`) -> `S2: ALL_GATES_RELEASED` -> `S3: BARRIER_LIFT_CAS` -> `S4: TERMINAL_COMPLETE | HANDOFF_TO_PENDING_FORGET`.
- **Idempotent Failover Replay**: Upon coordinator failover, recovery replays **only** the unreleased gates computed by `(~released_mask) & 0b11111`.
- **Diagnostic Codes**:
  - `BARRIER_GATE_RELEASE_TRANSIENT_TIMEOUT` (retryable under bounded backoff),
  - `BARRIER_GATE_RELEASE_STALLED_DOMAIN` (escalates stalled owner lane),
  - `BARRIER_WITNESS_SEAL_DIGEST_MISMATCH` (**permanent fail-closed lock** requiring dual Owner G + Owner I sign-off),
  - `BARRIER_CAS_LIFT_CONFLICT_INHIBITED` (triggers `HANDOFF_TO_PENDING_FORGET`).

## 4. `DEGRADED_FENCED` Transient Auto-Exit Policy

Auto-exit from `DEGRADED_FENCED` is permitted **only** for transient lease/quorum faults (NEVER for `BARRIER_WITNESS_SEAL_DIGEST_MISMATCH`) when all four predicates hold simultaneously:
1. `K = 3` consecutive 1 s linearizable probes succeed,
2. Observed peer clock skew `< 50% * max_clock_offset`,
3. Observed `barrier_epoch >= last_known_barrier_epoch`, and
4. Linearizable `barrier_state == OPEN`.

## 5. Falsifiable Acceptance Gates (`GATE-SR20-06-01`..`06`)

- `GATE-SR20-06-01`: Local cache / weak `serializable` reads never authorize `OPEN`; Phase-1 (`<= 0.80 ms`), Batched `ReadIndex` (`<= 4.50 ms`), and `LeaseRead` (`<= 2.00 ms`, skew `> 80% * max_clock_offset` -> `DEGRADED_FENCED`) pass `I-22`.
- `GATE-SR20-06-02`: Forget arriving during `PRE_COMMIT` preempts Restore (`PREEMPTED_BY_FORGET`); arriving post-`COMMIT` sets `barrier_lift_inhibited = true` and yields `HANDOFF_TO_PENDING_FORGET` with 0 ms ghost window.
- `GATE-SR20-06-03`: Coordinator crash in `S1` replays strictly `(~released_mask) & 0b11111` with zero duplicate side effects (`I-16`).
- `GATE-SR20-06-04`: `BARRIER_WITNESS_SEAL_DIGEST_MISMATCH` enforces permanent fail-closed lock immune to auto-exit until Owner G + Owner I sign-off.
- `GATE-SR20-06-05`: Transient `DEGRADED_FENCED` exits only after `K = 3` consecutive 1 s probes with skew `< 50% * max_clock_offset`, `barrier_epoch >= last_known_barrier_epoch`, and `OPEN`.
- `GATE-SR20-06-06`: Full EN/zh-CN mirror parity, zero new top-level invariants beyond `I-24`, and zero physical crate bindings pass `GOV-DOC-001` and `GOV-DOC-002`.
