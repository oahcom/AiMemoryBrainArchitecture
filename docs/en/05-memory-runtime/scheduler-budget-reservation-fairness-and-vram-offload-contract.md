---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
    source: "05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md"
---

- Source: [05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md](../../../05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md)
- Source revision: bfc65e77da08264d541237110189c4c052b65a4f

# Scheduler Pre-Fan-Out Budget Reservation, DRR Fairness, Safe Coalescing & 12–16 GB VRAM Offload Contract (SR17-05)

## 1. Scope, Invariants & Non-Overlap
- **Scope**: Defines the normative scheduler contract for pre-fan-out budget reservation, atomic lease lifecycle, Deficit Round Robin (DRR) per-principal fairness, ACL/epoch-safe Singleflight coalescing, and 12–16 GB local VRAM offload with zero-blocking CPU fallback (`#3414` / `SR17-05`).
- **Owners**: Owner F (primary), Owner H (canonical cancellation and overload error codes), and Owner I (per-principal quota identity and safe coalescing key).
- **Invariants**: Enforces `I-13` (Scope/ACL isolation via strong `CoalescingKey`), `I-16` (at-most-once idempotent cancellation and lease return), `I-20` (Forget overrides derived/in-flight representations via `forget_fence_seq`), `I-22` (reproducible performance/envelope claims), and `I-23`/`I-24` (bilingual parity).
- **Non-Overlap & Stage-2 Deferral**: Orthogonal to `SR15-04` (`#3338`, consumes only its thermal state signal) and `SR15-05` (`#3339`). Back-pointer integration into `05-memory-runtime/runtime-scheduling.md` is deferred to Stage 2 after in-flight PRs merge.

## 2. PreFanOutBudgetReservation & SchedulerLease (Reserve Before Fan-Out)
- **Guaranteed Reservation Pools**: Every multi-branch recall or compilation task MUST acquire a reservation before spawning branches:
  - `P0` (interactive critical): `25%` dedicated floor, `100%` peak burst.
  - `P1` (standard interactive): `40%` dedicated floor, `75%` peak burst.
  - `P2` (background / batch): `20%` dedicated floor, `50%` peak burst.
  - `P3` (maintenance / indexing): `15%` dedicated floor, idle borrow up to `40%`, MUST yield within `10 ms` upon `P0`/`P1` arrival.
- **Required Reservation Fields**: `fanout_branch_count`, `requested_ram_bytes`, `requested_graph_nodes` (`P1 <= 2048`, `P2 <= 8192`), `requested_graph_hops` (`P1 <= 2`, `P2 <= 3`), `requested_vram_bytes`, and `deadline_mono_ns`.
- **Atomic `SchedulerLease` FSM (`I-16`)**: Transitions strictly `ACTIVE -> COMMITTED | CANCELLED | TIMED_OUT_RECLAIMED`. Lease return MUST be at-most-once (idempotent CAS guard preventing double-free). A scheduler watchdog MUST hard-reclaim hung subtasks past `deadline_mono_ns`.
- **Canonical Error Codes (closing `OPEN: H`)**:
  - `ERR_CANCEL_CLIENT_ABORTED`
  - `ERR_CANCEL_DEADLINE_EXCEEDED`
  - `ERR_CANCEL_PREEMPTED_BY_HIGHER_CLASS`
  - `ERR_CANCEL_EPOCH_FENCE_INVALIDATED`
  - `ERR_SCHED_SHED_OVERLOAD`

## 3. PrincipalFairnessAndSafeCoalescingContract (DRR & Singleflight)
- **Per-Principal DRR Fairness (closing `OPEN: I`)**:
  - `PrincipalQuotaId = (tenant_id, principal_id, session_isolation_key, weight_class)`.
  - `base_quantum_units = 64 >= max_single_request_cost` to guarantee $O(1)$ dequeue and bounded throughput skew; `max_deficit_carryover = 128`; non-idle single-principal concurrency cap `<= 35%`.
- **64-Shard Safe Coalescing (`I-13`, `I-20`)**:
  - `CoalescingKey = (canonical_query_digest, index_snapshot_epoch, tenant_id, principal_id, acl_policy_digest, permission_epoch, forget_fence_seq, execution_mode_tag)`.
  - Each coalesced execution holds an independent `DetachedCancelToken` and an atomic `active_waiter_count`. Cancelling one waiter decrements the count without aborting peers; the underlying task cancels ONLY when `active_waiter_count == 0` or a permission/forget fence advances.
  - **Priority Inheritance**: When a higher-priority waiter (e.g. `P1`) joins an in-flight lower-priority execution (e.g. `P2`), the underlying execution immediately inherits the higher priority class to prevent priority inversion.

## 4. LocalVramOffloadEnvelope (12–16 GB VRAM & Zero-Blocking CPU Fallback)
- **Allocator & OS Reserve Caps**: Enforce `arena_extend_strategy = kSameAsRequested`, `cudnn_max_workspace_cap_mb <= 128`, and OS/display reserve `>= 1.5–2.0 GiB`. On Apple Silicon unified memory, cap working set at `recommendedMaxWorkingSetSize * 0.85`.
- **Hysteresis Watermarks & Queue Bounds**:
  - Green `<= 70%`: normal dispatch; Yellow `70%–78%`: pause `P3` GPU dispatch; Red `>= 82%`: open GPU circuit breaker; Hysteresis recovery threshold: `68%`.
  - GPU queue bounds: `max_inflight_batches <= 2`, `max_queue_depth_p1 <= 4`, `p1_gpu_wait_timeout_ms = 18 ms`.
- **Zero-Blocking Deterministic CPU Fallback**: Lexical (BM25/FTS) and structured recall MUST run on an isolated CPU thread pool that NEVER shares locks with the GPU queue and NEVER synchronously blocks on CUDA/Metal streams. When the GPU circuit breaker is open or queue wait exceeds `18 ms`, return deterministic CPU recall results immediately with `degraded_reason=GPU_VRAM_OR_QUEUE_CIRCUIT_OPEN`.

## 5. Falsifiable Verification Gates (`GATE-SR-SCH-01..06`)
| Gate ID | Scenario | Pass Criterion |
| --- | --- | --- |
| `GATE-SR-SCH-01` | 5x concurrent multi-branch fan-out burst | Peak working set `<= 1.05x B_total`, `0` OOM, `leaked_leases == 0` within `1 s`. |
| `GATE-SR-SCH-02` | 10x noisy-neighbor `P2` flood vs 8 normal principals | Normal principals retain `>= 95%` fair quota, `P0`/`P1` reserved pool `100%` hit, P99 queue degradation `<= 15%`. |
| `GATE-SR-SCH-03` | Alternating `permission_epoch` and `forget_fence_seq` | `0` cross-permission coalescing reuse and `0` forgotten-memory leakage (`I-13`/`I-20`). |
| `GATE-SR-SCH-04` | 64 coalesced waiters; first cancels at `5 ms`; all-cancel & `P1`-joins-`P2` | Remaining 63 succeed `100%`; all-cancel stops task & returns lease `<= 10 ms`; `P1` join triggers immediate priority inheritance. |
| `GATE-SR-SCH-05` | Saturated GPU queue / `82%` VRAM redline | `P1` lexical/structured P99 latency increase `<= 10%`, GPU wait `<= 18 ms` circuit fallback, `0` CUDA/Metal OOM (`I-22`). |
| `GATE-SR-SCH-06` | Hung subtask watchdog reclamation & bilingual parity | Strict quota ledger conservation (`I-16`, zero double-free) and `100%` `docs/{en,zh-CN}/` parity (`I-23`/`I-24`). |
