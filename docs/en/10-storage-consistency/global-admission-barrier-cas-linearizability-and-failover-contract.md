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
        - "Issue #3473 (SR20-06): English mirror of global admission barrier CAS, linearizability, and failover contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3473 (SR20-06); runtime verification remains OPEN/Unverified."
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
    source: "10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md"
  steward: "Owner G (Primary: Storage / Consistency), Owner D (Memory Brain / ForgetFence), Owner I (Security / Governance), Owner A (Runtime Admission)"
---

# Global Admission Barrier CAS, Linearizability, and Failover Contract (`SR20-06`)

- Source: [Canonical root contract](../../../10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md)
- Source revision: c66df8cd756a0c61484fe274d294b8abce6170e9
- Chinese counterpart: [全局准入屏障 CAS、线性一致性与故障切换契约](../../zh-CN/10-storage-consistency/global-admission-barrier-cas-linearizability-and-failover-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3473` / `SR20-06`; binds to `I-13`, `I-16`, `I-20`, `I-22`, `GOV-DOC-001`/`002`; does not introduce new top-level invariants beyond `I-24`; `barrier_epoch` ≠ `fencing_epoch` ≠ `authoritative_forget_fence_generation`).

## 1. Linearizability Budgets & Forget-vs-Restore Arbitration

- Authorizing `OPEN` MUST use linearizable reads; local caches and weak `serializable` reads MUST NOT authorize `OPEN`. Latency budgets (`I-22`): Phase 1 `SqliteUnitOfWork` (`P99 <= 0.80 ms`), Phase 2+ batched Raft `ReadIndex` (`<= 0.5 ms` batch, `P99 <= 4.50 ms`), optional `LeaseRead` (`P99 <= 2.00 ms`, skew `> 80% * max_clock_offset` MUST immediately revoke the lease -> `DEGRADED_FENCED`).
- Forget preempts `PRE_COMMIT` Restore via `barrier_epoch + 1` (`PREEMPTED_BY_FORGET`); post-`COMMIT` Restore (`COMMITTED_ROLLING_FORWARD`) MUST NOT roll back—Forget sets `pending_forget_op_id` + `barrier_lift_inhibited = true` so Restore skips `OPEN` and hands off under `DENY` (0 ms ghost window).

## 2. 5-Stage `barrier_transition_journal` & `DEGRADED_FENCED` Auto-Exit

- Journal stages: `S0: SEALED_READY -> S1: RELEASING_GATES (released_mask) -> S2: ALL_GATES_RELEASED -> S3: BARRIER_LIFT_CAS -> S4: TERMINAL_COMPLETE / HANDOFF_TO_PENDING_FORGET`; failover replays only `(~released_mask) & 0b11111`.
- Diagnostic codes: `BARRIER_GATE_RELEASE_TRANSIENT_TIMEOUT`, `BARRIER_GATE_RELEASE_STALLED_DOMAIN`, `BARRIER_WITNESS_SEAL_DIGEST_MISMATCH` (permanent lock needing Owner G + I sign-off), `BARRIER_CAS_LIFT_CONFLICT_INHIBITED`.
- Transient `DEGRADED_FENCED` auto-exits only after `K = 3` consecutive 1 s linearizable probes, skew `< 50% * max_clock_offset`, `barrier_epoch >= last_known_barrier_epoch`, and `barrier_state == OPEN`.

## 3. Falsifiable Acceptance Gates (`GATE-SR20-06-01`..`06`)

- `GATE-SR20-06-01..06` verify: linearizability budgets & skew revocation, Forget-vs-Restore preemption/0 ms handoff, `(~released_mask) & 0b11111` failover replay, permanent digest-mismatch lock, `K = 3` transient auto-exit, and `GOV-DOC-001`/`002` parity.
