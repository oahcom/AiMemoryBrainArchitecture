---
document_metadata:
  domain: memory-runtime
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "68616601b67e6cd0dd64398380052eb8e4105f49352dcc561963db5e23fbc68a"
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
    canonical_scope: "Memory Runtime design specification: working-set-and-cache"
    canonical_scope_id: "memory-runtime/working-set-and-cache"
    canonical_scope_keywords:
      - "working-set"
      - "cache"
      - "invalidation"
      - "forget"
      - "isolation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/working-set-and-cache.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/working-set-and-cache.md"
---
- Source: [05-memory-runtime/working-set-and-cache.md](../../../05-memory-runtime/working-set-and-cache.md)
- Source revision: 918ee541caaf335caa58e88ab7ecd79ac0a72941
# Runtime Working Set and Cache

**Owner:** Session F — MR-03  
**Status:** DECIDED authority/isolation semantics, SR15-04 scan-resistant eviction (`S3-FIFO`/`W-TinyLFU`), stampede prevention (`XFetch` + `tenant+key` Single-Flight), and formal `Cache Fill Publication Gate`; CANDIDATE cache topology; TO_VALIDATE per-family TTLs.

## 1. Purpose
Define bounded, disposable runtime-local state that accelerates Recall without becoming Canonical Memory or bypassing Scope, Permission, Forget or version checks.

## 2. Scope
Owns Runtime Working Set, session isolation, hot-memory/entity/query/index caches, key construction, invalidation, TTL, scan-resistant capacity eviction, stampede prevention, formal publication gating, and cache observability. Does not own canonical persistence, index publication, Context Version, Agent Planning State, global authorization policy, or physical deletion.

## 3. Responsibilities / Non-Responsibilities
Working Set is a bounded set of active references and optionally authorized materialized snippets used during a Runtime Session. It is not the full memory database, durable user profile, Context, or Agent plan. Cache is an optimization only: cache miss must preserve correctness; cache hit must not weaken correctness.

### Typed authority boundary
D is the sole logical ForgetFence issuer and canonical-commit authority; only D issues/advances `ForgetFenceGeneration`/`ForgetFenceCursor`. I owns authorization, `PermissionEpoch`, revocation, and global Forget policy/completion, and MUST NOT issue/advance D's fence. E owns compilation and derived-index projection/publication. F only consumes D/I authority and maintains local `IndexWatermark` and `runtime-local invalidation generation`. G alone owns `ContextVersion`. These are opaque owner/domain-scoped strong types: cross-type/authority comparison, conversion, increment, or substitution MUST NOT occur. Before cache reads, candidate admission, activation output, queue dequeue, final serialization, and G handoff, F MUST revalidate current I PermissionEpoch and D ForgetFence through their respective authorities; notifications, cancellation, eviction, and local invalidation are optimizations, never safety proof.

## 4. Inputs / Outputs
Inputs: RuntimeSession trusted identity/scopes, exact Memory Version refs, authorized candidate/evidence metadata, I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor`, index watermarks, canonical change events and invalidation events. Outputs: authorized cache hit or miss; Working Set snapshot for the same session; invalidation/eviction events; metrics. No cache API returns unvalidated protected content.

## 5. Data Model
WorkingSet: `runtime_session_id`, `session_generation`, `principal_ref`, `normalized_scope_digest`, `environment_scope_id`, `permission_epoch_ref + policy_domain/issuer`, `forget_fence_ref + forget_fence_generation + forget_fence_cursor`, `entries[]`, `byte/entry budget` (bounded by the active hardware tier cap in `runtime-scheduling.md`: `48 MiB` Edge-Mobile / `256 MiB` Edge-Desktop / `1 GiB` Server), `created_at`, `expires_at`.

WorkingSetEntry: `memory_id`, `memory_version_id`, `scope_digest`, `permission_epoch_ref + policy_domain/issuer`, `forget_fence_ref/generation/cursor`, `source_index_partition/generation` where applicable, `lifecycle snapshot`, `provenance refs`, optional bounded rendering, `inserted_at`, `last_accessed_at`, `recompute_delta` (for XFetch), `expiry`, `F-local invalidation generation`. Store references preferentially; materialized content is optional and separately access-controlled.

Cache families:
- Hot Memory Cache: exact Memory Version metadata/rendering; key includes memory_id + version_id + scope + I `PermissionEpoch` + D `ForgetFenceGeneration`/`ForgetFenceCursor`.
- Entity Cache: canonical entity identity/profile version and authorized aliases; entity scope, I `PermissionEpoch`, and D `ForgetFenceGeneration`/`ForgetFenceCursor` included.
- Query Cache: query fingerprint + principal/scope/environment + I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor` + retrieval config + index watermarks + consistency fence.
- Index Cache: backend-local posting/vector/graph/temporal pages; must be physically partitioned or enforce safe scoped access semantics.

## 6. Session Isolation
Each Runtime Session has its own Working Set namespace. No implicit sharing across Agent, Agent Instance, Task, Session or Environment. Cross-session reuse is permitted only in lower-level caches when the key fully partitions principal, scopes, environment, I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor` and exact versions, and every read is reauthorized. Session close destroys the Working Set namespace or makes it unreachable pending bounded cleanup.

## 7. Cache Key
A cache key must bind every dimension that can change visibility or semantics:
- authenticated principal/tenant;
- ownership and applicability Scope set (canonical sorted IDs, not display names), plus `action`, `audience`, and `purpose` authorization dimensions (with action-specific Permission/obligation context per `09-security-governance/scope-and-revocation-policy.md` §1 and §4.2);
- Agent/instance/session/task/environment dimensions as required;
- I PermissionEpoch reference plus its policy-domain/issuer binding (opaque; validated only by I);
- D ForgetFence reference/generation and applicable target/lineage coverage (opaque; validated only by D);
- exact Memory/Entity version or index generation/watermark;
- normalized query fingerprint and filters;
- retrieval/activation policy configuration version;
- temporal bucket where time changes validity;
- evidence access class where evidence is cached.

If any required dimension is unavailable, do not cache the protected result. A cache key is not itself authorization; hits always pass current authorization and canonical/Forget validation.
Protected keys/namespaces also bind applicable Agent/instance/task/session/environment, index+partition+generation+watermark+coverage/schema, query/filter fingerprint, retrieval configuration, temporal validity, and Evidence access class; missing dimensions forbid admission. A key is not authorization: every hit revalidates I PermissionEpoch, D fence/lifecycle, and independent Evidence/Provenance authorization. For partial-scope projection isolation (`#1191` Option C / Issue #3101), every `MemoryVersion` or projection cache key MUST additionally bind `projection_kind` (`CANONICAL` or `PARTIAL_SCOPE_PROJECTION`) and, for `PARTIAL_SCOPE_PROJECTION`, `authorized_scope_fingerprint`, forbidding canonical aliasing (`CACHE_KEY_PROJECTION_ALIASING`) or cross-dimension reuse (`CACHE_KEY_AUTHORIZATION_DIMENSION_MISMATCH`) — see the full invalidation and derivation rules at the end of §8 (line 117) and `09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md`.
## 8. Invalidation and Forget — INT-P0-03
Forget is a logical access barrier before asynchronous physical cleanup. When D publishes a durable Forget fence:
1. Observe the durable D ForgetFence reference/generation and mark every covered target/descendant unreadable. Only D advances ForgetFenceGeneration; F advances only its own local invalidation generation.
2. Block candidate generation and cache return for the target immediately, including in-flight results.
3. Remove or quarantine target references/materialized data from all affected Working Sets.
4. Cancel or mark stale in-flight retrieval/activation tasks; before response/G handoff recheck fence.
5. Invalidate hot-memory, entity, query and index-derived cache entries; if physical purge is delayed, deny reads by fence.
6. Persist invalidation progress and report per-target status; do not claim global physical erasure from Runtime.
7. Rebuild/index replay must consult canonical Forget state and tombstones so forgotten content cannot resurrect.

Runtime does not own Forget completion. It reports suppression, cache/Working Set invalidation and residual status to I. Tombstone retention is governed by I/D and must not preserve forgotten content beyond policy.

Lost notifications, duplicates, and recovery: D fence/target state and I PermissionEpoch/revocation state are authoritative and every read revalidates. Same owner namespace+operation/event ID+target digest is idempotent; a changed digest under the same idempotency identity is a conflict; retries never restore content or regress tombstones. Lost/gapped checkpoints or unavailable authority quarantine affected namespaces until contiguous replay from a verified snapshot base; never reset directly to “latest”. Reconnect order: authenticate → obtain I PermissionEpoch → obtain D ForgetFence → reconcile G Context target/delivery → invalidate old Working Set → restore only independently reauthorized, non-fenced exact versions; restore-first/clean-later is forbidden. I owns TargetId/sealed closed-world inventory; F only reports per-index/partition watermark, coverage/schema, suppression/invalidation checkpoint, scope/lineage digest and local residual status, and never creates TargetId or confirms I's global target/component.

**Partial-Scope Projection Cache-Key Isolation (`#1191` Option C / Issue #3101):** Every cache key for a `MemoryVersion` or projection entry MUST also bind `projection_kind` (`CANONICAL` or `PARTIAL_SCOPE_PROJECTION`) and, when `projection_kind` is `PARTIAL_SCOPE_PROJECTION`, `authorized_scope_fingerprint` (canonical digest covering every dimension that affects authorized visible membership — at least authenticated `Principal`/`tenant`, resolved ownership/applicability `Scope`, `action`, `audience`, `purpose`, `policy version`, and `(policy_domain, issuer, PermissionEpoch)` per `09-security-governance/scope-and-revocation-policy.md` §1/§4.2). A `PARTIAL_SCOPE_PROJECTION` entry MUST NOT populate, overwrite, or alias a `CANONICAL` cache slot (reject aliasing with `CACHE_KEY_PROJECTION_ALIASING`), MUST NOT be reused across differing `action`, `audience`, or `purpose` (reject with `CACHE_KEY_AUTHORIZATION_DIMENSION_MISMATCH`), and its `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs` MUST be derived strictly from the I-authorized `claim_revision_refs` subset rather than copied from canonical arrays. On any `(policy_domain, issuer)` `PermissionEpoch` advancement or resynchronization expiry (`PERMISSION_EPOCH_RESYNC_FAILED`), all affected `PARTIAL_SCOPE_PROJECTION` cache entries MUST be invalidated immediately per `09-security-governance/partial-scope-projection-cache-and-read-port-isolation-contract.md`.

## 9. Permission Revocation
On I `PermissionEpoch` revocation change, affected entries become unreadable immediately, even if physical eviction is asynchronous. Revalidate before returning cache hit, before Working Set reuse, before evidence dereference and before G handoff. If current I `PermissionEpoch` cannot be obtained, fail closed. Revocation may be narrower than a whole session; invalidation identifies affected principal/scope/resource dimensions.

## 10. Memory Version Change / Lifecycle
A new canonical version invalidates exact-version hot entries and query results dependent on the old version. Old immutable versions may remain accessible only if canonical policy permits historical reads. Lifecycle transition (superseded, retracted, archived, forgotten) invalidates derived recommendations; Forget is always suppressive. Index generation changes invalidate or age out index-dependent query entries.

## 11. TTL, Scan-Resistant Eviction, and Stampede Prevention (SR15-04)
TTL is an optimization bound, not a substitute for revocation or Forget. Use separate candidate TTLs by cache family and sensitivity; numeric TTLs remain TO_VALIDATE.
### Scan-Resistant Capacity Eviction (`S3-FIFO` / `W-TinyLFU`)
Runtime Working Set and shared partitioned caches MUST default to a scan-resistant eviction policy: **S3-FIFO** (small probation FIFO queue, main FIFO queue, and ghost queue; Yang et al., SOSP '23) or an equivalent **W-TinyLFU** (Einziger et al., arXiv:1512.00727) admission/eviction policy. Naive LRU MUST NOT be used as the default Working Set eviction policy because one-shot full-table scans evict hot working sets under constrained edge memory (`48 MiB` Edge-Mobile / `256 MiB` Edge-Desktop / `1 GiB` Server). Eviction MUST NEVER evict authoritative data because none is owned here; on eviction, correctness falls back to authorized source reads. Working Set MUST enforce strict per-session and global byte/entry limits aligned with the active hardware tier cap and four-state FSM in `runtime-scheduling.md`.
### Cache Stampede Prevention (`XFetch` + `tenant+key`-Isolated Single-Flight)
To prevent synchronized expiration avalanches on hot keys:
- **XFetch probabilistic early recomputation (Vattani et al., VLDB '15)**: For hot expiring cache entries, Runtime SHOULD trigger asynchronous probabilistic early refresh when `time_now - delta * beta * ln(rand()) >= expiry` (where `delta` is the last recomputation cost and `beta` is a policy-bounded multiplier), subject to active authorization and `ResourceBudgetCoordinator` FSM state (background XFetch refreshes MUST be suspended in `S2_THROTTLED`/`S3_EMERGENCY`).
- **`tenant+key`-isolated Single-Flight**: Concurrent misses for the same cache key MUST be coalesced via Single-Flight strictly partitioned by `(tenant/principal, normalized_scope_digest, environment_scope_id, I PermissionEpoch, D ForgetFenceGeneration/ForgetFenceCursor, full_cache_key)`. Single-Flight MUST NOT share in-flight fills across tenants, scopes, environments, permission epochs, or Forget fences. Cancellation of one waiter MUST NOT cancel shared work still needed by other authorized waiters; every waiter MUST independently revalidate I `PermissionEpoch` and D `ForgetFence` before receiving the result.
- Every XFetch refresh and Single-Flight fill MUST pass the formal **Cache Fill Publication Gate (§20)** before becoming visible.

## 12. Failure Handling
Invalidation event loss is repaired through I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor` revalidation on every read. Cache service failure degrades to uncached retrieval. Stale cache entry is discarded, not returned with warning if it could disclose forbidden data. Session identity mismatch or scope ambiguity clears access. Partial invalidation status is observable and fail-closed for affected targets.

Cache Miss: no entry exists for the complete key and a normal authorized source read is permitted. Stale Entry: an entry exists but authorization/fence/scope/version/watermark/schema/session/environment is outdated, mismatched, incomplete, or unverifiable; drop/quarantine it and never serve it. If D/I authority is unavailable, never downgrade stale to miss. TTL is only an optimization; F-local invalidation proves neither global completion nor physical erasure.

## 13. Performance Budget
Bound memory by per-session bytes/entries, global cache bytes (respecting `runtime-scheduling.md` §6 hardware tier caps: `48 MiB` / `256 MiB` / `1 GiB`), entry size, query cardinality, and in-flight Single-Flight fills. Avoid caching large Evidence payloads. CPU spent hashing keys and validating I `PermissionEpoch` plus D `ForgetFenceGeneration`/`ForgetFenceCursor` is measured; RAM is budgeted; disk cache is optional and encrypted/partitioned under I policy; GPU memory is not used for Runtime cache. Per-family TTLs remain TO_VALIDATE within the Phase 1 finite positive bounds below.

### Phase 1 Finite Positive Cache & TTL Bounds (Local-First 12–16 GB RAM/VRAM; Refs #3912)
All Working Set byte/entry quotas, Single-Flight in-flight fill limits, and per-family cache TTLs MUST be validated at config admission as **strictly finite positive values (`> 0` and bounded by a finite ceiling)**; `0`, negative values, `NaN`/`Inf`, or unbounded/infinite defaults MUST be rejected fail-closed (TTL remains an optimization bound only and never replaces `I PermissionEpoch` or `D ForgetFence`):
- **Per-Family TTL Bounds (Cacheable Entries Only)**: `cache_ttl_s > 0` with a finite Phase 1 ceiling (`1 s .. 3600 s` by family sensitivity). `RESTRICTED` and `SECRET` classified objects MUST NOT use `cache_ttl_s = 0`; they MUST enforce explicit `cache_bypass = true` (`NO_CACHE`, aligned with `SR19-03` §3) so `cache_ttl_s = 0` remains fail-closed rejected at config admission.
- **Working Set & Single-Flight Bounds**: `working_set_max_bytes > 0` and `max_inflight_fills > 0` (strictly capped within §6 tier ceilings `48 MiB / 256 MiB / 1 GiB`).

## 14. Observability
Metrics: hit/miss/eviction by cache family, S3-FIFO/W-TinyLFU probation-vs-main eviction rates, XFetch early-refresh count, Single-Flight coalescing ratio and origin read amplification, invalidation lag, stale-entry suppression, publication-gate rejections, Working Set size/age, per-session quota pressure, invalidation failures, cache rebuild, and I `PermissionEpoch` or D `ForgetFenceGeneration`/`ForgetFenceCursor` mismatch. Never expose unauthorized object counts or content. Audit Forget/revocation invalidation state transitions with correlation IDs and policy-safe resource refs.

## 15. Interfaces
D supplies canonical version/lifecycle, canonical commit, and sole authoritative ForgetFence. E supplies derived-index generation/projection/publication events. F consumes D/I state and maintains local IndexWatermark/invalidation generation. I supplies authorization, PermissionEpoch, revocation, and global Forget policy/completion, not D Fence issuance. G owns ContextVersion; Runtime Scheduler (`ResourceBudgetCoordinator`) controls session teardown, FSM memory shrinkage, and cancellation. Event payloads require resource/scope refs, I `PermissionEpoch`, D `ForgetFenceGeneration`/`ForgetFenceCursor`, generation, idempotency, schema version, and retry semantics.

## 16. Test Scenarios and Falsifiable CI Gates (SR15-04)
Standard scenarios: Cross-session and cross-environment key collision; same query under different principal/I `PermissionEpoch`; permission revoked after cache fill; Forget while query is in flight; cache service down; invalidation event lost but I `PermissionEpoch` or D `ForgetFenceGeneration`/`ForgetFenceCursor` advanced; Memory version changed; stale index cache after rebuild; session close; capacity eviction; no forgotten memory reappears after index rebuild/replay.
Tests MUST also cover duplicate invalidation idempotency/conflict, lost notifications, checkpoint-gap quarantine, snapshot+contiguous replay, reconnect ordering, Cache Miss/Stale Entry distinction, TargetId ownership/reporting boundary, and T1-check/T2-advance/T3-publish rejection at the Cache Fill Publication Gate (§20).
### Gate-SR15-04-B (Scan Pollution and Cache Stampede Stress Gate)
CI stress tests MUST inject a `10x` working-set one-shot full-table scan and `200` concurrent hot-key expirations, and MUST assert:
1. Under S3-FIFO (or equivalent W-TinyLFU), hot working-set hit-rate degradation remains strictly `< 5%`.
2. Under `tenant+key`-isolated Single-Flight + XFetch, origin read amplification remains `<= 1.05x` with zero cross-tenant or cross-epoch sharing.
### Gate-SR15-04-C (Bilingual Security Clause Integrity Gate)
CI checks MUST assert that `docs/zh-CN/05-memory-runtime/working-set-and-cache.md` contains the complete zh-CN equivalent of the §7 protected key/namespace multi-tenant/context/watermark/version binding security paragraph, and that **Cache Fill Publication Gate** resides in a formal normative contract section (§20) rather than under `## 18. Open Questions`.

## 17. Dependencies
D canonical version/lifecycle/Forget identifiers; E index generation and rebuild feed; G Context read-only hints; H authenticated session identity; I `PermissionEpoch`/revocation/Forget contract and storage protection; `runtime-scheduling.md` (`ResourceBudgetCoordinator` hardware tier caps and four-state FSM).

## 18. Open Questions
OPEN: I `PermissionEpoch` scope and propagation SLA; D/E Forget tombstone format and retention; G's minimal context summary; H session identity semantics. CANDIDATE: in-memory per-session Working Set + shared but strictly partitioned read-through caches. TO_VALIDATE: per-family TTLs, XFetch `beta` calibration, and hit-rate benefit on target hardware.

## 19. Routing / Scheduling
Working Set admission occurs only after request authorization and session binding. Retrieval may populate it only with candidates that passed Scope-before-Candidate and canonical/Forget revalidation. Scheduler (`ResourceBudgetCoordinator`) enforces per-session/global entry and byte budgets before insertion, prioritizes interactive work over background warming, suspends background XFetch refreshes in `S2_THROTTLED`/`S3_EMERGENCY`, and cancels fills on session close, revocation, or Forget. Cache fills are coalesced via Single-Flight only when the complete authorization/freshness key matches; otherwise requests execute in isolated namespaces.
## 20. Cache Fill Publication Gate (Formal Normative Contract)
Immediately before publishing any cache fill (including Single-Flight fills and XFetch early refreshes, after source read/materialization and before the entry becomes visible or reusable), F MUST revalidate the current I `PermissionEpoch` through I and the current D `ForgetFenceGeneration`/`ForgetFenceCursor` through D. If either value has advanced, the target/lineage is covered by the fence, either authority is unavailable, or the result cannot be authoritatively verified, F MUST discard the fill and fail closed; it MUST NOT publish, expose, or later reuse the entry. A prior read-time check, cancellation, notification, or F-local invalidation is not a substitute for this publication-time check. Publication MUST use an authoritative-version-bound conditional/linearizable publication boundary: the validated I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor` are bound to the atomic visibility transition. If either authority advances between validation and externally visible publication (T1 check -> T2 advance -> T3 publish), or an atomic condition cannot be established, F MUST **directly discard** the staged entry, reject publication, and fail closed; a separate check followed by an unconditional publish is forbidden. **No Unbounded Retry**: on any atomic publication conflict, F MUST NOT perform unbounded retries (`publication_retry_on_conflict = 0` on the stale staged payload); any subsequent read must issue a fresh, independently authorized source read under `ResourceBudgetCoordinator` limits.
## 21. Primary External References
- Yang et al., *FIFO Queues are All You Need for Cache Eviction (SOSP '23, S3-FIFO)* (`https://www.cs.cmu.edu/~rvinayak/papers/s3-fifo-sosp-2023-fifo-queues-are-all-you-need-for-cache-eviction.pdf`).
- Einziger et al., *TinyLFU: A Highly Efficient Cache Admission Policy (arXiv:1512.00727)* (`https://arxiv.org/pdf/1512.00727`).
- Vattani et al., *Optimal Probabilistic Cache Stampede Prevention (VLDB '15, XFetch)* (`https://cseweb.ucsd.edu/~avattani/papers/cache_stampede.pdf`).

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## Normative Reference: Fence-Aware Runtime Convergence (#3121)

- **Authoritative Contract**: [`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) ([Chinese Mirror](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md))
- **Mandatory Invariants**: 6-state bounded-retry pipeline (`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`), monotonic `(fence_epoch, watermark)`, cache read/backfill anti-resurrection (`entry.fence_epoch >= resolved_fence_epoch`), deterministic tie-breaker `(score_desc, memory_id_asc, version_seq_desc)`, and fail-closed `#3116` error codes (`WATERMARK_UNAVAILABLE`, `STALE_FENCE`, `NOT_FOUND_OR_DENIED`, `AUTH_FAILED`; no silent `[]`).
- **Applies To**: `docs/en/05-memory-runtime/working-set-and-cache.md` (mirror of `05-memory-runtime/working-set-and-cache.md`)
<!-- END:3121_NORMATIVE_POINTER -->
