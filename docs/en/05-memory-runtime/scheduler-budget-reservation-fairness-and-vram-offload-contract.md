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
      last_verification_note: "Draft/Candidate normative architecture contract for Issue #3414 (SR17-05); runtime implementation and chaos gate execution have not been demonstrated."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Scheduler pre-fan-out budget reservation, DRR fairness, safe coalescing, and 12-16 GB VRAM zero-block CPU fallback contract (Issue #3414 / SR17-05)"
    canonical_scope_id: "memory-runtime/scheduler-budget-reservation-fairness-vram-offload"
    canonical_scope_keywords:
      - scheduler-budget-reservation
      - drr-fairness
      - safe-coalescing
      - vram-offload
      - sr17-05
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md"
---

# Scheduler Pre-Fan-Out Budget Reservation, DRR Fairness, Safe Coalescing, and 12–16 GB VRAM Zero-Block CPU Fallback Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture target for Issue #3414 / `SR17-05`; not final SSOT until merged and Owner-approved)
- Source: [Normative source specification](../../../05-memory-runtime/scheduler-budget-reservation-fairness-and-vram-offload-contract.md)
- Source revision: 1b9ef7ddec77db505094ee8e6b63fab53c761ee7
- Scope: Stage 1 zero-collision normative contract and falsifiable gates (`GATE-SR-SCH-01..06`) for `05-memory-runtime`; Stage 2 cross-reference update to `05-memory-runtime/runtime-scheduling.md` (§11–§22) deferred until open PRs merge. Zero `crates/**`, CI, `INDEX.md`, or new invariant changes beyond `I-01..I-24`.

## 1. Authority Boundaries, Invariants, and Orthogonality

1. **Invariants & Owners**: Upholds `I-13` (Scope/permission isolation via `CoalescingKey`), `I-16` (idempotent single-release `SchedulerLease` FSM), `I-20` (Forget covers derived in-flight work via Owner D `ForgetFenceGeneration` / `ForgetFenceCursor`), `I-22` (reproducible 12–16 GB VRAM/unified-memory envelopes), and `I-23`/`I-24` (bilingual parity; strictly within `I-01..I-24`). Primary Owner: **Owner F** (runtime scheduling & GPU offload); Co-Owners: **Owner H** (cancellation/overload error codes) and **Owner I** (per-principal quota identity & safe coalescing key).
2. **Typed Authority & Orthogonality**: Runtime (F) consumes D `ForgetFence` and I `PermissionEpoch` and MUST NOT mint, lower, or bypass either authority. Consumes `SR15-04` (`#3338`) thermal/power signals read-only with zero overlap against `SR15-04` or `SR15-05` (`#3339`). Concrete runtime data structures, executors, and thread-pool implementations remain implementation-defined.

## 2. `PreFanOutBudgetReservation` and `SchedulerLease` (Reserve-Before-Fan-Out)

1. **Atomic Pre-Fan-Out Reservation**: To eliminate $N \times K \times W$ Check-Then-Act OOM avalanches, every multi-branch fan-out request MUST acquire an atomic `PreFanOutBudgetReservation` and receive an `ACTIVE` `SchedulerLease` before spawning any child branch.
2. **P0–P3 Guaranteed Reservation Pools**: `P0` reserves 25% exclusive floor (burst 100%); `P1` reserves 40% exclusive floor (burst 75%); `P2` reserves 20% floor (burst 50%); `P3` reserves 15% floor (idle borrow up to 40%), and `P3` idle-borrowed capacity MUST yield within `10 ms` upon `P0`/`P1` arrival.
3. **Reservation Fields**: `PreFanOutBudgetReservation` declares `fanout_branch_count`, `requested_ram_bytes`, `requested_graph_nodes` (`P1 <= 2048`, `P2 <= 8192`), `requested_graph_hops` (`P1 <= 2`, `P2 <= 3`), `requested_vram_bytes`, and `deadline_mono_ns`.
4. **Lease FSM & Canonical Error Codes (`OPEN: H`)**: Each `SchedulerLease` MUST follow the atomic state machine `ACTIVE -> COMMITTED | CANCELLED | TIMED_OUT_RECLAIMED` and release reserved budget at most once (`I-16`). Expired leases MUST be hard-reclaimed by the watchdog emitting canonical codes: `ERR_CANCEL_CLIENT_ABORTED`, `ERR_CANCEL_DEADLINE_EXCEEDED`, `ERR_CANCEL_PREEMPTED_BY_HIGHER_CLASS`, `ERR_CANCEL_EPOCH_FENCE_INVALIDATED`, or `ERR_SCHED_SHED_OVERLOAD`.
5. **Fail-Closed Negative Assertion**: Any fan-out without an `ACTIVE` lease, over-limit request, or duplicate release MUST fail closed, and duplicate release MUST NOT inflate pool capacity.

## 3. `PrincipalFairnessAndSafeCoalescingContract` (DRR & 64-Shard Safe Singleflight)

1. **DRR Fair Queuing (`OPEN: I`)**: Fair queuing MUST schedule by `PrincipalQuotaId = (tenant_id, principal_id, session_isolation_key, weight_class)` with `base_quantum_units = 64 >= max_single_request_cost` ($O(1)$ dequeue, bounded throughput skew), `max_deficit_carryover = 128`, and a non-idle single-principal concurrency cap `<= 35%`.
2. **64-Shard Safe Coalescing (`I-13` / `I-20`)**: The 64-shard coalescer MUST key strictly on `CoalescingKey = (canonical_query_digest, index_snapshot_epoch, tenant_id, principal_id, session_isolation_key, ScopeRef, Environment, acl_policy_digest, permission_epoch, forget_fence_generation: ForgetFenceGeneration, forget_fence_cursor: ForgetFenceCursor, execution_mode_tag)` (Owner D issues `ForgetFenceGeneration` / `ForgetFenceCursor`; Owner I issues `PermissionEpoch`) and MUST NOT share in-flight work across differing security or fence fields.
3. **Detached Cancellation & Priority Inheritance**: Shared in-flight work MUST bind to an independent `DetachedCancelToken` and atomic `active_waiter_count` (never the first waiter context); underlying execution MAY cancel only when `active_waiter_count == 0` or when `permission_epoch` or Owner D `ForgetFenceGeneration` / `ForgetFenceCursor` advances (`ERR_CANCEL_EPOCH_FENCE_INVALIDATED`). When a higher-priority waiter attaches to a lower-priority in-flight task, the shared task MUST inherit the higher priority class to prevent priority inversion.

## 4. `LocalVramOffloadEnvelope` (12–16 GB VRAM & Zero-Block CPU Fallback)

1. **Bounded VRAM Allocation**: Local GPU offload on 12–16 GB discrete GPUs (e.g., RTX 4060 Ti 16 GB, 288 GB/s) and 16 GB Apple unified memory (~75%–78% wired cap, ~11.5–12 GiB) MUST enforce `arena_extend_strategy = kSameAsRequested`, `cudnn_max_workspace_cap_mb <= 128`, and OS/display headroom `>= 1.5–2.0 GiB` (Apple Silicon additionally capped at `recommendedMaxWorkingSetSize * 0.85`), and MUST NOT use `kNextPowerOfTwo`, unbounded `gpu_mem_limit = SIZE_MAX`, or `cudnn_conv_use_max_workspace=1`.
2. **Watermark Hysteresis & Queue Caps**: Watermark hysteresis MUST enforce Green `<= 70%` (normal), Yellow `70%–78%` (pause `P3`), Red `>= 82%` (open GPU circuit breaker), and hysteresis recovery at `68%`, with `max_inflight_batches <= 2`, `max_queue_depth_p1 <= 4`, and `p1_gpu_wait_timeout_ms = 18 ms`.
3. **Zero-Block Deterministic CPU Fallback**: Lexical (BM25/FTS) and structured recall MUST execute on an isolated CPU thread pool and MUST NOT share locks with the GPU queue or synchronously block on CUDA/Metal streams. When the GPU circuit breaker is open or `P1` GPU wait exceeds `18 ms`, the scheduler MUST immediately return deterministic CPU recall results tagged `degraded_reason=GPU_VRAM_OR_QUEUE_CIRCUIT_OPEN`.

## 5. Falsifiable Stress and Chaos Gates (`GATE-SR-SCH-01..06`, `SPECIFIED / NOT RUN`)

Before promotion from `Candidate`, all six falsifiable stress and chaos gates MUST pass under declared hardware and workload envelopes (`I-22`):

| Gate | Adversarial Condition | Falsifiable Pass Criterion |
| --- | --- | --- |
| `GATE-SR-SCH-01` | $5\times$ capacity concurrent multi-branch fan-out | Peak working set `<= 1.05x B_total`; `0` OOM; `leaked_leases == 0` within `1 s` |
| `GATE-SR-SCH-02` | Malicious principal $10\times$ `P2` flood vs 8 normal principals | Normal principals `>= 95%` fair quota; `P0`/`P1` floor 100% hit; P99 queue degradation `<= 15%` |
| `GATE-SR-SCH-03` | Alternating `permission_epoch` and Owner D `ForgetFenceGeneration` / `ForgetFenceCursor` | `0` cross-permission reuses; `0` forgotten-memory leaks (`I-13`/`I-20`) |
| `GATE-SR-SCH-04` | 64 waiters, first cancels at `5 ms`; full-cancel & `P1` joining `P2` | Remaining 63 succeed 100%; full-cancel stops & releases `<= 10 ms`; `P1` elevates `P2` immediately |
| `GATE-SR-SCH-05` | Saturated GPU queue / `82%` VRAM redline | `P1` CPU lexical/structured P99 increase `<= 10%`; GPU wait `<= 18 ms` fallback; `0` CUDA/Metal OOM |
| `GATE-SR-SCH-06` | Hung child task watchdog reclaim & bilingual audit | Quota ledger strictly conserved (`I-16`, zero double-free); `docs/{en,zh-CN}/` 100% aligned (`I-23`/`I-24`) |

## 6. Primary References

- [Shreedhar & Varghese (1996) DRR](https://web.stanford.edu/class/ee384x/EE384X/papers/DRR.pdf); [Google SRE Ch.21](https://sre.google/sre-book/handling-overload/) / [Ch.22](https://sre.google/sre-book/addressing-cascading-failures/); [Envoy Adaptive Concurrency](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/adaptive_concurrency_filter).
- [Go `singleflight`](https://pkg.go.dev/golang.org/x/sync/singleflight); [Singleflight Cancel & Sharding](https://www.issoh.co.jp/tech/details/9058/); [ONNX Runtime CUDA EP](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html); [vLLM Engine Args](https://docs.vllm.ai/en/v0.6.3/models/engine_args.html); [llama.cpp Server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md?plain=1); [Apple Metal `recommendedMaxWorkingSetSize`](https://developer.apple.com/documentation/metal/mtldevice/recommendedmaxworkingsetsize); [RTX 4060 Ti 16 GB](https://www.techpowerup.com/310909/16gb-variant-of-geforce-rtx-4060-ti-launches-july-18).
