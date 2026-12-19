---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Candidate
    canonical_scope: "Memory Runtime normative contract: runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract"
    canonical_scope_id: "memory-runtime/runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract.md"
---

# Runtime Multi-Tenant Quotas, Pool Bulkhead Isolation, GPU-Free Fallback, and Cancellation Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract.md](../../../05-memory-runtime/runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract.md)
- Source revision: b7145512ecdd2e472a114d3dd859dc5c219e4697

## 1. Scope and Normative Authority

This normative contract resolves `SR20-04` (`I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`) by defining two-tier multi-tenant concurrency quotas, physical bulkhead isolation between interactive and background pools, atomic pre-fanout budget reservation, optional GPU bypass circuit breaking, and end-to-end cancellation propagation bound to Owner I `i_permission_epoch`. Planned Stage-2 back-link anchor: `05-memory-runtime/runtime-scheduling.md`.

## 2. Two-Tier Quotas and Physical Pool Bulkhead Isolation

0. **Authoritative Tenant Quota Identity**: Quota accounting MUST key on `QuotaPrincipalKey = (authenticated_tenant_id, authenticated_principal_id)` derived strictly from verified transport/auth context, aligned with `05-memory-runtime/runtime-scheduling.md` §21–22 (`authenticated principal` and normalized `Scope` refs; closing Owner I's `per-principal quota identity` open boundary fail-closed). Unverified payload tenant/principal fields MUST NOT be trusted.
1. Concurrency MUST be bounded by `per_principal_concurrency_cap` (default `<= 25%` of interactive pool capacity) and `per_session_inflight_cap` (default `<= 4`).
2. Elastic borrowing MUST be reclaimed immediately when interactive pool utilization reaches `>= 70%`.
3. Quota violations MUST fast-fail with `QUOTA_EXCEEDED_FAST_FAIL` plus jittered `retry_after_ms` (client retries `<= 3` per request, global retry ratio `< 10%`, preserving `I-16`).
4. `interactive_recall_pool` (default `85%`, configurable `80-90%`) and `background_refresh_pool` (default `15%`, configurable `10-20%`) MUST be physically isolated with zero shared threads or wait queues.

## 3. Pre-Fanout Atomic `BudgetReservationToken` and GPU Bypass

1. Every multi-channel fanout MUST first acquire a `BudgetReservationToken` (`reservation_id`, `QuotaPrincipalKey`, `session_id`, `pool_class`, `reserved_concurrency_slots`, `reserved_memory_bytes`, `reserved_channel_budget`, `expires_at_utc_ms`, `state` in `{RESERVED, COMMITTED, RELEASED, EXPIRED}`). Any insufficient dimension MUST fail fast with zero downstream fanout. **Lifecycle & Race Adjudication**: Transitions (`RESERVED -> COMMITTED`, `RESERVED -> RELEASED`, `RESERVED -> EXPIRED`) MUST serialize at a single-writer atomic CAS linearization point on `state`. Duplicate `RELEASE` on `RELEASED`/`EXPIRED`/`COMMITTED` MUST be an idempotent no-op with `0` double-credit. On expiry-vs-commit races, if `EXPIRED` CAS wins or `now_utc_ms >= expires_at_utc_ms` at commit linearization, `COMMIT` MUST fail closed (`RESERVATION_EXPIRED`, `0` fanout); if `COMMITTED` CAS wins strictly before expiry, the sweeper MUST NOT reclaim.
2. Lexical and structured retrieval channels MUST have zero GPU dependency. Optional GPU/reranker work MUST run in a bounded `gpu_optional_queue` with `gpu_queue_wait_budget_ms` (default `<= 15 ms` or `<= 25%` of remaining deadline); exceeding the wait budget MUST immediately emit `GPU_QUEUE_SATURATED_BYPASS` without blocking the main path.

## 4. Cancellation Propagation, Deadline Decay, and Typed Completeness Envelope

1. Each hop MUST compute `remaining_deadline_ms = deadline_utc_ms - now_utc_ms - hop_overhead_ms`; if `<= 0`, terminate immediately.
2. Hierarchical `CancellationToken` MUST abort all child channels within `<= 10 ms` grace window on client abort, deadline expiry, `I-20` forget, or dequeue/execution `i_permission_epoch` change. Bound fail-closed to `09-security-governance/scope-and-revocation-policy.md` §7 `PermissionEpoch` (`(policy_domain_id, issuer, generation, policy_version, effective_time, revocation_stream_pos)`): generation is monotonic ONLY within `(policy_domain_id, issuer)` (cross-domain ordering is FORBIDDEN); consumers MAY rely on a cached epoch ONLY with a contiguous authenticated revocation-stream view or synchronous Owner I revalidation, and MUST fail closed on missing epoch, partitioned stream, or unknown domain/issuer.
3. `RecallCompletenessEnvelope` MUST report `completeness_status`, `required_channels`, `executed_channels`, `omitted_channels_with_reason`, `watermarks`, `canonical_fence_status`, `policy_replan_triggered`, and `i_permission_epoch_checked`; on any `PermissionEpoch` failure or increment, `policy_replan_triggered` MUST be `true` with `0` unauthorized leaks, and marking `COMPLETE` is FORBIDDEN whenever any channel is omitted, degraded, or replanned.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR20-04-01` | Under 10x single-tenant overload, normal-tenant interactive `p99` delta `<= 15%`, success rate `>= 99.9%`, 100% fast-fail on excess. |
| `GATE-SR20-04-02` | Under 200% background-pool saturation, interactive recall `p95` drift `<= 10%` with zero thread sharing. |
| `GATE-SR20-04-03` | Under 5x burst, rejected requests produce `0` downstream fanout, peak RSS `<= 1.05x` budget, and `0` leaked `BudgetReservationToken` within 5s. |
| `GATE-SR20-04-04` | With `2000 ms` GPU latency injection, lexical/structured `p99` delta `<= 5%` and envelope reports `PARTIAL_DEGRADED` + `GPU_QUEUE_SATURATED_BYPASS`. |
| `GATE-SR20-04-05` | Cancellation, timeout, or `i_permission_epoch` revocation propagates to all sub-channels within `<= 10 ms` with `0` orphan tasks and `0` unauthorized leaks. |
| `GATE-SR20-04-06` | Pure-architecture boundary and `docs/{en,zh-CN}/` 1:1 bilingual parity pass (`I-23`, `I-24`). |
