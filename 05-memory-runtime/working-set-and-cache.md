---
document_metadata:
  domain: memory-runtime
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "28739032a4b241e1f40299a08d08e8ea1651a5ec264c871e4173072a23a05463"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-140/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-26"
      last_verification_note: "Source blob provenance and mirror pairing were checked; semantic parity was reviewed at heading and cross-reference level only."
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
    canonical_status: Canonical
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
    source: null
    en: "docs/en/05-memory-runtime/working-set-and-cache.md"
    zh-CN: "docs/zh-CN/05-memory-runtime/working-set-and-cache.md"
---
# Runtime Working Set and Cache
**Owner:** Session F — MR-03  
**Status:** DECIDED authority/isolation semantics; CANDIDATE cache topology; TO_VALIDATE sizing/TTL.
## 1. Purpose
Define bounded, disposable runtime-local state that accelerates Recall without becoming Canonical Memory or bypassing Scope, Permission, Forget or version checks.

## 2. Scope
Owns Runtime Working Set, session isolation, hot-memory/entity/query/index caches, key construction, invalidation, TTL, capacity eviction and cache observability. Does not own canonical persistence, index publication, Context Version, Agent Planning State, global authorization policy or physical deletion.

## 3. Responsibilities / Non-Responsibilities
Working Set is a bounded set of active references and optionally authorized materialized snippets used during a Runtime Session. It is not the full memory database, durable user profile, Context, or Agent plan. Cache is an optimization only: cache miss must preserve correctness; cache hit must not weaken correctness.

### Typed authority boundary
D is the sole logical ForgetFence issuer and canonical-commit authority; only D issues/advances `ForgetFenceGeneration`/`ForgetFenceCursor`. I owns authorization, `PermissionEpoch`, revocation, and global Forget policy/completion, and MUST NOT issue/advance D's fence. E owns compilation and derived-index projection/publication. F only consumes D/I authority and maintains local `IndexWatermark` and `runtime-local invalidation generation`. G alone owns `ContextVersion`. These are opaque owner/domain-scoped strong types: cross-type/authority comparison, conversion, increment, or substitution MUST NOT occur. Before cache reads, candidate admission, activation output, queue dequeue, final serialization, and G handoff, F MUST revalidate current I PermissionEpoch and D ForgetFence through their respective authorities; notifications, cancellation, eviction, and local invalidation are optimizations, never safety proof.

## 4. Inputs / Outputs
Inputs: RuntimeSession trusted identity/scopes, exact Memory Version refs, authorized candidate/evidence metadata, I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor`, index watermarks, canonical change events and invalidation events. Outputs: authorized cache hit or miss; Working Set snapshot for the same session; invalidation/eviction events; metrics. No cache API returns unvalidated protected content.

## 5. Data Model
WorkingSet: runtime_session_id, session_generation, principal_ref, normalized_scope_digest, environment_scope_id, permission_epoch_ref + policy_domain/issuer, F-local scope_invalidation_generation / scope_generation_vector (partitioned by canonical ScopeRef / normalized_scope_digest; lookup-key dimension), validation watermark metadata (forget_fence_ref + observed_d_fence_generation; never a lookup-key dimension), entries[], byte/entry budget, created_at, expires_at.

WorkingSetEntry: memory_id, memory_version_id, scope_digest, permission_epoch_ref, validation watermark metadata (forget_fence_ref + observed_d_fence_generation; non-key), source_index_partition/generation where applicable, lifecycle snapshot, provenance refs / evidence_refs, optional bounded rendering, inserted_at, last_accessed_at, expiry, F-local scope_invalidation_generation. Store references preferentially; materialized content is optional and separately access-controlled.

Cache families:
- Hot Memory Cache: exact Memory Version metadata/rendering; lookup key includes memory_id + version_id + scope/auth epochs + F-local scope_invalidation_generation (never D's global forget_fence_generation); entry stores forget_fence_ref + observed_d_fence_generation as validation watermark metadata.
- Entity Cache: canonical entity identity/profile version and authorized aliases; lookup key includes entity scope, policy epochs, and F-local scope_invalidation_generation (never D's global forget_fence_generation); entry stores forget_fence_ref + observed_d_fence_generation as validation watermark metadata.
- Query Cache: lookup key binds query fingerprint + principal/scope/environment + I PermissionEpoch + F-local scope_invalidation_generation / scope_generation_vector (partitioned by canonical ScopeRef / normalized_scope_digest; global D forget_fence_generation is forbidden in lookup keys) + retrieval config + index watermarks + consistency fence; entry stores forget_fence_ref + observed_d_fence_generation as validation watermark metadata.
- Index Cache: backend-local posting/vector/graph/temporal pages; must be physically partitioned or enforce safe scoped access semantics.

## 6. Session Isolation
Each Runtime Session has its own Working Set namespace. No implicit sharing across Agent, Agent Instance, Task, Session or Environment. Cross-session reuse is permitted only in lower-level caches when the key fully partitions principal, scopes, environment, permission epoch and scope/partition invalidation generation (with independent D Forget fence validation) and exact versions, and every read is reauthorized. Session close destroys the Working Set namespace or makes it unreachable pending bounded cleanup.

## 7. Cache Key
A cache lookup key must bind every dimension that can change visibility or semantics while isolating invalidation blast radius by Scope:
- authenticated principal/tenant;
- ownership and applicability Scope set (canonical sorted IDs, not display names);
- Agent/instance/session/task/environment dimensions as required;
- I PermissionEpoch reference plus its policy-domain/issuer binding (opaque; validated only by I);
- F-local Scope/partition invalidation generation (`scope_invalidation_generation` / `scope_generation_vector`, partitioned by canonical `ScopeRef` / `normalized_scope_digest`); D's globally monotonic `forget_fence_generation` MUST NOT be encoded directly into cross-Scope shared cache lookup keys or WorkingSet lookup keys (to prevent single-Scope Forget from triggering a global cache avalanche);
- exact Memory/Entity version or index generation/watermark;
- normalized query fingerprint and filters;
- retrieval/activation policy configuration version;
- temporal bucket where time changes validity;
- evidence access class where evidence is cached.

D's `forget_fence_ref` + `observed_d_fence_generation` and applicable target/lineage coverage (opaque; validated only by D) MUST be retained as **entry/WorkingSet validation watermark metadata** rather than lookup-key dimensions.

If any required dimension is unavailable, do not cache the protected result. A cache key is not itself authorization; every hit revalidates I PermissionEpoch, D fence/lifecycle, and independent Evidence/Provenance authorization.
## 8. Invalidation and Forget — INT-P0-03
Forget is a logical access barrier before asynchronous physical cleanup. When D publishes a durable Forget fence:
1. Observe the durable D ForgetFence reference/generation and mark every covered target/descendant unreadable. Only D advances global `d_fence_generation` (`ForgetFenceGeneration`); F advances only its own F-local `scope_invalidation_generation` for affected Scopes (including every covering Scope of a multi-Scope memory), leaving unrelated Scopes untouched (zero cross-Scope cache avalanche).
2. Block candidate generation and cache return for the target immediately, including in-flight results.
3. Remove or quarantine target references/materialized data from all affected Working Sets, and logically invalidate the entire Query Cache partition for every affected Scope (preventing result-count or ranking side channels).
4. Cancel or mark stale in-flight retrieval/activation tasks and in-flight fills for affected Scopes/targets; before response/G handoff recheck fence.
5. Invalidate hot-memory, entity, query and index-derived cache entries in affected Scopes; if physical purge is delayed, deny reads by fence.
6. Persist invalidation progress and report per-target status; do not claim global physical erasure from Runtime.
7. Rebuild/index replay must consult canonical Forget state and tombstones so forgotten content cannot resurrect.

Zero-leak hit validation state machine:
- **O(1) fast path:** If global `d_fence_generation` has not advanced past the entry/WorkingSet `observed_d_fence_generation` and `I PermissionEpoch` is valid, allow the hit in O(1).
- **Global fence advanced (Scoped isolation):** When global `d_fence_generation` advances, advance `scope_invalidation_generation` only for affected Scopes (including all covering Scopes of multi-Scope memories)—logically invalidating Query Cache for those Scopes to prevent count/ranking side channels, evicting/quarantining affected WorkingSet/Hot/Entity entries, and canceling matching in-flight fills—while unrelated Scopes keep their generation with zero cache avalanche.
- **Targeted revalidation & watermark advance:** On hit when `observed_d_fence_generation` lags the current global `d_fence_generation`, execute independent D target/lineage Forget fence validation against the entry's `memory_id`, `memory_version_id`, and all bound `provenance`/`evidence_refs`; advance the local `observed_d_fence_generation` watermark only after all checks pass (otherwise drop/quarantine and deny).
- **Authority/checkpoint fail-closed:** If D or I authority is unreachable or a checkpoint gap is detected, fail closed and quarantine affected namespaces; never downgrade a stale entry into a valid hit.

Runtime does not own Forget completion. It reports suppression, cache/Working Set invalidation and residual status to I. Tombstone retention is governed by I/D and must not preserve forgotten content beyond policy.

Lost notifications, duplicates, and recovery: D fence/target state and I PermissionEpoch/revocation state are authoritative and every read revalidates. Same owner namespace+operation/event ID+target digest is idempotent; a changed digest under the same idempotency identity is a conflict; retries never restore content or regress tombstones. Lost/gapped checkpoints or unavailable authority quarantine affected namespaces until contiguous replay from a verified snapshot base; never reset directly to “latest”. Reconnect order: authenticate → obtain I PermissionEpoch → obtain D ForgetFence → reconcile G Context target/delivery → invalidate old Working Set → restore only independently reauthorized, non-fenced exact versions; restore-first/clean-later is forbidden. I owns TargetId/sealed closed-world inventory; F only reports per-index/partition watermark, coverage/schema, suppression/invalidation checkpoint, scope/lineage digest and local residual status, and never creates TargetId or confirms I's global target/component.

## 9. Permission Revocation
On I `PermissionEpoch` revocation change, affected entries become unreadable immediately, even if physical eviction is asynchronous. Revalidate before returning cache hit, before Working Set reuse, before evidence dereference and before G handoff. If current I `PermissionEpoch` cannot be obtained, fail closed. Revocation may be narrower than a whole session; invalidation identifies affected principal/scope/resource dimensions.

## 10. Memory Version Change / Lifecycle
A new canonical version invalidates exact-version hot entries and query results dependent on the old version. Old immutable versions may remain accessible only if canonical policy permits historical reads. Lifecycle transition (superseded, retracted, archived, forgotten) invalidates derived recommendations; Forget is always suppressive. Index generation changes invalidate or age out index-dependent query entries.

## 11. TTL and Capacity Eviction
TTL is an optimization bound, not a substitute for revocation or Forget. Use separate candidate TTLs by cache family and sensitivity; all are CANDIDATE/TO_VALIDATE. Capacity eviction may use LRU/LFU/segmented policy, but must never evict authoritative data because none is owned here. On eviction, correctness falls back to authorized source reads. Working Set has strict per-session and global byte/entry limits with admission control.

## 12. Failure Handling
Invalidation event loss is repaired through I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor` revalidation on every read. Cache service failure degrades to uncached retrieval. Stale cache entry is discarded, not returned with warning if it could disclose forbidden data. Session identity mismatch or scope ambiguity clears access. Partial invalidation status is observable and fail-closed for affected targets.

Cache Miss: no entry exists for the complete key and a normal authorized source read is permitted. Stale Entry: an entry exists but authorization/fence/scope/version/watermark/schema/session/environment is outdated, mismatched, incomplete, or unverifiable; drop/quarantine it and never serve it. If D/I authority is unavailable, never downgrade stale to miss. TTL is only an optimization; F-local invalidation proves neither global completion nor physical erasure.

## 13. Performance Budget
Bound memory by per-session bytes/entries, global cache bytes, entry size, query cardinality, and in-flight fills. Avoid caching large Evidence payloads. CPU spent hashing keys and validating I `PermissionEpoch` plus D `ForgetFenceGeneration`/`ForgetFenceCursor` is measured; RAM is budgeted; disk cache is optional and encrypted/partitioned under I policy; GPU memory is not used for Runtime cache. Numeric limits/TTL are TO_VALIDATE.

## 14. Observability
Metrics: hit/miss/eviction by cache family, invalidation lag, stale-entry suppression, Working Set size/age, per-session quota pressure, invalidation failures, cache rebuild, and I `PermissionEpoch` or D `ForgetFenceGeneration`/`ForgetFenceCursor` mismatch. Never expose unauthorized object counts or content. Audit Forget/revocation invalidation state transitions with correlation IDs and policy-safe resource refs.

## 15. Interfaces
D supplies canonical version/lifecycle, canonical commit and sole authoritative ForgetFence. E supplies derived-index generation/projection/publication events. F consumes D/I state and maintains local IndexWatermark/invalidation generation. I supplies authorization, PermissionEpoch, revocation and global Forget policy/completion, not D Fence issuance. G owns ContextVersion; Runtime Scheduler controls session teardown/cancellation. Event payloads require resource/scope refs, I `PermissionEpoch`, D `ForgetFenceGeneration`/`ForgetFenceCursor`, generation, idempotency, schema version and retry semantics.

## 16. Test Scenarios
Cross-session and cross-environment key collision; same query under different principal/I `PermissionEpoch`; permission revoked after cache fill; Forget while query is in flight; cache service down; invalidation event lost but I `PermissionEpoch` or D `ForgetFenceGeneration`/`ForgetFenceCursor` advanced; Memory version changed; stale index cache after rebuild; session close; capacity eviction; no forgotten memory reappears after index rebuild/replay.
Tests MUST also cover duplicate invalidation idempotency/conflict, lost notifications, checkpoint-gap quarantine, snapshot+contiguous replay, reconnect ordering, Cache Miss/Stale Entry distinction, and TargetId ownership/reporting boundary.

## 17. Dependencies
D canonical version/lifecycle/Forget identifiers; E index generation and rebuild feed; G Context read-only hints; H authenticated session identity; I I `PermissionEpoch`/revocation/Forget contract and storage protection.

## 18. Open Questions
OPEN: I `PermissionEpoch` scope and propagation SLA; D/E Forget tombstone format and retention; G's minimal context summary; H session identity semantics. CANDIDATE: in-memory per-session Working Set + shared but strictly partitioned read-through caches. TO_VALIDATE: TTL, eviction algorithm, memory limits and hit-rate benefit on target hardware.

### Cache Fill Publication Gate

Immediately before publishing a cache fill (after source read/materialization and before the entry becomes visible or reusable), F MUST revalidate the current I `PermissionEpoch` through I and the current D `ForgetFenceGeneration`/`ForgetFenceCursor` through D. If either value has advanced, the target/lineage is covered by the fence, either authority is unavailable, or the result cannot be authoritatively verified, F MUST discard the fill and fail closed; it MUST NOT publish, expose, or later reuse the entry. A prior read-time check, cancellation, notification, or F-local invalidation is not a substitute for this publication-time check. Publication MUST use an authoritative-version-bound conditional/linearizable publication boundary: the validated I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor` are bound to the atomic visibility transition. If either authority advances between validation and externally visible publication (T1 check → T2 advance → T3 publish), or an atomic condition cannot be established, F MUST reject publication, quarantine or discard the staged entry, and fail closed; a separate check followed by an unconditional publish is forbidden.

## 19. Routing / Scheduling
Working Set admission occurs only after request authorization and session binding. Retrieval may populate it only with candidates that passed Scope-before-Candidate and canonical/Forget revalidation. Scheduler enforces per-session/global entry and byte budgets before insertion, prioritizes interactive work over background warming, and cancels fills on session close, revocation or Forget. Cache fills are coalesced only when the complete authorization/freshness key matches; otherwise requests execute in isolated namespaces.
