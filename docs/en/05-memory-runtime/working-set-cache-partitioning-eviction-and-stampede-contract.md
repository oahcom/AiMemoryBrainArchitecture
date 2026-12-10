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
    canonical_scope: "Memory Runtime normative contract: working-set-cache-partitioning-eviction-and-stampede-contract"
    canonical_scope_id: "memory-runtime/working-set-cache-partitioning-eviction-and-stampede-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "working-set-cache-partitioning-eviction-and-stampede-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/working-set-cache-partitioning-eviction-and-stampede-contract.md"
---

# Working-Set Cache Partitioning, Eviction, and Stampede Protection Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/working-set-cache-partitioning-eviction-and-stampede-contract.md](../../../05-memory-runtime/working-set-cache-partitioning-eviction-and-stampede-contract.md)
- Source revision: c3c21e61cd6b3cabb2fb3aa650edb37df518bc51

## 1. Scope and Normative Authority

This normative contract resolves `SR19-03` by specifying four-family isolated cache quotas, composite security-bound cache keys, S3-FIFO/W-TinyLFU scan-resistant eviction, singleflight stampede isolation, and lock-free hot-path Epoch/Fence validation. Planned Stage-2 back-link anchor: `05-memory-runtime/working-set-and-cache.md` (Quota Isolation, Security-Bound Cache Keys, Eviction & Fence Validation sections).

## 2. Four-Family Isolated Cache Quotas and Oversized Bypass

Cache memory MUST be partitioned into four strictly isolated families so bursts in one family cannot evict another:

| Cache Family | Quota Share | Max Entry Payload | Oversized / Special Policy |
| :--- | :--- | :--- | :--- |
| `SESSION_WORKING_SET` | `40%` | `64 KiB` | `entry_bytes <= 1%` of family quota |
| `ENTITY_FACT_READTHROUGH` | `35%` | `32 KiB` | `entry_bytes <= 1%` of family quota |
| `QUERY_RESULT_CACHE` | `20%` | `<= 1%` family quota | Oversized Evidence bypasses payload cache via `< 512 B` pointer entry |
| `NEGATIVE_LOOKUP_CACHE` | `5%` | `1 KiB` | Bounded short TTL; invalidated on write/fence advance |

## 3. Mandatory Composite CacheKey and Security Invalidation (`I-13`, `I-20`)

1. Every cache lookup, fill, and negative entry MUST be keyed by the composite 6-tuple:
   `CacheKey = (cache_family, tenant_id, scope_id, permission_epoch, forget_fence_gen, logical_object_key)`.
2. `forget_fence_gen` MUST consume the authoritative `authoritative_forget_fence_generation` from `SR19-02`.
3. Bare keys (omitting tenant, scope, epoch, or forget fence generation) MUST suffer 100% admission rejection.
4. `RESTRICTED` and `SECRET` classified objects MUST enforce `TTL = 0` (never cached across requests).
5. TTL expiration MUST NEVER substitute for `PermissionEpoch` or `ForgetFence` invalidation.

## 4. Scan-Resistant Eviction, Singleflight, and Lock-Free Hot Path (`I-22`)

1. Default eviction policy MUST be **S3-FIFO** (or **W-TinyLFU** as permitted alternative); global bare LRU is strictly prohibited due to scan-thrashing.
2. Stampede suppression MUST use Singleflight `in_flight_fills` isolated strictly by the full composite `CacheKey` (zero cross-tenant or cross-epoch sharing).
3. Every in-flight fill MUST acquire a monotonic 64-bit `fill_lease_token` that is immediately invalidated on delete, scope revocation, or fence advance so stale fills cannot commit.
4. Hot-path cache reads MUST verify Epoch and Fence via lock-free atomic reads with `0` remote RPC calls and `<= 15%` CPU overhead budget (`I-22`).

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR19-03-01` | Four cache families enforce `40%/35%/20%/5%` isolation, per-entry caps (`64 KiB`/`32 KiB`/`1 KiB`/`<= 1%`), and `< 512 B` oversized Evidence pointer bypass. |
| `GATE-SR19-03-02` | Cache admission achieves 100% rejection of bare keys lacking full 6-tuple `CacheKey` bound to `authoritative_forget_fence_generation`. |
| `GATE-SR19-03-03` | `RESTRICTED`/`SECRET` objects enforce `TTL = 0`; `PermissionEpoch`/`ForgetFence` advance invalidates visibility immediately without waiting for TTL. |
| `GATE-SR19-03-04` | Eviction uses S3-FIFO (or W-TinyLFU) with scan-resistance verified; global bare LRU is absent. |
| `GATE-SR19-03-05` | Singleflight `in_flight_fills` isolates by full `CacheKey` and invalidates 64-bit `fill_lease_token` on delete/fence advance with 0 stale commits. |
| `GATE-SR19-03-06` | Hot-path Epoch/Fence check executes lock-free atomically with `0` RPC and `<= 15%` CPU overhead. |
