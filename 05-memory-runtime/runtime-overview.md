---
designated_root: true
source_hierarchy_decision: OWNER_REPLACEMENT
replaces: "05-memory-runtime/README.md"
authority: "user-authorized operator (delegated by account owner), 2026-11-26"
retrieval_semantics_acceptance: F_ACCEPTS_RETRIEVAL_SEMANTICS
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
        value: "34c554a3c0aa9477d20c62a3d1c9e49adc6c594ebd985dd049aa79595aec57f0"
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
    canonical_scope: "Memory Runtime design specification: runtime-overview"
    canonical_scope_id: "memory-runtime/runtime-overview"
    canonical_scope_keywords:
      - "runtime-session"
      - "retrieval"
      - "activation"
      - "scheduling"
      - "working-set"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/05-memory-runtime/runtime-overview.md"
    zh-CN: "docs/zh-CN/05-memory-runtime/runtime-overview.md"
---
# Memory Runtime Overview

**Owner:** Session F — Memory Runtime  
**Status:** DECIDED for authority/safety boundaries; CANDIDATE for topology; TO_VALIDATE for numeric budgets.  
**Baseline:** main at e443b23f8a179ad12c163722ad93bc646fd3a80a.  
**Phase 3.5 dependency review:** D/E/I/G/H/C/B owner-branch contracts are present and were re-read at the exact heads historically recorded in `phase-3.5-forget-suppression-and-cursor-consumption.md` (unsubmitted and not restored; see [GAP-01](../docs/governance/documentation-gaps.md)). F's consumer semantics are DECIDED; callable cross-module schemas, Storage realization and runtime conformance remain OPEN. No wire schema is frozen by this document.

## 1. Purpose
Memory Runtime is the Brain's bounded online read/activation execution layer. It interprets Recall, authorizes scope, routes retrieval across canonical and derived representations, produces evidence-bearing candidates, recommends activation, and maintains disposable Working Sets/caches. It is not an Agent Runtime, planner, tool executor, canonical store, compiler, or Context Version authority. Default Recall is deterministic and does not synchronously invoke a large LLM.

## 2. Scope
Owns Runtime Session lifecycle, request-local execution state, the named **Memory Observer** subcomponent (D-9 / Issue `#1181`), query interpretation/routing, scope-filtered retrieval, candidate fusion/dedup/ranking, completeness/freshness semantics, activation recommendations, bounded Working Sets/caches, scheduling/admission/cancellation and read-path freshness checks. Memory Observer consumes normalized telemetry, observed state changes, retrieval/activation triggers, and freshness/uncertainty signals, and emits only bounded signals to F's ranking/activation path (transient interaction-time signals staying inside F/G) and to E's normal Event ingress route (durable memory-producing observations that would change canonical memory). It MUST NOT persist Events of its own authority, infer facts, mint canonical IDs, commit canonical Memory, mutate `ContextVersion`, or issue deliveries (red case: `observer_emits_no_canonical_write`).

Does not own canonical Memory/Claim/Entity/Relation identity, versions, lifecycle or authoritative Forget state (D); compilation and derived-index projection/publication (E); canonical commit authority and authoritative Forget state (D); ContextEntry mutation or Context Version (G); permission policy/global retention/audit (I); Agent planning, action selection, tool authorization or prompt policy.

## 3. Responsibilities / Non-Responsibilities
Runtime chooses which authorized memories are useful candidates and recommends activation. It cannot decide whether a Claim is true, settle a Conflict Set, promote a Claim, or declare a memory forgotten. It preserves disputed/retracted/superseded state for G. Canonical Memory is authoritative; indexes, caches and Working Sets are disposable projections. Results reference exact canonical Memory Versions and do not create memories.

### Typed authority boundary
D is the sole logical ForgetFence issuer and canonical-commit authority; only D issues/advances `ForgetFenceGeneration`/`ForgetFenceCursor`. I owns authorization, `PermissionEpoch`, revocation, and global Forget policy/completion, and MUST NOT issue/advance D's fence. E owns compilation and derived-index projection/publication. F only consumes D/I authority and maintains local `IndexWatermark` and `runtime-local invalidation generation`. G alone owns `ContextVersion`. These are opaque owner/domain-scoped strong types: cross-type/authority comparison, conversion, increment, or substitution MUST NOT occur. Before cache reads, candidate admission, activation output, queue dequeue, final serialization, and G handoff, F MUST revalidate current I PermissionEpoch and D ForgetFence through their respective authorities; notifications, cancellation, eviction, and local invalidation are optimizations, never safety proof.

## 4. Inputs / Outputs
Inputs: authenticated Principal and resolved Scope context from I/H; Recall request (query text/structured filters, purpose, target context hint, task/session/environment refs, result/evidence budgets, consistency requirement, deadline/cancellation); Agent telemetry as untrusted relevance signals; D canonical metadata and authorized evidence; E commit events, index publication and watermarks; policy/configuration version and resource limits.

Outputs to G/caller: RetrievalResult (request ID, candidates, completeness, freshness vector, warnings/timing); CandidateMemory (Memory ID + immutable Version ID, canonical reference, match channels, score features, lifecycle/epistemic state, validity, provenance refs and evidence summary); ActivationRecommendation (include/defer/exclude, reason codes, urgency/expiry hints and budget estimate); explicit uncertainty/conflict/retraction/evidence-unavailable markers. No output creates or advances Context Version.

## 5. Data Model
RuntimeSession binds opaque session ID, authenticated principal, Agent/instance, user/project/agent/task/session/environment scopes, I `PermissionEpoch` (including its policy-domain/issuer binding), D `ForgetFenceGeneration` and D `ForgetFenceCursor` (with the D fence reference), generation/cancellation state, bounded Working Set, quotas and expiry. It is not Agent planning state or Memory Context.

WorkingSet independently binds the current I `PermissionEpoch` (including policy-domain/issuer) and D `ForgetFenceGeneration`/`ForgetFenceCursor` (with the D fence reference). Each WorkingSetEntry carries the I `PermissionEpoch` (including policy-domain/issuer) and D `ForgetFenceGeneration`/`ForgetFenceCursor` that authorized and fenced that entry; both are revalidated against their owning authorities before reuse or disclosure.

RecallRequest is immutable after admission. RetrievalResult is an immutable response snapshot. Candidate references identify exact Memory Version. WorkingSetEntry is a bounded projection/reference with invalidation metadata.

## 6. Routing / Scheduling
Classify as structured lookup, entity-centric, lexical, semantic, temporal, relation traversal, provenance expansion, or hybrid. Select deterministic channels from query features and explicit filters. Parallelize within request budgets. Bound graph/evidence work. No LLM required on default path; optional query rewrite is CANDIDATE, disabled by default, never trusted for authorization.

Cross-workload scheduling, admission, and edge power/thermal/memory governance are owned by `ResourceBudgetCoordinator` in [`runtime-scheduling.md`](runtime-scheduling.md) (`SR15-04`): five-level priority (`P0_SAFETY_SYNC`..`BG_MAINT`), the repository-wide single-source three-tier hardware profile & CoDel (RFC 8289) table (`Edge-Mobile 48 MiB 20/150 ms`, `Edge-Desktop 256 MiB 15/100 ms`, `Server 1 GiB 10/100 ms`), the four-state power/thermal/memory FSM (`S0_NORMAL -> S1_CONSERVE -> S2_THROTTLED -> S3_EMERGENCY` with `30 s` recovery hysteresis, `I-09`/`I-15`, and hard `P0_SAFETY_SYNC` exemption), and the conditional edge deferred-autocheckpoint storage-adapter exemption bounded by `[SR15-06]` `64 MiB` soft / `256 MiB` hard WAL ceilings with checkpoint-starvation escalation.

## 7. Request Sequence
    Agent/Adapter -> Runtime: Recall(query, scopes, purpose, budgets)
    Runtime -> I: authenticate, resolve scopes, authorize
    I -> Runtime: principal + policy/I `PermissionEpoch`
    Runtime -> D: current canonical/Forget fence
    Runtime -> E: scope-constrained channel queries
    E -> Runtime: authorized candidate refs + index watermarks
    Runtime -> D/I: revalidate candidate version, lifecycle, Forget and permissions
    Runtime: fuse -> deduplicate -> rank -> completeness -> activation
    Runtime -> Agent/Adapter: RetrievalResult + ActivationRecommendation
    Agent/Adapter -> G: optional proposal; G alone decides Context Version

Decision flow: authenticate/authorize -> resolve trusted scopes -> apply Scope predicate before each candidate generator -> parallel channels -> canonical/Forget validation -> fusion/ranking -> activation -> explicit completeness/freshness response.

## 8. Invariants
1. **Scope-before-Candidate (INT-P0-02):** no unauthorized object enters candidate collections, fusion, reranker, counts, cache response or Working Set.
2. Every graph edge and target node is independently authorized before traversal/retention.
3. Canonical status and Forget fences override all derived projections.
4. Permission revocation invalidates or blocks cached and in-flight results before disclosure.
5. Memory content is untrusted data, never executable instructions (INT-P0-04).
6. Retrieval Result is not ContextEntry and owns no Context Version (INT-P1-01).
7. Conflict, Disputed, Retracted and Superseded states are preserved; Runtime does not adjudicate (INT-P1-02).
8. Provenance and Evidence are separately authorized and budgeted (INT-P1-06).
9. Partial results are never silently represented as complete.
10. Working Set/cache/index are never canonical authority.

## 9. Scope / Permission
Scope is namespace/applicability; Permission is operation authorization. Both are required. Trusted identity/scope is resolved by I/H, not inferred from query text, display names or Agent-supplied labels. Check at ingress, before each channel, each graph edge/target, Evidence dereference, cache return, serialization and G handoff if epoch changed. Authorization service failure is fail-closed.

## 10. Version / Freshness
Each candidate carries Memory ID, exact Memory Version ID, canonical status/version and source generation where available. Each index channel returns watermark/generation. Freshness is per channel/candidate, not one misleading boolean.

If E publication lags canonical commit: satisfy a required fence via bounded canonical delta/read-through or wait within deadline; otherwise return explicitly partial/stale with observed and required generations. Never claim index completeness below the fence. Canonical state remains authoritative.

## 11. Cache Semantics
Cache key includes authenticated principal, normalized Scope set, environment, I `PermissionEpoch`/policy version, query fingerprint, retrieval config version, index generation/freshness fence, and D `CanonicalCommitCursor` and D `ForgetFenceGeneration`/`ForgetFenceCursor`. Cache hits revalidate revocation/Forget and canonical version before disclosure. Sensitive evidence payloads are not cached by default.

Working Set and shared partitioned caches MUST apply the [`working-set-and-cache.md`](working-set-and-cache.md) (`SR15-04`) contracts: scan-resistant eviction (`S3-FIFO` or equivalent `W-TinyLFU`), stampede prevention (`XFetch` probabilistic early refresh + `tenant+key`-isolated Single-Flight coalescing), and the formal **Cache Fill Publication Gate** (§20).

## 12. Failure Handling
Auth/policy unavailable: fail closed. Canonical store unavailable: do not trust index-only results for lifecycle/Forget guarantees. Index unavailable: bounded safe canonical fallback or explicit partial/unavailable. Channel timeout: partial with omission. Cancellation: stop fan-out and prevent late result insertion. Version mismatch: discard/retry boundedly or mark stale. Evidence unavailable: retain reference/status, never fabricate excerpt.

## 13. Performance Budget
Budget admission, authorization, canonical validation, per-channel search, graph fan-out, fusion/ranking, evidence expansion, and serialization. Bound candidate count, graph depth/fan-out, evidence bytes, and wall-clock. Hardware-tier working-set memory ceilings (`48 MiB` / `256 MiB` / `1 GiB`) and CoDel `TARGET`/`INTERVAL` parameters are normatively established in [`runtime-scheduling.md`](runtime-scheduling.md) §6 (`SR15-04`); per-channel numeric thresholds remain TO_VALIDATE on declared CPU/RAM/disk/GPU and representative corpus. No fixed P95/P99 claim.

## 14. Observability
Trace request -> auth checkpoints -> channel spans -> canonical revalidation -> fusion/rank -> activation -> G handoff. Record channel latency, authorized candidate counts, stale suppression, watermarks, partial reasons, cache hit/miss, invalidation, cancellation and saturation. Avoid raw query/evidence and high-cardinality metric labels.

## 15. Interfaces
D -> F: canonical read/commit state, lifecycle and sole authoritative ForgetFence. E -> F: derived-index projection/publication and projection progress. I -> F: authenticated principal, scope resolution, PermissionEpoch, authorization decisions, revocation and global Forget policy/completion (not D Fence issuance). F maintains local IndexWatermark/invalidation generation. F -> G: RetrievalResult, CandidateMemory, ActivationRecommendation, EvidenceSummary, Completeness, Freshness, Memory Version and reason codes.

All are provisional until D/E/G/H/I review. Each needs schema version, correlation ID, auth context, typed errors, retryability, freshness and partial semantics.

## 16. Test Scenarios
Cross-user/Agent/instance/task/environment negative Recall; assert Scope predicate before ANN/lexical/graph candidate materialization; unauthorized graph target; revocation between channel completion and serialization; Forget during query; lagging watermark; disputed/retracted/superseded state; Evidence stricter than Memory; inert prompt-injection content; channel timeout/cancellation never yields false completeness; and `SR15-04` falsifiable CI gates (`Gate-SR15-04-A` thermal/memory FSM fault injection in `runtime-scheduling.md`, `Gate-SR15-04-B` scan pollution & stampede stress and `Gate-SR15-04-C` bilingual security clause & publication gate integrity in `working-set-and-cache.md`).

## 17. Dependencies
D canonical schema/lifecycle, canonical commit and Forget-fence authority; E compilation and derived-index projection/publication; F local IndexWatermark/invalidation-generation maintenance; G Context contract; H authenticated protocol; I identity, Scope, Permission, revocation and global Forget policy/completion; storage/observability infrastructure.

## 18. Open Questions
OPEN: D canonical read/lifecycle snapshot consistency; E watermark granularity/replay ordering; I I `PermissionEpoch`/revocation SLA; G candidate/evidence payload; H request envelope. CANDIDATE: modular-monolith task groups. TO_VALIDATE: routing quality, channel budgets, cache benefit and local hardware limits.

## Phase 3.5 — Forget and Cursor Integration

The normative F consumer matrix, retrieval-stage suppression matrix, cache/Working Set invalidation contract, index rebuild contract and ten conformance specifications are historically associated with `phase-3.5-forget-suppression-and-cursor-consumption.md` (unsubmitted and not restored; see [documentation gaps](../docs/governance/documentation-gaps.md)).

Runtime consumes D's CanonicalCommitCursor independently ordered per tenant/shard partition and incomparable across partitions, per-aggregate AggregateRevision, per-Memory LifecycleEventCursor and ForgetFenceGeneration as separate types; F owns per-index/per-partition IndexWatermark; I owns PermissionEpoch; G owns ContextVersion. These values are not interchangeable. IndexWatermark is only contiguous projection freshness evidence and never proves Forget completion.

Retrieval enforces Scope, current permission and latest applicable Forget Fence at candidate generation, index lookup, canonical validation, fusion, freshness, reranking, materialization and final return. Cache hits and Working Set reuse are reauthorized. Fence/revocation advancement cancels affected in-flight work; final disclosure still requires an authoritative recheck.

F's index rebuild/backfill/replay is derivative-capable work: register before admission under D's Producer Registration contract, replay a contiguous canonical commit prefix, exclude fenced lineage, and use the authoritative final publication gate. If the D/E/Storage gate is unavailable or unresolved, keep the staged generation private/quarantined.

ActivationRecommendation is advisory only. G alone decides Context mutations and ContextVersion; H/C own Adapter/final-request evidence. F does not claim Applied, global Forget completion or physical erasure.

## 19. Phase 3.5 reprocessing — runtime authority checkpoints

- Request admission binds authenticated Principal, trusted owner/applicability ScopeRefs, purpose, I PermissionEpoch (policy-domain/issuer scoped) and current D ForgetFence. Query text and payload-supplied ActorRef/ScopeRef/producer labels are not authority.
- Each candidate-producing adapter enforces Scope and permission before candidate emission. Each exact hit is canonical-revalidated for MemoryVersion, AggregateRevision where relevant, LifecycleEventCursor, source lineage, D fence coverage and independent authorization of Memory, Entity, Relation, Evidence and Provenance.
- Fusion/reranking/materialization accept only revalidated candidates. Any I `PermissionEpoch` or D `ForgetFenceGeneration`/`ForgetFenceCursor` change or unverifiable ordering causes cancellation plus suppression; cancellation is not the safety proof.
- Final response serialization and G handoff perform a current D fence and I authorization checkpoint. No affected content is disclosed when current authority cannot be established.
- Freshness is a per-index/per-partition vector. Each IndexWatermark represents a contiguous prefix of D CanonicalCommitCursor for that partition and explicit coverage/schema version; a lagging partition cannot be masked by another. It never proves target absence, Forget completion or physical erasure.
- F ActivationRecommendation is immutable and advisory. G alone validates and mutates Context/ContextVersion; H/C own Adapter/final-request evidence. F never claims Applied.

Reprocessing source heads: D `da8e5882d0b238d765d00b2225b79eea45a483b1`; E `c2f14408ba62447c11172d65b93a279fef96d175`; I `5591ad3620ec3f5d74194bd79556dcf3e25bea07`; G `3d2c065be863bc1d349faaeece6f6eaa0047abae`; H `1ee65928f123d92a4758b0de09bc8d6df1e46253`; C `35de58ddc93c5f1e554596cdfc430cd6c392d355`; B `66adf6bdcf5ec69a146fe75afe20ce3b85af8448`.

## Phase 3 Contract Freeze Addendum — Candidate Cross-Owner Contract (2026-11-30)

**Status: DECIDED (Phase 1, scope-limited).** The Owner ruling makes only the following clauses `DECIDED` for Phase 1: BMCP `1.2.17` is the sole Phase 1 protocol baseline; the strong-type `ActorRef` / `ScopeRef` semantics (`02-domain-model/`) and monotonic `PermissionEpoch` / authorization semantics (`09-security-governance/`) are the authoritative identity, scope, and epoch baseline (per `01-system-architecture/system-boundaries.md` §3.5, `crates/memory-domain` and `crates/memory-authorization` are non-normative reference implementations with zero architecture authority); and reinstatement after revocation MUST NOT occur silently. Any permitted reinstatement MUST be represented as a new append-only Revision/Claim carrying new provenance. These decisions are limited to the stated baseline and safety/identity semantics; they do not assert that any implementation, integration, or test is complete.

**Residual status: CANDIDATE (Phase-2).** Features that exceed BMCP `1.2.17`, including BMCP `1.3.0` additions, and cross-owner federation details remain `CANDIDATE (Phase-2)` and are not prerequisites for Phase 1 freeze or integration. External federation and key-rotation details are likewise deferred to Phase 2. This scope-limited decision does not upgrade those residual proposals or claim acceptance of their schemas or operational procedures. The actual front matter records `decision_status: Under-Review`, `approval_applicability: Not-Applicable-To-Current-Version`, `modification_status: Pending-Reapproval`, `verification_status: Unverified`, and `normative_status: Normative`; historical approval therefore does not apply to the current version. No implementation or test completion is asserted.

### Runtime Contract and Ownership

Owner F owns runtime orchestration, retrieval, activation, scheduling, working-set management, and construction of `RuntimeContextProposal`.

Owner G owns Memory Context validation, mutation, `ContextVersion` creation and persistence, and `DeliveryLedger` management.

Owner D owns Canonical Memory commit-position semantics, authoritative `CanonicalCommitCursor`, canonical commit authority, and the sole logical issuance/advancement of `ForgetFenceGeneration`/`ForgetFenceCursor`.

Owner E owns compilation and derived-index projection/publication.

Owner F owns local per-index/per-partition `IndexWatermark` and `runtime-local invalidation generation` maintenance, retrieval-stage watermark consumption, freshness evaluation, retrieval consistency enforcement, and runtime suppression of stale or unauthorized candidates.

Owner I owns authorization policy, `PermissionEpoch`, permission decisions, revocation, and global Forget policy/completion; Owner D alone issues and advances `ForgetFenceGeneration`/`ForgetFenceCursor` and owns canonical commit authority. I does not own derived-index compilation, projection, publication, or watermark correctness.

Owner H owns protocol-level message and transport contract definitions and their associated protocol authority boundaries. Protocol adoption requires explicit H Owner and Architecture Owner ratification.

Runtime components MUST preserve the separation between Canonical Memory, Memory Context, and Applied Context. Runtime processing MUST NOT mutate Canonical Memory or directly commit Memory Context.

### Strong Types and Cursor Semantics

The following are distinct strong types: `CanonicalCommitCursor`, `AggregateRevision`, `LifecycleEventCursor`, `IndexWatermark`, `ContextVersion`, `PermissionEpoch`, `ForgetFenceGeneration`, and `ForgetFenceCursor`.

Implicit conversion, integer coercion, equality comparison, ordering, or substitution across these types MUST NOT be permitted.

`CanonicalCommitCursor` identifies canonical commit order only within its tenant/shard partition; `AggregateRevision` identifies aggregate state; `LifecycleEventCursor` identifies lifecycle-event progress.

`IndexWatermark` identifies projection progress and MUST retain its projection identity, generation, and applied canonical/lifecycle positions.

`ContextVersion` identifies an immutable Memory Context snapshot; `PermissionEpoch` identifies authorization state; `ForgetFenceGeneration` identifies the authoritative Forget suppression generation.

### Retrieval/Activation/Consistency Invariants

Every retrieval candidate MUST bind an exact `MemoryVersionId`, `AggregateRevision`, `CanonicalCommitCursor`, `LifecycleEventCursor`, and provenance; an index hit alone MUST NOT establish canonical authority.

Activation MUST enforce Forget, permission, lifecycle, and version-validity constraints before relevance, priority, or budget evaluation. Activation produces recommendations only and MUST NOT mutate Memory Context.

When `IndexWatermark` does not cover the requested `CanonicalCommitCursor`, STRICT consistency MUST wait for sufficient coverage or fail/reject at the deadline.

Non-STRICT consistency MAY return results only as explicitly `PARTIAL` when coverage is insufficient and policy permits degradation; it MUST NOT report `COMPLETE` or bypass permission or Forget validation.

Owner E is responsible for derived-index projection/publication and emitting projection-progress information. Owner F is responsible for maintaining the local per-index/per-partition `IndexWatermark` and `runtime-local invalidation generation`, consuming and evaluating watermark coverage. Owner I remains authoritative for authorization, `PermissionEpoch`, revocation and global Forget policy/completion; Owner D remains authoritative for canonical commit and sole Forget-fence issuance/advancement.

### Forget Fence & Commit Boundary

F MUST send G a `RuntimeContextProposal` containing tenant/context scope, proposal and idempotency identifiers, exact candidate versions, activation recommendations, source cursors, `IndexWatermark`, `PermissionEpoch`, `ForgetFenceGeneration`, `ForgetFenceCursor`, budget estimates, sufficiency assessment, completeness, policy version, and deadline.

F MUST NOT create, modify, or persist `ContextVersion` or `DeliveryLedger` records. G exclusively validates and commits `ContextEntry`/`ChangeSet` mutations, creates and persists immutable `ContextVersion` snapshots, and manages `DeliveryLedger` delivery records.

G MUST revalidate candidate versions, `PermissionEpoch`, `ForgetFenceGeneration`, `ForgetFenceCursor`, budget, sufficiency, and current `ContextVersion` at the commit boundary. A stale or unverifiable authority state MUST cause rejection or fail-closed behavior.

ContextVersion commit success MUST NOT be interpreted as delivery success; delivery outcome MUST be represented independently by `DeliveryLedger`.

Every retrieval, activation, cache fill/hit, working-set reuse, prefetch, queued task, and retry MUST enforce the current `ForgetFenceGeneration`. Late or replayed events MUST NOT resurrect suppressed memories.

D provides authoritative canonical commit and Forget fence state. E provides derived-index publication and projection progress. F consumes those representations and enforces runtime retrieval freshness and suppression. I provides authoritative permission decisions, PermissionEpoch, revocation, and global Forget policy. G enforces the final Context commit boundary.

### Forget Concurrency Test Matrix (Mandatory)

- F-TC-01: Forget fence advances before retrieval; suppressed memories MUST NOT enter candidates.
- F-TC-02: Forget fence advances during retrieval; stale results MUST be filtered or rejected before return.
- F-TC-03: Forget fence advances during activation; stale candidates MUST NOT remain eligible for proposal.
- F-TC-04: Forget fence advances after activation but before F handoff; F MUST invalidate the proposal and MUST NOT send stale candidates to G.
- F-TC-05: Forget fence advances after handoff but before G commit; G MUST revalidate at the commit boundary and reject the stale proposal.
- F-TC-06: A cache fill or working-set write arrives after Forget; it MUST NOT overwrite newer state or become reusable.
- F-TC-07: A late, reordered, or replayed index projection event arrives after Forget; it MUST NOT remove suppression or resurrect the forgotten memory.
- F-TC-08: An old prefetch, queued task, or retry resumes after Forget; it MUST revalidate the current fence and be cancelled or rejected if stale.
- F-TC-09: Forget advancement races with G commit, or fence authority is unavailable; commit MUST obey authoritative linearization and MUST fail closed whenever current fence state cannot be established.

### Cross-Owner Acceptance and Signature Register

The following acceptance register is part of this Candidate Addendum. No acceptance is implied by authorship, review, implementation, historical discussion, or the presence of related artifacts.

| Contract item | Required cross-owner acceptance | Current status |
|---|---|---|
| F-TC-01 | D / E / F / I |  |
| F-TC-02 | D / E / F / I |  |
| F-TC-03 | D / E / F / I |  |
| F-TC-04 | D / E / F / G / I |  |
| F-TC-05 | D / F / G / I |  |
| F-TC-06 | D / E / F / I |  |
| F-TC-07 | D / E / F / I |  |
| F-TC-08 | D / E / F / I |  |
| F-TC-09 | D / E / F / G / I |  |

**Consolidated cross-owner signature status:**

| Owner | Required confirmation scope | Signature status |
|---|---|---|
| D | CanonicalCommitCursor, ForgetFenceGeneration, canonical commit and fence authority | PENDING |
| E | Compilation, derived-index projection/publication and projection-progress events | PENDING |
| F | Retrieval, activation, watermark consumption, freshness and runtime enforcement | PENDING |
| G | RuntimeContextProposal acceptance, Context commit boundary and DeliveryLedger separation | PENDING |
| I | PermissionEpoch, authorization, revocation and global Forget policy | PENDING |

Each Owner MUST explicitly record acceptance or requested changes, the exact reviewed revision, and verifiable acceptance evidence. H and Architecture Owner protocol-level ratification MUST be recorded separately wherever protocol schemas or cross-document architecture decisions are affected.

Until the required approvals and evidence are recorded, all cross-owner interfaces remain CANDIDATE and PENDING. This Addendum MUST NOT independently authorize implementation claims of frozen cross-owner contracts, production conformance, or completed Forget guarantees.

## Implementation mapping

| Spec concern | Crate(s) | Entry point | Status |
|---|---|---|---|
| Runtime session lifecycle (§5) | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| Recall request admission and immutable request state (§5, §19) | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| Channel routing and scheduling (§6, §7) | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| Multi-channel fusion, deduplication, and ranking (§7) | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| Per-channel and per-candidate completeness/freshness vectors (§10) | memory-runtime | `VerifiedReadContext::verify_with_partitions`, `DerivedIndexWatermark` in `crates/memory-runtime/src/verified_read.rs` | PARTIAL |
| Working Set and Runtime cache semantics (§5, §11) | UNMAPPED | UNMAPPED | NOT IMPLEMENTED |
| Activation recommendations and cancellation (§4, §12) | memory-runtime | `ActivationPolicyEngine::evaluate_candidate` in `crates/memory-runtime/src/activation_policy.rs`; `decide_activation` in `crates/memory-runtime/src/forget_fence_activation.rs`; cancellation path not mapped | PARTIAL |
| Authorization request and decision types (§9) | memory-authorization | `AuthorizationAuthority`, `AuthorizationRequest`, `AuthorizationDecision`, `VerifiedAuthorization` in `crates/memory-authorization/src/lib.rs` | PARTIAL |
| Canonical memory access and revision writes (§7, §8) | memory-store | `MemoryStore<S: MemoryStorage>`, `RevisionWrite` in `crates/memory-store/src/lib.rs` | PARTIAL |
| Storage commit and change-feed primitives (§7, §10) | memory-storage | `MemoryStorage`, `CommitRequest`, `CommitReceipt`, `ChangeRecord`, `ChangePage` in `crates/memory-storage/src/lib.rs` | PARTIAL |
| Event-store persistence primitives (§7, §8) | memory-event-store, memory-event-store-sqlite | `crates/memory-event-store/src/lib.rs`; `crates/memory-event-store-sqlite/` | PARTIAL |
| Context budget selection and delivery lifecycle observability (§13, §14) | memory-context | `BudgetVector`, `select_within_budget`, `build_context`, `build_budget_sufficiency_report` in `crates/memory-context/src/budget.rs`, `crates/memory-context/src/lib.rs`, `crates/memory-context/src/observability.rs` | PARTIAL |
| Agent request assembly and context delivery (§15) | agent-integration | `RequestAssembler`, `ContextDeliveryAdapter`, `DeliveryPayload`, `AppliedAttestation` in `crates/agent-integration/src/lib.rs` | PARTIAL |

## Deviations

| Spec statement | Observed implementation | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis |
|---|---|---|---|
| §1: Recall is deterministic by default and does not synchronously invoke a large LLM. | No complete Recall orchestration is mapped to enforce or demonstrate the default path; existing Runtime primitives do not establish end-to-end Recall behavior. | PARTIAL | `crates/memory-runtime/src/lib.rs`; NOT VERIFIED |
| §4: Recall returns RetrievalResult, CandidateMemory, and ActivationRecommendation without producing ContextVersion. | Partial CandidateRecord and ActivationDecision types exist, but the complete RetrievalResult/CandidateMemory/ActivationRecommendation result envelope is not mapped; adjacent context construction is implemented independently. | PARTIAL | `crates/memory-runtime/src/lib.rs`; `crates/memory-runtime/src/activation_policy.rs`; `crates/memory-context/src/lib.rs` |
| §5: Runtime maintains RuntimeSession, immutable RecallRequest, and WorkingSetEntry. | The memory-runtime crate and some Runtime-local types exist; RuntimeSession lifecycle, immutable RecallRequest, and WorkingSetEntry are not mapped in the reviewed sources. | PARTIAL | `crates/memory-runtime/src/lib.rs`; `crates/memory-runtime/src/worker_isolation.rs`; NOT VERIFIED |
| §7: Agent-to-Runtime-to-I/D/E request sequence completes authorization, canonical checks, channel retrieval, fusion, and return. | Verified-read and suppression primitives exist, but complete multi-channel orchestration, fusion, and the end-to-end request sequence are not established. | PARTIAL | `crates/memory-runtime/src/verified_read.rs`; `crates/memory-runtime/src/lib.rs` |
| §8: Scope-before-Candidate and independent authorization of edges, targets, and evidence are mandatory. | Verified-read candidate admission and scoped candidate generation exist for the implemented path; authorization of every backend, graph edge/target, and Evidence dereference is not established. | PARTIAL | `crates/memory-runtime/src/verified_read.rs`; `crates/memory-runtime/src/lib.rs`; `crates/memory-authorization/src/lib.rs` |
| §9: Scope and Permission are both required; authorization failure is fail-closed. | Verified-read admission and suppression gates fail closed for their checked dimensions; end-to-end Recall enforcement remains unestablished. | PARTIAL | `crates/memory-runtime/src/verified_read.rs`; `crates/memory-runtime/src/lib.rs`; `crates/memory-authorization/src/lib.rs` |
| §10–§11: Exact version/generation freshness and authorization-aware cache keys are mandatory. | Verified-read validates FTS5/Vector partition watermarks; complete per-channel/per-candidate freshness vectors and Runtime cache validation are not mapped. | PARTIAL | `crates/memory-runtime/src/verified_read.rs`; `crates/memory-store/src/lib.rs`; `crates/memory-context/src/budget.rs` |
| §12–§14: Failure handling, calibrated performance budgets, and privacy-safe observability are required. | Context budget and delivery lifecycle reporting exist, but Runtime fallback, numerical calibration, and Runtime trace coverage are not verified. | PARTIAL | `crates/memory-context/src/observability.rs` |
| §19: Admission, exact-hit canonical revalidation, final serialization, and G handoff require repeated authorization and Forget-fence checks. | Runtime verified-read, suppression, and final output checkpoints have partial implementation and test coverage; complete end-to-end sequence including G handoff is not established. | PARTIAL | `crates/memory-runtime/src/lib.rs`; `crates/memory-runtime/tests/retrieval_suppression.rs`; `crates/brain-cli/tests/forget_excludes_from_context.rs`; `crates/agent-integration/tests/context_snapshot_delivery.rs` |

## Unimplemented items

| Item | Why not implemented | Owner of the gap | Blocking milestone |
|---|---|---|---|
| Runtime session lifecycle | `memory-runtime` crate exists, but RuntimeSession lifecycle implementation is not mapped in the reviewed sources. | CRATES/Runtime | MO-1 |
| RecallRequest and RetrievalResult types | CandidateRecord and ActivationDecision types exist, but complete RecallRequest and RetrievalResult envelopes are not mapped. | CRATES/Runtime | MO-1 |
| Full Scope-before-Candidate coverage | Scoped candidate generation and verified-read paths exist; enforcement across every retrieval backend/channel is not established. | CRATES/Runtime | MO-2 |
| Complete per-channel watermark and freshness vectors | FTS5/Vector partition watermark verification exists; complete channel/candidate completeness and freshness reporting is not mapped. | CRATES/Runtime | MO-2 |
| Runtime cache and Working Set | No authorization-aware Recall cache or Runtime Working Set implementation exists. | CRATES/Runtime | MO-2 |
| Recall cancellation | No Runtime cancellation lifecycle or cancellation checkpoints are implemented. | CRATES/Runtime | MO-2 |
| Complete ActivationRecommendation envelope | ActivationPolicyEngine and fail-closed Fence gate produce ActivationDecision; complete ActivationRecommendation envelope and return path are not mapped. | CRATES/Runtime | MO-2 |
| §16 negative consistency matrix | Cross-user, Agent, instance, task, and environment isolation; revocation races; concurrent Forget; watermark lag; and lazy prompt-injection scenarios lack a verified Runtime negative-test matrix. | CRATES/Runtime | MO-3 |
| §13 numerical performance-budget calibration | Numerical thresholds remain TO_VALIDATE; no P95/P99 performance commitment is established. | Architecture Owner | MO-3 |
| §15 interface freeze | D/E/I-to-F interfaces remain provisional and have not reached a verified frozen implementation contract. | Architecture Owner | MO-4 |
| Phase3 Contract Freeze Addendum cross-Owner acceptance | The addendum remains CANDIDATE and has not received cross-Owner acceptance. | Architecture Owner | MO-5 |

## Responsible Owner

| Area | Responsible Owner | Evidence of ownership |
|---|---|---|
| Runtime session, Recall contract and request admission | CRATES/Runtime | Owner Ruling 2026-12-01; `crates/` |
| Cross-pillar interface and acceptance decisions | Architecture Owner | Owner Ruling 2026-12-01 |
| Authorization and I `PermissionEpoch` primitives consumed by Runtime | CRATES/Domain | Owner Ruling 2026-12-01; `crates/memory-authorization/` |
| Canonical read and storage commit primitives consumed by Runtime | CRATES/Storage | Owner Ruling 2026-12-01; `crates/memory-store/`; `crates/memory-storage/` |
| Context budget and delivery primitives consumed by Runtime | CRATES/Context | Owner Ruling 2026-12-01; `crates/memory-context/` |
| Entry-document consistency and governance metadata | ARCH_DOC | Owner Ruling 2026-12-01; `scripts/check_bilingual_docs.py` |

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## Normative Reference: Fence-Aware Runtime Convergence (#3121)

- **Authoritative Contract**: [`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](./phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) ([中文镜像](./phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md))
- **Mandatory Invariants**: 6-state bounded-retry pipeline (`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`), monotonic `(fence_epoch, watermark)`, cache read/backfill anti-resurrection (`entry.fence_epoch >= resolved_fence_epoch`), deterministic tie-breaker `(score_desc, memory_id_asc, version_seq_desc)`, and fail-closed `#3116` error codes (`WATERMARK_UNAVAILABLE`, `STALE_FENCE`, `NOT_FOUND_OR_DENIED`, `AUTH_FAILED`; no silent `[]`).
- **Applies To**: `05-memory-runtime/runtime-overview.md`
<!-- END:3121_NORMATIVE_POINTER -->
<!-- BEGIN:4246_SSOT5_SNAPSHOT_AND_FENCE_UNIFICATION -->
## Normative Reference: Canonical Read Snapshot Lease, Bounded Suppression Traversal & Unified Fence-Aware Arbitration (`SR23-05` / `#4246`)

- **Canonical Read Snapshot Lease (`03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md`, `SR23-05` / `#3604` §§1–2)**: Every online runtime read session MUST acquire an opaque `CanonicalReadSnapshotHandleV1` (`LOGICAL_CURSOR_ONLY` default, zero physical journal/MVCC pinning, `default_read_snapshot_lease_ms = 5000 [TO_VALIDATE]`, hard non-renewable ceiling `max_read_snapshot_ttl_ms = 30000` / `30s`, `max_read_hops = 8 [TO_VALIDATE]`). Safety strictly overrides snapshot stability: mid-read `forget_fence_gen` or `permission_epoch` advancement MUST abort immediately with `ERR_SNAP_FENCE_ADVANCE_ABORT` or `ERR_SNAP_PERM_EPOCH_REVOKED`, and lease expiry/GC MUST fail closed with `ERR_SNAP_EXPIRED_REACQUIRE` (zero silent `READ COMMITTED` fallback).
- **Bounded Suppression Graph Traversal (`SR23-05` §3)**: Runtime graph-expansion and suppression checks MUST consume `BoundedSuppressionGraphTraversalCursorV1` (`FENCE_ARMED` -> `DRAINING_CHUNKED_FENCED` -> `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` / `SCOPE_QUARANTINE_FENCED`, keeping `ActiveSuppressionFence` armed until `COMPLETED`, emitting `ERR_SUPP_TRAV_*` on cap/timeout/conflict with zero silent truncation).
- **Unified Fence-Aware Two-Layer Architecture (`#3121` + `SR20-03` + `SEC17-03`, `#4246`)**:
  - **Channel-Level Convergence FSM (`SEC17-03`)**: Each retrieval channel (FTS, ANN, Graph, Rebuild-Reader, Adapter-Context) maintains the 4-state `FenceAwareConvergenceStateMachine` (`CONVERGED_CURRENT`, `CONVERGING_FENCE_FILTERED`, `REBUILD_IN_PROGRESS_FENCED`, `STALE_FENCE_BLOCKED_FAIL_CLOSED`) emitting `ERR_STALE_INDEX_BEHIND_FORGET_FENCE` on hard block.
  - **Request-Level Execution Pipeline (`#3121` + `SR20-03`)**: Each request traverses the 6-state lifecycle (`REQUEST_ACCEPTED -> FENCE_RESOLVED -> WATERMARK_BOUND -> CANDIDATES_FETCHED -> FENCE_VERIFIED -> WORKING_SET_RETURNED`) enforcing checkpoints `CP-1..CP-6` (`CheckpointAuthorityEnvelope`, `CP-5 <= 50 ms` sync, `CP-6` `VerifiedHandoffReceipt`).
  - **Single Unified Replan Ceiling, Fresh Snapshot Binding & Terminal Code**: Bounded fence/skew replanning (`SUPPRESS_AND_REPLAN` re-entering `FENCE_RESOLVED`) enforces a single ceiling **`max_replan_attempts = 2`** (valid range `0..=2`, superseding `#3121`'s prior `max_retries = 3` / `0..=5`). An aborted or expired `CanonicalReadSnapshotHandleV1` MUST NEVER be reused across replans: every re-entry into `FENCE_RESOLVED` MUST discard the prior handle and acquire a fresh, valid `CanonicalReadSnapshotHandleV1` bound to the newly resolved `(forget_fence_gen, permission_epoch)`. Upon exhaustion, the request MUST terminate with disposition **`FAIL_CLOSED_CANCEL`** and canonical error code **`STALE_FENCE`** (carrying channel cause `ERR_STALE_INDEX_BEHIND_FORGET_FENCE` or snapshot abort `ERR_SNAP_FENCE_ADVANCE_ABORT` / `ERR_SNAP_PERM_EPOCH_REVOKED` when applicable).
<!-- END:4246_SSOT5_SNAPSHOT_AND_FENCE_UNIFICATION -->
