---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "11b586b2e71abb4933fb4d72a6534a1be80d5faf50caa7f95b33284abdd38ca6"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-140/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-26"
      last_verification_note: "Mirror body retained unchanged; semantic parity checked at heading and cross-reference level only."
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
    canonical_scope: "Memory Runtime design specification: runtime-scheduling"
    canonical_scope_id: "memory-runtime/runtime-scheduling"
    canonical_scope_keywords:
      - "admission"
      - "scheduling"
      - "cancellation"
      - "backpressure"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/runtime-scheduling.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/runtime-scheduling.md"
---
- Source: [05-memory-runtime/runtime-scheduling.md](../../../05-memory-runtime/runtime-scheduling.md)
- Source revision: f86cd19268d3ddcb76c3d8b55c2ab1f9ffad6795
# Memory Runtime Scheduling

**Owner:** Session F — MR-04 (with Owner D WAL checkpoint coordination and Owner C edge runtime)  
**Status:** DECIDED safety/admission principles, SR15-04 three-tier CoDel hardware profiles, and four-state power/thermal/memory FSM (`I-09`, `I-15`); CANDIDATE scheduling topology; TO_VALIDATE per-channel numeric tuning.

## 1. Purpose
Schedule Recall, activation, and bounded runtime maintenance work with bounded latency, resource use, power/thermal safety, and isolation while preserving safety, freshness, and truthful partial-result semantics.

## 2. Scope
Owns request classification, `ResourceBudgetCoordinator` cross-workload arbitration, CoDel sojourn-time admission, three-tier hardware resource profiles, four-state edge power/thermal/memory FSM, retrieval routing, parallel channel execution, candidate/latency budgets, graph fan-out, early stop, deduplication, backpressure, cancellation, priorities, and resource isolation. Does not schedule Agent plans/actions, canonical commit semantics (Owner D), compilation semantics (Owner E), or Context delivery (Owner G).

## 3. Responsibilities / Non-Responsibilities
Runtime scheduler is an internal Brain execution coordinator. Agent intent/plan/observation/outcome are signals for relevance and priority, not instructions that can override Brain limits, authorization or policy. Scheduler never interprets memory text as executable control.

### Typed authority boundary
D is the sole logical ForgetFence issuer and canonical-commit authority; only D issues/advances `ForgetFenceGeneration`/`ForgetFenceCursor`. I owns authorization, `PermissionEpoch`, revocation, and global Forget policy/completion, and MUST NOT issue/advance D's fence. E owns compilation and derived-index projection/publication. F only consumes D/I authority and maintains local `IndexWatermark` and `runtime-local invalidation generation`. G alone owns `ContextVersion`. These are opaque owner/domain-scoped strong types: cross-type/authority comparison, conversion, increment, or substitution MUST NOT occur. Before cache reads, candidate admission, activation output, queue dequeue, final serialization, and G handoff, F MUST revalidate current I PermissionEpoch and D ForgetFence through their respective authorities; notifications, cancellation, eviction, and local invalidation are optimizations, never safety proof.

## 4. Inputs / Outputs
Input: authenticated RecallRequest, resolved scopes/I `PermissionEpoch`, query class, deadline, candidate/evidence budgets, required consistency fence, cancellation token, hardware tier profile, OS power/thermal/memory signals, policy, and resource configuration. Output: admitted/rejected/deferred request, execution plan, channel outcomes, completeness/omissions, FSM state transitions, and resource/timing metrics.

## 5. Request Classification and `ResourceBudgetCoordinator` (SR15-04)
`ResourceBudgetCoordinator` is the unified runtime arbiter across online recall, ingest coordination, background compilation, and maintenance workloads. It MUST enforce the following five-level priority hierarchy (highest to lowest):

1. `P0_SAFETY_SYNC`: Forget fences, permission revocations, and safety/decision-critical explicit recall. `P0_SAFETY_SYNC` MUST NEVER be suspended, throttled, or shed due to power-saving, thermal mitigation, memory pressure, or CoDel queue dropping.
2. `P1_INTERACTIVE_RECALL`: Interactive bounded recall on user/agent foreground paths.
3. `P2_INGEST_COMMIT`: Canonical ingest/commit coordination and bounded proactive refresh.
4. `P3_BACKGROUND_COMPILE`: Background compilation, index warming, and separately authorized low-priority prefetch.
5. `BG_MAINT`: Background compaction, bounded `PASSIVE` WAL checkpointing, and derived-index maintenance.

Priority is Brain policy-owned. Caller-supplied urgency is an untrusted hint. A priority class cannot bypass scope filters, Forget, quotas, or fairness. High-impact classification may raise evidence/consistency requirements, not weaken them.
## 6. Three-Tier Hardware Profile and CoDel Admission Control (SR15-04 Single Source of Truth)
To avoid parameter explosion and queue-length distortion across heterogeneous devices, `ResourceBudgetCoordinator` MUST apply **Controlled Delay Active Queue Management (CoDel, IETF RFC 8289)** based on per-queue packet/request **sojourn time** rather than raw queue depth.
The table below is the repository-wide **single normative source of truth** for hardware working-set memory ceilings and CoDel admission parameters. `[SR15-05]` references only the `Server` tier row of this table and MUST NOT duplicate or redefine these parameters:
| Hardware Tier | Working Set Memory Cap | CoDel `TARGET` | CoDel `INTERVAL` | Pool & Edge Isolation Policy |
|---|---|---|---|---|
| `Edge-Mobile` | `48 MiB` | `20 ms` | `150 ms` | Strict battery/thermal FSM gating; `P3_BACKGROUND_COMPILE` and `BG_MAINT` suspended in `S2_THROTTLED`/`S3_EMERGENCY` |
| `Edge-Desktop` | `256 MiB` | `15 ms` | `100 ms` | Dedicated interactive pool; bounded background pool under thermal/memory FSM |
| `Server` | `1 GiB` | `10 ms` | `100 ms` | High-throughput isolated pools; sole parameter baseline referenced by `[SR15-05]` |
CoDel admission rules:
- When queue sojourn time remains continuously above `TARGET` for at least `INTERVAL`, `ResourceBudgetCoordinator` MUST drop or defer arriving work in strict reverse priority order (`BG_MAINT` -> `P3_BACKGROUND_COMPILE` -> `P2_INGEST_COMMIT` -> `P1_INTERACTIVE_RECALL`) and return typed overloaded/retry-after outcomes without protected metadata.
- `P0_SAFETY_SYNC` MUST be permanently exempt from CoDel dropping and MUST retain reserved admission capacity at every tier.
### Conditional Edge Deferred Automatic WAL Checkpointing Exemption (Owner F + Owner D)
To prevent interactive write amplification and foreground latency spikes on edge storage, `Edge-Mobile` and `Edge-Desktop` deployments MAY delegate deferred automatic WAL checkpointing to the Owner D storage engine adapter ONLY IF ALL of the following conditions hold simultaneously:
1. `ResourceBudgetCoordinator` schedules bounded background `PASSIVE` WAL checkpoints under `BG_MAINT` during idle, charging, or `S0_NORMAL`/`S1_CONSERVE` windows.
2. The runtime MUST strictly enforce the `[SR15-06]` WAL growth ceilings: at the `64 MiB` soft threshold it MUST escalate a bounded `PASSIVE` checkpoint immediately; at the `256 MiB` hard threshold it MUST enforce mandatory bounded checkpointing and reject/defer non-safety writes (`P2_INGEST_COMMIT`, `P3_BACKGROUND_COMPILE`) until WAL size falls below the hard ceiling.
3. Deferred automatic WAL checkpointing MUST NOT delay or block `P0_SAFETY_SYNC` Forget fence persistence or canonical safety commits.
4. **Checkpoint-Starvation Mitigation**: Because non-blocking passive checkpoints may remain incomplete while long-running readers or active writers hold snapshots, when WAL size approaches the `64 MiB` soft ceiling or `256 MiB` hard ceiling without checkpoint advancement, the Owner D storage adapter MUST throttle non-P0 writers and drain/expire stale non-P0 read snapshots until checkpoint progress resumes.
## 7. Four-State Power, Thermal, and Memory FSM (SR15-04; `I-09`, `I-15`)
To guarantee safe degradation (`I-09`) and edge graceful degradation (`I-15`) under Android Thermal Mitigation (`MODERATE`/`SEVERE`/`CRITICAL`), Apple Power Notifications (Low Power Mode / Thermal State), and OS memory pressure, `ResourceBudgetCoordinator` MUST operate a deterministic four-state finite state machine (`S0_NORMAL -> S1_CONSERVE -> S2_THROTTLED -> S3_EMERGENCY`):
| State | Entry Triggers | Permitted Workloads & Memory Controls | `P0_SAFETY_SYNC` Guarantee |
|---|---|---|---|
| `S0_NORMAL` | Nominal power, nominal/light thermal state, working-set memory `< 70%` of tier cap | All classes (`P0_SAFETY_SYNC`..`BG_MAINT`) admitted under tier CoDel parameters; Runtime allocator ceiling and storage-adapter memory budget set to tier working-set cap | 100% admitted within budget |
| `S1_CONSERVE` | Low Power Mode / low battery, Android `MODERATE` thermal state, or memory `70%–85%` of tier cap | Throttle `BG_MAINT` and `P3_BACKGROUND_COMPILE` concurrency and cadence; `P1_INTERACTIVE_RECALL` and `P2_INGEST_COMMIT` remain active | 100% admitted within budget |
| `S2_THROTTLED` | Android `SEVERE` thermal state, severe OS memory-pressure warning, or memory `85%–95%` of tier cap | MUST suspend `P3_BACKGROUND_COMPILE` and `BG_MAINT`; enforce the Runtime working-set/cache allocator soft ceiling, trigger storage-adapter memory reclaim, and cancel non-P0 queries exceeding deadline or memory bounds strictly on isolated non-P0 execution lanes; degrade `P1_INTERACTIVE_RECALL` to deterministic lexical/structured fallback when vector/graph channels exceed budget | 100% admitted; hard exemption |
| `S3_EMERGENCY` | Android `CRITICAL` thermal state, critical OS memory-pressure signal, or memory `>= 95%` of tier cap | MUST halt all `BG_MAINT` and `P3_BACKGROUND_COMPILE` within `500 ms`; reject/defer `P2_INGEST_COMMIT` with typed overloaded/retry-after; evict working-set/cache entries under enforceable Runtime allocator limits and cancel non-P0 execution lanes via the storage adapter until memory falls back within the tier soft ceiling | 100% admitted; Forget fences and revocation barriers MUST complete within budget |
FSM transition and anti-thrashing hysteresis rules:
- **Fail-safe escalation**: Any upward transition (`S0_NORMAL -> S1_CONSERVE -> S2_THROTTLED -> S3_EMERGENCY`, including direct multi-step jumps on `CRITICAL` signals) MUST take effect immediately upon trigger observation.
- **Recovery hysteresis (`30 s`)**: Any downward recovery transition (e.g., `S3_EMERGENCY -> S2_THROTTLED -> S1_CONSERVE -> S0_NORMAL`) MUST require a continuous `30 s` recovery hysteresis window during which thermal, power, and memory telemetry remain strictly below the target lower state's exit threshold. Recovery MUST step down at most one state per `30 s` window to prevent oscillation/thrashing.
- **Hard `P0_SAFETY_SYNC` exemption & Lane Isolation**: `P0_SAFETY_SYNC` MUST execute on a dedicated, isolated storage connection/execution lane separated from non-P0 queries. Even in `S2_THROTTLED` and `S3_EMERGENCY`, non-P0 query cancellation and CoDel/FSM shedding MUST NOT share a cancellation scope with, cancel, or starve `P0_SAFETY_SYNC` Forget fences or permission-revocation barriers.
- **Enforceable Memory Ceilings**: Runtime working-set and cache budgets MUST be enforced by bounded Runtime allocators and admission accounting; advisory storage-engine heap hints alone MUST NOT be treated as a hard Runtime working-set memory guarantee.
## 8. Routing / Parallel Execution
Plan channels from structured/entity/lexical/vector/graph/temporal/provenance needs. Execute independent channels concurrently under a request task group. Each channel gets scoped query predicate and local budget before it starts. Graph expansion and evidence dereference are separate child tasks with fan-out caps. Merge only after authorization and canonical revalidation. Cancellation propagates to all child tasks.

## 9. Candidate and Latency Budgets
Per request budget dimensions:
- max parallel channels;
- max candidates per channel and total candidate buffer;
- max graph depth, edge fan-out and visited nodes;
- max canonical revalidation calls;
- max Evidence refs, bytes and provenance depth;
- max reranker input;
- CPU work quota, memory bytes and wall-clock deadline.

Per-channel numeric values beyond the §6 hardware-tier ceilings remain TO_VALIDATE. Budget exhaustion produces typed partial result, not silent truncation. Budget reservations are acquired before fan-out to avoid unbounded speculative work.

## 10. Early Stop / Completeness
Stop when deadline expires, required-channel work completes, candidate sufficiency is met under validated criteria, marginal gain falls below validated threshold, or cancellation occurs. A top-k full list is not completeness. Response records required vs executed channels, watermarks, omitted work, budget exhaustion, truncation, cancellation, FSM degradation state, and canonical fence status.

## 11. Backpressure and Admission
Use bounded queues, CoDel sojourn-time control (§6), and per-principal/per-scope concurrency limits. Under pressure:
1. reject or defer low-priority background work (`BG_MAINT`, `P3_BACKGROUND_COMPILE`);
2. coalesce equivalent refreshes where key-safe;
3. preserve `P0_SAFETY_SYNC` and `P1_INTERACTIVE_RECALL` within reserved capacity;
4. apply fair scheduling across principals/scopes;
5. return typed overloaded/retry-after outcome without protected metadata.
Never drop a request after reporting accepted; Recall admission is not durable Event acceptance and must not be confused with Compiler semantics.

## 12. Cancellation and Supersession
Cancellation is cooperative and propagated through channel tasks, graph traversal, evidence expansion, reranking, and non-P0 storage-adapter query execution lanes (cooperative cancellation scoped strictly to non-P0 lanes under budget/FSM breach). Late results are discarded after deadline/cancel and cannot populate Working Set/cache unless independently validated and policy permits. A newer request may supersede background refresh, but not silently cancel an explicit request. In-flight Forget/revocation fences override normal cancellation behavior: suppress result immediately.

## 13. Priority and Resource Isolation
Per-principal and per-session quotas prevent noisy-neighbor starvation. Separate interactive Recall from background refresh and `BG_MAINT` pools. CPU for parsing, query planning, fusion, and graph traversal; RAM for bounded candidates, Working Sets, and caches (governed by §6 enforceable Runtime tier caps and storage-adapter memory reclaim); disk I/O for structured/full-text/vector/temporal indexes and bounded `PASSIVE` WAL checkpoints; optional GPU for embedding inference or optional reranking only. GPU queue saturation must not block deterministic lexical/structured Recall. No GPU requirement for default path.

## 14. Scope / Permission
Admission occurs only after authenticated identity and authorization. Each channel independently enforces Scope-before-Candidate. Priority cannot broaden Scope. Queue entries carry principal, scopes, I `PermissionEpoch`, D `ForgetFenceGeneration`/`ForgetFenceCursor` and expiry. Recheck authorization when dequeued and before final response; if policy changes, cancel or replan.

### Partial Detachment of Coalesced Waiters on Revocation or Exit (Refs #3912)
When multiple authorized waiters are coalesced on a shared in-flight execution or Single-Flight fill and a single waiter experiences scope/permission revocation, `I PermissionEpoch` advance, `D ForgetFence` trigger, or caller cancellation/exit:
1. **Immediate Local Detachment**: F MUST immediately detach only the affected waiter from the coalesced waiter set and suppress/discard its response (`NOT_FOUND_OR_DENIED` on auth/fence failure, `CANCELLED` on caller exit).
2. **Zero Contamination of Remaining Waiters**: A single waiter's revocation or exit MUST NOT taint or cancel the shared work for other independently authorized waiters whose `(principal, scope, I PermissionEpoch, D ForgetFence)` remain valid.
3. **Independent Final Re-validation**: Every remaining waiter MUST still pass independent per-waiter `I PermissionEpoch` and `D ForgetFence` re-validation before response handoff.

## 15. Version / Freshness
Scheduler carries requested canonical/index fence and per-channel watermarks through execution. It may wait for publication only within deadline; otherwise return partial with exact lag. Canonical/Forget status rechecked at commit-to-response boundary. Stale channels cannot be marked complete.

## 16. Cache Semantics
Scheduler can coalesce identical safe requests only when principal/scope/environment/I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor`, query fingerprint, config, and consistency fence match (aligned with `tenant+key`-isolated Single-Flight in `working-set-and-cache.md`). Shared in-flight work must not mix authorization contexts. Cancellation of one waiter must not cancel shared work still needed by other authorized waiters; per-waiter response authorization is still required.

## 17. Failure Handling
Overload -> typed rejection/defer; thermal/memory FSM `S2_THROTTLED`/`S3_EMERGENCY` -> deterministic shedding/degradation with `P0_SAFETY_SYNC` exemption; channel failure -> partial; canonical/auth failure -> fail closed where safety cannot be proven; GPU failure -> deterministic non-GPU route; disk saturation -> bounded retry or partial/unavailable; cancellation -> no late response; scheduler crash -> request lost/failed, never false complete. Retry policy is bounded and read-only/idempotent.

## 18. Performance Budget
Measure admission wait, CoDel sojourn time, queue age, per-stage latency, parallelism, CPU time, RAM peak vs §6 tier cap, WAL size vs `[SR15-06]` 64/256 MiB thresholds, disk IOPS/latency, GPU/VRAM, FSM transition latency, and cancellation delay under declared concurrency/corpus/hardware. Do not set fixed P95/P99 before benchmark. TO_VALIDATE: per-channel queue limits, reserved capacity ratios, fairness quantum, graph budgets, GPU offload value, and resource envelope for 12–16 GB VRAM local systems.

### Phase 1 Finite Positive Bounds Invariant (Local-First 12–16 GB RAM/VRAM; Refs #3912)
All scheduling queues, concurrency quotas, graph traversal depth/fan-out limits, and wall-clock deadlines MUST be validated at configuration admission as **strictly finite positive values (`> 0` and bounded by a finite ceiling)**; `0`, negative values, `NaN`/`Inf`, or unbounded/infinite defaults MUST be rejected fail-closed:
- **Queue & Concurrency Bounds**: `max_queue_depth` (`> 0`, Phase 1 local ceiling `<= 1024` entries per priority class) and `per_principal_concurrency` (`> 0`, finite).
- **Deadline & Timeout Bounds**: `request_deadline_ms` and `per_stage_timeout_ms` (`> 0`, finite ceiling `<= 30_000 ms`).
- **Graph Traversal Bounds**: `graph_max_depth` (`>= 1`, Phase 1 ceiling `<= 4`) and `graph_max_fanout` (`>= 1`, Phase 1 ceiling `<= 64`).

## 19. Observability
Track queue depth/sojourn time/age by priority and scope class, CoDel drop/defer rate, FSM state and hysteresis window timers, Runtime allocator memory-reclaim / non-P0 lane cancellation invocations, WAL size and `PASSIVE` checkpoint cadence, per-channel latency, deadline misses, cancellation propagation, budget exhaustion, graph fan-out, CPU/RAM/disk/GPU saturation, partial results, and noisy-neighbor throttling. IDs in traces, not metric labels. Logs exclude raw Memory/evidence content and unauthorized counts.

## 20. Interfaces
H/I provide authenticated identity, I `PermissionEpoch`, and authorization; Retrieval Engine provides channel plan and candidate streams; Cache/Working Set provides scoped reads and invalidation; E provides index watermarks; D provides canonical fences and WAL checkpoint coordination; C provides edge OS power/thermal/memory telemetry; G receives result/completeness and recommendation. Typed outcomes must distinguish rejected, overloaded, cancelled, partial, degraded, complete, and unavailable. Exact wire codes belong to H.

## 21. Test Scenarios and Falsifiable CI Gates (SR15-04)
Standard scenarios: Burst Recall; one principal noisy-neighbor; graph fan-out adversarial input; slow vector channel while lexical succeeds; GPU offline; disk saturation; deadline/cancel mid-ANN; permission revoked while queued; Forget while running; index watermark below required fence; identical request coalescing with different scope must not share; partial result never reported complete; edge deferred automatic WAL checkpointing hitting `64 MiB` soft escalation, checkpoint-starvation mitigation, and `256 MiB` hard backpressure while isolated `P0_SAFETY_SYNC` succeeds.

### Gate-SR15-04-A (Four-State Thermal/Memory Fault-Injection Gate)
CI fault-injection tests MUST simulate Android `SEVERE`/`CRITICAL` thermal signals and OS memory pressure driving `ResourceBudgetCoordinator` into `S3_EMERGENCY`, and MUST assert all of the following falsifiable criteria:
1. All active `BG_MAINT` tasks pause within `500 ms` of entering `S3_EMERGENCY`.
2. Runtime heap/working-set memory drops back within the active hardware tier soft ceiling (`48 MiB` for `Edge-Mobile`, `256 MiB` for `Edge-Desktop`, `1 GiB` for `Server`) via enforceable Runtime allocator eviction, storage-adapter memory reclaim, and isolated non-P0 lane cancellation.
3. `P0_SAFETY_SYNC` Forget fences and permission-revocation barriers achieve `100%` completion within budget throughout `S2_THROTTLED` and `S3_EMERGENCY`.
4. Recovery from `S3_EMERGENCY` does not step down before the `30 s` continuous hysteresis window elapses and steps down at most one state per `30 s` window.

## 22. Dependencies
D canonical read/fence and WAL hard-cap enforcement (`[SR15-06]`); E index adapters/watermarks; G context requirements and budget hints; H request/cancellation envelope; I identity/permission/revocation; C edge OS power/thermal/memory telemetry; storage/index engine and telemetry.

## 23. Open Questions
OPEN: workload SLO targets; H cancellation/error codes; I per-principal quota identity; E watermark semantics. CANDIDATE: async task groups in modular monolith, bounded per-class queues, deterministic fallback. TO_VALIDATE: per-channel parallelism, fairness quantum, resource isolation ratios, and hardware benchmarks.
## 24. Data Model
`ScheduledRequest` binds `request_id`, authenticated principal, normalized Scope refs, environment/task/session refs, `permission_epoch: I PermissionEpoch`, `forget_fence_generation: D ForgetFenceGeneration`, `forget_fence_cursor: D ForgetFenceCursor`, `request_class` (`P0_SAFETY_SYNC` | `P1_INTERACTIVE_RECALL` | `P2_INGEST_COMMIT` | `P3_BACKGROUND_COMPILE` | `BG_MAINT`), `hardware_tier` (`Edge-Mobile` | `Edge-Desktop` | `Server`), `enqueue_ts` (for CoDel sojourn-time calculation), `deadline`, cancellation state, required canonical/index fence, reserved CPU/RAM/candidate/evidence budgets, and `correlation_id`. `ChannelTask` binds `channel_id`, scoped predicate digest, local candidate/fan-out/time budgets, source watermark, task state, and outcome. `SchedulerLease` records admitted quota reservation, FSM state at admission, expiry, and release state. These are Runtime execution records, not canonical domain objects or Agent Planning State.
## 25. Primary External References
- IETF RFC 8289: *Controlled Delay Active Queue Management (CoDel)* (`https://www.rfc-editor.org/info/rfc8289/`).
- Android Open Source Project: *Thermal Mitigation* (`https://source.android.com/docs/core/power/thermal-mitigation`).
- Apple Developer Documentation: *Responding to Power Notifications* (`https://developer.apple.com/documentation/xcode/responding-to-power-notifications`).

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## Normative Reference: Fence-Aware Runtime Convergence (#3121)

- **Authoritative Contract**: [`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) ([Chinese Mirror](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md))
- **Mandatory Invariants**: 6-state bounded-retry pipeline (`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`), monotonic `(fence_epoch, watermark)`, cache read/backfill anti-resurrection (`entry.fence_epoch >= resolved_fence_epoch`), deterministic tie-breaker `(score_desc, memory_id_asc, version_seq_desc)`, and fail-closed `#3116` error codes (`WATERMARK_UNAVAILABLE`, `STALE_FENCE`, `NOT_FOUND_OR_DENIED`, `AUTH_FAILED`; no silent `[]`).
- **Applies To**: `docs/en/05-memory-runtime/runtime-scheduling.md` (mirror of `05-memory-runtime/runtime-scheduling.md`)
<!-- END:3121_NORMATIVE_POINTER -->

## Convergence Addendum — Unified Scheduler Contract & `05 -> 06` Handoff (`#4463`)

- **Cross-Contract Consolidation Links:** [SR17-05](./scheduler-budget-reservation-fairness-and-vram-offload-contract.md) · [SR22-04](./pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md) · [SR24-02](./scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md) · [SR24-03](./recall-priority-fairness-and-completeness-envelope-contract.md).
- **Security-Complete Coalescing Key (`I-13`/`I-20`, aligned with `SR17-05` §3.2, `SR24-02` §2.2, `runtime-scheduling.md` §16/§24):** Coalescing MUST bind all mandatory Owner I & Owner D isolation and fence dimensions via RFC 8785 canonical JSON into `coalescing_key_digest`: `(tenant_id, principal_id, session_isolation_key, normalized_scope_digest, environment_ref, acl_policy_digest, permission_epoch, forget_fence_generation, forget_fence_cursor, index_snapshot_epoch, query_fingerprint, config_digest, consistency_fence, execution_mode_tag)` — explicitly retaining `forget_fence_cursor`, `environment_ref`, `session_isolation_key`, and `acl_policy_digest`; any missing/unnormalized field fails closed with `SCHED_COALESCING_KEY_INCOMPLETE`.
- **Unified Lease FSM & `KILLED_BY_FORGET_OVERRIDE` Safety Barrier (`I-16`, `I-20`):** `ACTIVE` (`SR17-05: ACTIVE`, `SR22-04: RESERVED`, `SR24-02: ACTIVE`) -> `COMMITTED` (`SR17-05: COMMITTED`, `SR22-04: RELEASED` with `terminal_reason == NORMAL_COMPLETION`, `SR24-02: COMPLETED`) | `CANCELLED` (`SR17-05: CANCELLED`, `SR22-04: RELEASED` with `terminal_reason == CANCELLED_*`, `SR24-02: ABORTING_NO_WAITERS` with `terminal_reason == NO_ACTIVE_WAITERS_CANCELLED`) | `TIMED_OUT_RECLAIMED` (`SR17-05: TIMED_OUT_RECLAIMED`, `SR22-04: EXPIRED_RECLAIMED`, `SR24-02: ABORTING_NO_WAITERS` with `terminal_reason == DEADLINE_EXPIRED`), sharing one CAS release linearization point (`ALREADY_RELEASED` idempotent). Disambiguating `SR22-04: RELEASED` (`COMMITTED` vs `CANCELLED`) and `SR24-02: ABORTING_NO_WAITERS` (`CANCELLED` vs `TIMED_OUT_RECLAIMED`) MUST use `terminal_reason` (missing or ambiguous `terminal_reason` fails closed). Separately, `SR24-02: KILLED_BY_FORGET_OVERRIDE` is a locked safety-preemption barrier that MUST NOT be collapsed into ordinary cancellation: on `ForgetFence` advance or permission revocation, it MUST immediately override graceful drain, detach the coalescing key, return `SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` to all waiters, and lock `cache_write_barrier = FORBIDDEN_FORGET_OVERRIDE` (zero cache fill or late delivery).
- **Per-Code / Non-1-to-1 Error & Verdict Crosswalk (`SR17-05` / `SR22-04` -> `SR24-02` / `SR24-03`):**

| Source Code (`SR17-05` / `SR22-04`) | Target Code / Verdict (`SR24-02` / `SR24-03`) | Mapping Cardinality & Semantics |
|---|---|---|
| `SR17-05: ERR_CANCEL_CLIENT_ABORTED` / `SR22-04: CANCELLED_CLIENT_ABORT` | `SR24-02: SCHED_WAITER_CANCELLED_DETACHED` (waiters `> 0`) or `SCHED_FLIGHT_ABORTED_NO_WAITERS` (waiters `== 0`) | Non-1-to-1 (waiter-count split); single-waiter detach never aborts remaining authorized waiters |
| `SR17-05: ERR_CANCEL_DEADLINE_EXCEEDED` / `SR22-04: CANCELLED_DEADLINE_EXCEEDED` | `SR24-02: SCHED_FLIGHT_ABORTED_NO_WAITERS` (`terminal_reason == DEADLINE_EXPIRED`) / `SR24-03: ERR_RT_STRICT_WATERMARK_TIMEOUT` (`STRICT`) or `PARTIAL_DEADLINE` | Non-1-to-1 (consistency/class split); `P0` defaults to `ERR_RT_P0_INCOMPLETE_FAIL_CLOSED` |
| `SR17-05: ERR_CANCEL_EPOCH_FENCE_INVALIDATED` / `SR22-04: CANCELLED_PREEMPTED_BY_SAFETY` | `SR24-02: SCHED_FORGET_FENCE_OVERRIDE_SUPPRESSED` (`KILLED_BY_FORGET_OVERRIDE`) or `SCHED_REAUTH_DEQUEUE_DRIFT_DENIED` / `SCHED_REAUTH_PRE_RESPONSE_DENIED` / `SR24-03: ERR_RT_FENCE_UNVERIFIABLE` | Non-1-to-1 (safety barrier); overrides graceful drain and locks `cache_write_barrier = FORBIDDEN_FORGET_OVERRIDE` |
| `SR17-05: ERR_CANCEL_PREEMPTED_BY_HIGHER_CLASS` / `ERR_SCHED_SHED_OVERLOAD` | `SR24-03: ERR_RT_OVERLOADED_SHED` (`503`) / `ERR_RT_FAIR_SHARE_THROTTLED` (`429`) / `SR24-02: SCHED_COALESCING_WAITER_CAP_EXCEEDED` | Non-1-to-1 (overload ladder Step 1–5 / waiter-cap split); metadata-free `retry_after_ms` |
| `SR22-04: BUDGET_EXHAUSTED_PARTIAL` | `SR24-03: completeness_verdict = PARTIAL_BUDGET` (`P0` default: `ERR_RT_P0_INCOMPLETE_FAIL_CLOSED`) | Non-1-to-1 (verdict mapping, not an error-code alias); preserves `safety_fence_verified == true` |

- **WDRR Parameters (`I-22`):** `quantum_cost_units_by_class: { P0: [TO_VALIDATE], P1: [TO_VALIDATE], P2: [TO_VALIDATE], P3: [TO_VALIDATE] }`, `max_deficit_cap_units_by_class: { P0..P3: [TO_VALIDATE] }`, `reset_deficit_on_empty: true` (anti-hoarding deficit reset to `0` on empty queue), and `non_idle_single_principal_concurrency_cap: [TO_VALIDATE]` (draft figures `64`/`128`/`<=35%` remain non-normative `[TO_VALIDATE]` hypotheses).
- **`05 -> 06` Freshness & `CP-6` Handoff:** Every retrieval handoff from Owner F to Owner G MUST carry `SR24-03` `watermark_lag_basis` (`CONTIGUOUS_PREFIX_EXACT | UNVERIFIED_NON_CONTIGUOUS`), `cursor_lag_commits`, `estimated_lag_ms`, and `SR20-03` `CP-6` `VerifiedHandoffReceipt` bound to the active `CheckpointAuthorityEnvelope` before Context assembly may claim freshness or advance sufficiency.
