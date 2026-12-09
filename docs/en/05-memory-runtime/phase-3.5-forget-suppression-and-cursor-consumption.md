---
document_metadata:
  domain: "memory-runtime"
  role: "design-specification"
  steward: "Owner F"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Design contract only; implementation conformance and acceptance tests remain unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Phase 3.5 — Forget Suppression and Typed Cursor Consumption Contract"
    canonical_scope_id: "memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md"
    en: "docs/en/05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md"
    zh-CN: "docs/zh-CN/05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md"
---

- Source: [Canonical specification](../../../05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md)
- Source revision: 8c1b9c2cea1adaea23241f16ceead3935f0ffd4b

# Phase 3.5 — Forget Suppression and Typed Cursor Consumption Contract

## 1. Identity, provenance, and status

- Domain: Memory Runtime (05-memory-runtime), Owner F.
- Contract class: normative consumer-side architecture specification; design review pending.
- Issue: Layer-05 #3095 and the missing Phase 3.5 Runtime consumer contract.
- Baseline: 3bb398e6f0df16377dda100061e5544ecfb274d5.
- Status: newly authored by Owner F from currently available authoritative contracts. Implementation conformance, callable schemas, and cross-module integration remain unverified.

### 1.1 GAP-01 provenance and non-reconstruction declaration

`docs/governance/documentation-gaps.md` now records GAP-01 as `RESOLVED (Re-authored Normative Specification)`: this PR synchronously publishes this newly authored canonical contract and its English/Chinese mirrors. The resolution does not claim to recover or reconstruct the unavailable historical original.

This is a new specification authored by Owner F from currently available authoritative contracts. It is not the recovered historical Phase 3.5 document, does not claim textual continuity with it, and does not claim to reconstruct unavailable historical requirements.

Grounding documents:
- 03-memory-brain/commit-cursor-semantics.md;
- 05-memory-runtime/runtime-overview.md;
- 05-memory-runtime/working-set-and-cache.md;
- 06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md;
- docs/governance/documentation-gaps.md.

This PR also updates `docs/governance/documentation-gaps.md` to close GAP-01 against this real, newly authored specification. `05-memory-runtime/runtime-overview.md` and its English/Chinese mirrors remain untouched because OPEN PRs #3046 and #3246 occupy those paths; zero-overlap is preserved.

### 1.2 Scope and non-goals

This contract defines how F consumes authoritative cursor, Forget Fence, and permission state; suppresses ineligible retrieval candidates; validates Working Set/cache use; publishes cache fills; and hands safe evidence to Layer-06 Context.

It does not make F an issuer of Forget Fence or CanonicalCommitCursor; define D's canonical cursor or Forget Fence wire schema; make IndexWatermark a Forget completion signal; authorize F to mutate Canonical Memory or Context; permit stale cache entries to become Cache Miss followed by stale fallback; or claim that a notification, timeout, cancellation, or local watermark proves currentness.

## 2. Single authority and typed data model

All cursor-like values are distinct types. Names, owners, scopes, and semantics are not interchangeable.

| Type | Authority | Meaning | Consumer rule |
|---|---|---|---|
| CanonicalCommitCursor | D | Position in canonical commit order | Use D-defined scope and comparison only |
| ForgetFenceCursor | D | Position in Forget Fence stream | Fence currentness and ordering only |
| ForgetFenceGeneration | D | Fence generation/version for a namespace | Verify exact namespace and generation |
| PermissionEpoch | I | Permission/authorization epoch | Revalidate before protected use/publication |
| IndexWatermark | F | Derived index projection progress | Projection completeness only |
| ContextVersion | G | Context state version | Follow G version and mutation rules |
| AggregateRevision | Declared aggregate owner | Aggregate-level revision | Preserve aggregate identity and semantics |
| LifecycleEventCursor | Declared lifecycle owner | Position in lifecycle event stream | Preserve stream identity and ordering |

### 2.1 No scalar folding

These types must not be collapsed into a generic integer, timestamp, “latest sequence,” or shared cursor abstraction that erases ownership and comparison domain.

No arithmetic, ordering, equality, max/min, or subtraction is valid across different cursor types unless the owning contract explicitly defines the operation for the exact same type and scope.

A transport envelope may carry multiple typed values together, but it must preserve each type, owner, scope, and version independently. Bundling is not conversion.

### 2.2 Comparison scope

Cursor comparison is valid only when operands share the required identity tuple:

(authority, epoch, tenant, shard/partition)

Additional namespace, stream, schema, or generation dimensions defined by the owner also participate. Cross-tenant, cross-shard, cross-partition, cross-authority, or cross-epoch values are incomparable unless the owner publishes an explicit mapping.

Incomparable does not mean behind, ahead, or equal. It is an unknown relation and fails closed wherever currentness or ordering is required.

### 2.3 IndexWatermark is not Forget proof

IndexWatermark proves only the F-owned projection position represented by the index. It does not prove that Forget committed; D Forget Fence is current; every fenced descendant was suppressed; a cache or Working Set was purged; I permissions remain valid; or Context accepted a safe handoff.

F must not infer Forget completion from an index watermark, successful rebuild, empty result set, or absence of a matching cache entry.

### 2.4 F authority prohibitions

F must not issue or advance ForgetFenceCursor or ForgetFenceGeneration; mint, repair, or advance CanonicalCommitCursor; decide D Fence currentness using local timestamps or index progress; mint or infer PermissionEpoch; write or advance ContextVersion; or reinterpret AggregateRevision/LifecycleEventCursor as canonical commit order.

F may persist its own projection watermark and derived-index generation, clearly labeled as F-owned state.

## 3. Ownership and cross-layer handoff matrix

| Layer / owner | Owns | Supplies to F | F must not do |
|---|---|---|---|
| D — Memory Brain / canonical lifecycle | Canonical commit cursor; Forget Fence cursor and generation | Typed, scoped currentness evidence | Reconstruct D state or claim its authority |
| I — Security / authorization | Permission policy and PermissionEpoch | Current authorization evidence | Infer permission from prior success or cache |
| E — index/source integration | Source integration and declared projection inputs | Source data and integration guarantees | Treat transport success as canonical commit |
| F — Memory Runtime | IndexWatermark, runtime suppression, disposable cache/Working Set | Safe candidates and projection evidence | Mutate upstream authority |
| G — Memory Context | ContextVersion and Context mutation | Context acceptance/version rules | Mutate Context from activation suggestion |

Handoff is evidence-bearing and directional. Each owner remains responsible for its own state and proof.

## 4. End-to-end Forget suppression pipeline

Suppression applies before a candidate can be returned, activated, cached, or handed to Context. A later stage cannot repair an earlier bypass by checking only local state.

### 4.1 Stage 0 — Scope resolution

Resolve tenant, namespace, shard/partition, principal, and requested object lineage. Reject ambiguous or missing scope before reading Working Set, cache, or index.

Scope remains stable throughout the operation. If any dimension changes, discard the in-flight result and restart under the new explicit scope.

### 4.2 Stage 1 — Retrieval preflight

Before querying an index or generating candidates, F obtains D-authoritative Forget Fence currentness evidence for the requested scope and I-authoritative permission evidence for the principal and operation.

Preflight verifies Fence authority identity and namespace; Fence cursor/generation and currentness proof; tenant and partition scope; permission decision and PermissionEpoch; and cursor comparability/freshness under the owning contract.

If D or I is unavailable, proof is missing, a cursor is incomparable, or currentness is unknown, F returns a typed fail-closed result and does not generate candidates.

### 4.3 Stage 2 — Candidate filtering

Every candidate is checked against applicable Forget Fence and permission evidence. Fenced objects and descendants are suppressed before ranking, scoring, activation recommendation, cache insertion, or response serialization.

Candidate lineage must be sufficient to evaluate the fence. Missing lineage is not evidence that an object is outside the fenced set.

### 4.4 Stage 3 — Working Set and cache hit

A cache hit is a data read, not proof of authorization or currentness. Before returning a Working Set/cache entry, F validates tenant, namespace, object lineage, source identity, permission epoch, and Forget Fence generation/currentness.

An entry that cannot be validated is not returned. A stale or fenced entry is invalidated or quarantined and the request fails closed. It is not reclassified as a benign miss and then served through a stale fallback path.

### 4.5 Stage 4 — Cache fill and publication

Cache fill is a publication operation. Validate against latest authority at the publication boundary, not only when the source query began.

Bind candidate/source identity and lineage; tenant and namespace; D Fence cursor/generation and currentness proof; I PermissionEpoch and authorization decision; F projection watermark and index generation; cache key and intended visibility scope.

Commit the fill only if all bound evidence remains current at the linearization point. Otherwise publish nothing and discard or recompute the candidate.

### 4.6 Stage 5 — ActivationRecommendation

ActivationRecommendation is a read-only recommendation derived from already eligible evidence. It must not mutate Context, write Canonical Memory, advance a cursor, or override D/I authority.

The recommendation carries provenance for downstream validation. Context mutation remains G-owned and requires G's own acceptance and version checks.

### 4.7 Stage 6 — Index rebuild and shadow publication

Index rebuild excludes fenced lineage from source snapshot and every delta. It consults D-owned Fence state at the relevant source boundary and revalidates before publication.

A shadow index is never a bypass around retrieval suppression. It remains isolated until source, Fence, permission, and projection checks pass. Rebuild success is not Forget completion.

## 5. Cache publication and TOCTOU elimination

### 5.1 Forbidden check-then-publish pattern

This sequence is unsafe:
1. Check Fence and PermissionEpoch.
2. Perform a potentially long source query or cache build.
3. Publish without rechecking authority.

D may advance Forget Fence, or I may advance PermissionEpoch, between steps 1 and 3. A pre-race check cannot authorize post-race publication.

### 5.2 Required atomic revalidation

Immediately before an entry becomes visible, validate the complete bound authority tuple and conditionally publish against the exact observed versions.

Validation and visibility transition share one linearization boundary or equivalent compare-and-swap/transactional protocol. If atomicity cannot be guaranteed, do not publish.

### 5.3 Concurrent invalidation

If Fence or permission update races with a fill: detect version change; fail the old fill; expose no partial entry; obtain fresh D/I evidence for retry; bound retry and scope; never publish silently under the old epoch.

### 5.4 Cache read revalidation

Cache reads independently revalidate currentness. Atomic fill success does not authorize indefinite reuse. Each read checks current D/I evidence or a separately approved lease protocol whose expiry, revocation, and linearization semantics are explicitly owned and documented.

No lease is implied by this contract.

## 6. Distinguish revocation, expiration, and stale entry

| Condition | Meaning | Required behavior | Forbidden fallback |
|---|---|---|---|
| Permission revocation | I no longer permits operation | Deny; invalidate affected entries/sessions as required | Reuse prior allow |
| Cache expiration | Entry exceeded freshness/retention lifetime | Treat as absent; fetch only through fresh authorized read | Extend expiry without validation |
| Stale Entry | Entry conflicts with newer source, Fence, permission, or scope evidence | Invalidate/quarantine and fail closed; record cause | Downgrade to Cache Miss and return old content |
| Fence advancement | D now suppresses object/lineage | Suppress before return; invalidate derived state | Trust index/cache watermark |
| Unknown currentness | Authority proof cannot be established | Deny; preserve diagnostic evidence | Assume unchanged |

Stale Entry differs semantically from expired entry. Expiration is a retention/freshness condition; staleness conflicts with current authority or source evidence.

A Cache Miss may trigger a new source read only after a new preflight. It must not reuse stale entry as fallback, resurrect a prior response, or copy stale content to a new cache key.

## 7. Typed cursor consumption rules

### 7.1 CanonicalCommitCursor

F consumes the D-issued cursor only for the exact canonical stream and scope, using D comparison and continuity rules. It does not infer commit order from event arrival time, index row IDs, or numeric casts.

### 7.2 ForgetFenceCursor and ForgetFenceGeneration

F treats both as D-owned Fence values. It validates namespace, generation, cursor scope, and required currentness proof. It does not synthesize a missing generation or assume a numerically large cursor is current.

### 7.3 PermissionEpoch

F binds I-issued epoch to principal, resource scope, and operation. An epoch change invalidates in-flight authorization assumptions and forces revalidation before return or publication.

### 7.4 IndexWatermark

F owns the projection watermark. It describes how far the derived index reflects its declared source stream. It is comparable only within its projection identity and source scope. It never substitutes for D or I proof.

### 7.5 ContextVersion

F treats ContextVersion as G-owned. An activation suggestion may carry the observed version, but G decides whether Context mutation is admissible. A stale ContextVersion causes G-side rejection or re-evaluation; F cannot advance it.

### 7.6 AggregateRevision and LifecycleEventCursor

These preserve their owning aggregate or lifecycle stream. Their ordering is not inferred from CanonicalCommitCursor or each other. Consumers use the owner's explicit relation and scope.

## 8. Layer-05 to Layer-06 handoff

F hands off only candidates that passed runtime suppression and authorization, with typed provenance and observed ContextVersion where relevant.

Handoff contains candidate identity/lineage; tenant and namespace; evidence provenance; typed cursor values with owners and scope; D Fence currentness evidence reference; I permission evidence reference; F IndexWatermark and index generation; observed G ContextVersion if used; and validation time or lease metadata only where owner-defined.

G remains sole authority for Context mutation and ContextVersion advancement. F must not convert a recommendation into a Context write or assume successful handoff means Context accepted it.

On failed handoff or unknown acceptance, F does not blindly replay a mutation. It queries G-owned outcome using defined idempotency/version contract or returns a typed unresolved result.

## 9. Fail-closed currentness matrix

| Condition | Retrieval | Cache hit | Cache fill | Activation | Context handoff |
|---|---|---|---|---|---|
| D Fence authority unavailable | Deny | Deny | Do not publish | No recommendation | No handoff |
| Fence currentness unknown | Deny | Deny | Do not publish | No recommendation | No handoff |
| Fence cursor incomparable | Deny | Deny | Do not publish | No recommendation | No handoff |
| Fence generation advanced | Re-filter | Invalidate affected entry | Revalidate; abort stale fill | Recompute eligibility | G gets revalidated evidence only |
| I permission unavailable | Deny | Deny | Do not publish | No recommendation | No handoff |
| PermissionEpoch changed | Reauthorize | Invalidate/recheck | Abort and reauthorize | Recompute | G rechecks its policy |
| Candidate lineage missing | Suppress | Do not return | Do not publish | No recommendation | No handoff |
| IndexWatermark behind | Apply sufficiency policy; deny if required | Do not claim current | No currentness claim | No recommendation if insufficient | No handoff |
| ContextVersion stale | Retrieval only if other checks pass | No Context mutation | No Context mutation | Suggestion remains read-only | G rejects/re-evaluates |
| Stale Entry found | Deny stale result | Invalidate/quarantine | Never copy stale value | Suppress | No stale evidence |
| Authority conflict | Deny | Deny | Do not publish | No recommendation | No handoff |

Fail-closed behavior is scoped to affected tenant, namespace, principal, and partition. The system may serve an independently proven-safe scope, but cannot widen a partial proof into a global currentness claim.

## 10. Observability and evidence

Structured evidence includes operation/request identity; tenant, namespace, shard/partition and principal scope using non-secret identifiers; authority owner and typed cursor kind; cursor scope and comparison result; Fence currentness and generation; permission decision and PermissionEpoch; F IndexWatermark and index generation; cache key identity without private payload; stale/expiration/revocation/conflict classification; publication linearization outcome; Layer-06 handoff result and G-owned outcome reference.

Metrics and logs are diagnostic only. They cannot replace D/I/G authority or become an implicit authorization cache. Secrets, tokens, cookies, raw private content, and sensitive payloads must not be logged.

## 11. Complexity and boundary constraints

The contract reduces ambiguity by keeping one owner per fact and one validation rule per boundary:
1. Keep each cursor strongly typed.
2. Preserve owner and scope with every cursor.
3. Do not create a universal cursor or global sequence.
4. Use one preflight contract for retrieval eligibility.
5. Revalidate at each publication boundary.
6. Keep expiration distinct from revocation and staleness.
7. Keep ActivationRecommendation read-only.
8. Keep Context mutation inside G.
9. Keep Forget Fence issuance/currentness inside D.
10. Keep permission policy/epoch inside I.
11. Keep IndexWatermark inside F.
12. Add no parallel Forget ledger or shadow authority.
13. Never convert unknown into success.
14. Never weaken currentness checks to improve availability.

## 12. Seven-question engineering gate

| Question | Required evidence |
|---|---|
| Q1: Who owns each fact? | D/I/E/F/G matrix; no F-issued upstream authority |
| Q2: Are types preserved? | Typed cursor definitions and same-scope comparability tests |
| Q3: Is suppression end-to-end? | Preflight, candidate, cache, activation, rebuild, and handoff checks |
| Q4: Is publication race-safe? | Atomic cache-fill revalidation and cutover tests |
| Q5: Are failure classes distinct? | Revocation, expiration, stale entry, unknown currentness matrix |
| Q6: Are boundaries minimal? | No duplicate ledger, generic cursor, or F-to-G mutation path |
| Q7: Is behavior verifiable? | Acceptance matrix with negative and race-condition assertions |

All seven answers require executable tests or authoritative contract references. A diagram or prose claim alone is not conformance evidence.

## 13. Acceptance and regression test matrix

These are requirements for follow-up implementation/integration. This documentation-only change does not claim they have run.

| ID | Scenario | Required assertion |
|---|---|---|
| FS-01 | D Fence unavailable at preflight | Retrieval and candidate generation fail closed |
| FS-02 | Fence currentness unknown/incomparable | No candidate, cache return, or handoff |
| FS-03 | Candidate lineage missing | Suppress candidate; absence is not unfenced proof |
| FS-04 | Fence advances during retrieval | Revalidate or discard before return |
| FS-05 | PermissionEpoch advances during retrieval | Reject old authorization; fresh I check required |
| FS-06 | Cache hit contains fenced lineage | Invalidate/quarantine; stale content never returned |
| FS-07 | Cache fill races with Fence advancement | Atomic revalidation aborts publication |
| FS-08 | Cache fill races with permission revocation | No entry visible under old PermissionEpoch |
| FS-09 | Stale Entry discovered | Never downgrade to Cache Miss with stale fallback |
| FS-10 | ActivationRecommendation produced | Read-only; no Context mutation |
| FS-11 | Rebuild encounters fenced lineage | Exclude fenced objects/descendants from snapshot and tail |
| FS-12 | IndexWatermark ahead but Fence proof missing | Do not infer Forget completion; fail closed |
| FS-13 | ContextVersion changes before handoff | G rejects/re-evaluates; F does not mutate Context |
| FS-14 | AggregateRevision and LifecycleEventCursor differ | No cross-type comparison or scalar folding |
| FS-15 | Duplicate/delayed notifications arrive | Re-read/validate authority; notification is not proof |
| FS-16 | Handoff acknowledgement unknown | No blind replay of non-idempotent Context mutation |

### 13.1 Test assertions

Every test records input types, owner, scope tuple, currentness evidence, expected suppression, cache visibility, and handoff behavior.

Tests assert forbidden data is absent from outputs and side effects, not merely that an error code was returned.

Concurrency tests should control ordering of Fence advancement, PermissionEpoch change, source completion, cache publication, and handoff acknowledgement. They must prove stale observation cannot authorize later publication.

## 14. Consumer conformance and handoff obligations

A conforming F implementation obtains D/I evidence from declared authority interfaces; validates type, scope, and comparability before use; suppresses fenced lineage before ranking/activation; revalidates Working Set/cache before return; atomically revalidates cache fills before visibility; excludes fenced lineage from rebuild snapshots/tails; emits read-only recommendations; hands evidence to G without mutating Context; and reports unknown outcomes without guessing.

A conforming G consumer independently validates received evidence under G's contract. F validation is necessary but does not transfer G authority or replace G final mutation checks.

## 15. Implementation handoff and non-goals

The follow-up implementation reads D, I, E, F, and G contracts before changing behavior. It preserves the existing memory-runtime crate boundary and creates no standalone lifecycle, activation, or retrieval crate.

The implementation report lists exact changed files, test commands, exit codes, test counts, and unresolved integration dependencies. Every production source file remains below 1,000 lines.

This document does not reconstruct historical *-v1 text and changes no runtime-overview file, source code, CI policy, or Work Item index. GAP-01 is resolved in this PR by the newly authored contract and the synchronized governance record.

## 16. Conformance checklist

- [ ] GAP-01 provenance explicit; no historical reconstruction claimed.
- [ ] D owns CanonicalCommitCursor and Forget Fence values.
- [ ] I owns PermissionEpoch and authorization.
- [ ] F owns only IndexWatermark and runtime projection behavior.
- [ ] G owns ContextVersion and Context mutation.
- [ ] AggregateRevision and LifecycleEventCursor remain distinct.
- [ ] Cross-scope and cross-type comparisons rejected.
- [ ] IndexWatermark never treated as Forget completion.
- [ ] Retrieval preflight fails closed.
- [ ] Working Set/cache hits revalidated.
- [ ] Cache fill atomically revalidated at publication.
- [ ] Stale Entry never downgraded to Cache Miss with stale fallback.
- [ ] ActivationRecommendation is read-only.
- [ ] Rebuild excludes fenced lineage from snapshot and tail.
- [ ] Layer-05 to Layer-06 handoff preserves evidence and G ownership.
- [ ] FS-01 through FS-16 have executable evidence.

## 17. Evidence references

- Baseline: 3bb398e6f0df16377dda100061e5544ecfb274d5.
- GAP-01 provenance: docs/governance/documentation-gaps.md.
- Canonical cursor semantics: 03-memory-brain/commit-cursor-semantics.md.
- Runtime integration: 05-memory-runtime/runtime-overview.md.
- Working Set/cache: 05-memory-runtime/working-set-and-cache.md.
- Context Fence currentness consumer contract: 06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md.
