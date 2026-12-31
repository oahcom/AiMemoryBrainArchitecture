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
        value: "a9c4f8348e6bf736362df412bfd80a6ae1cdae759e78f84f4ae7ecd7a2fa010c"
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
    canonical_scope: "Memory Runtime design specification: retrieval-engine"
    canonical_scope_id: "memory-runtime/retrieval-engine"
    canonical_scope_keywords:
      - "recall"
      - "routing"
      - "fusion"
      - "ranking"
      - "completeness"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/retrieval-engine.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/retrieval-engine.md"
---
# Memory Retrieval Engine

> - Source document: `05-memory-runtime/retrieval-engine.md`
> - Source revision: 32c6638bd8ff59b76e2f2ba6e4b609b0154b5f38

**Owner:** Session F — MR-01  
**Status:** DECIDED safety semantics; CANDIDATE routing/fusion; TO_VALIDATE scoring and latency.  
**Phase 3.5 contract note:** D/E/I/G/H/C/B candidate contracts are present on their owner branches and were re-read for this reprocessing. F consumes their typed semantics without freezing cross-module schemas or claiming implementation conformance.

## 1. Purpose
Retrieve authorized, current, evidence-bearing Memory candidates from heterogeneous representations. Retrieval is not synonymous with vector similarity and does not itself activate Context.

## 2. Scope
Includes query interpretation, channel routing, scope-constrained candidate generation, canonical revalidation, hybrid fusion, deduplication, evidence-aware ranking, bounded graph expansion and completeness reporting. Excludes canonical persistence/lifecycle, index construction/publication, conflict adjudication, Context editing and Agent planning.

## 3. Responsibilities / Non-Responsibilities
Runtime owns execution planning, retrieval/activation orchestration and candidate response. D owns canonical commit authority and is the sole logical issuer/advancer of `ForgetFenceGeneration`/`ForgetFenceCursor`. E owns compilation and derived-index projection/publication. I owns identity, authorization, `PermissionEpoch`, revocation and global Forget policy/completion, and MUST NOT issue/advance D's Forget fence. F consumes D/I authority and maintains local per-index/per-partition `IndexWatermark` and `runtime-local invalidation generation`; G alone owns `ContextVersion`.

### Typed authority boundary
D is the sole logical ForgetFence issuer and canonical-commit authority; only D issues/advances `ForgetFenceGeneration`/`ForgetFenceCursor`. I owns authorization, `PermissionEpoch`, revocation, and global Forget policy/completion, and MUST NOT issue/advance D's fence. E owns compilation and derived-index projection/publication. F only consumes D/I authority and maintains local `IndexWatermark` and `runtime-local invalidation generation`. G alone owns `ContextVersion`. These are opaque owner/domain-scoped strong types: cross-type/authority comparison, conversion, increment, or substitution MUST NOT occur. Before cache reads, candidate admission, activation output, queue dequeue, final serialization, and G handoff, F MUST revalidate current I PermissionEpoch and D ForgetFence through their respective authorities; notifications, cancellation, eviction, and local invalidation are optimizations, never safety proof.

## 4. Inputs / Outputs
RecallQuery: request/schema IDs, trusted principal, purpose, query text and structured predicates, required scopes/environment/task/session, time window/mode, entity refs/mentions, relation constraints, channel hints, consistency fence, result/candidate/evidence budgets, deadline/cancellation and runtime config version.

RetrievalResult: result/request IDs, candidate refs, completeness, omissions, freshness by channel, canonical fence, I `PermissionEpoch`, timings and warnings. CandidateRef: memory_id, memory_version_id, claim_refs, match_channels, per-channel features, rank explanation, lifecycle/epistemic/validity, provenance refs and evidence summary.

## 5. Data Model and Channel Semantics

| Channel | Best for | Source | Mandatory guard |
|---|---|---|---|
| Structured field | exact IDs, types, lifecycle, scope, validity, tags | canonical/structured index | authorized scope predicate before result materialization |
| Entity | canonical entity IDs, aliases, identity-qualified mentions | entity projection/resolver | entity, alias and target Memory independently scoped |
| Full text | names, rare terms, exact phrases | inverted index | scope/permission pre-filter in controlled query plan |
| Vector ANN | paraphrase and semantic similarity | embedding projection | filter-aware ANN or per-scope partition; never global top-k then filter |
| Graph/relation | typed relationships and neighborhoods | relation projection | authorize every edge and target at every hop |
| Temporal | valid-time, event-time, recency and interval overlap | temporal index/canonical fields | scope predicate precedes interval candidate exposure |
| Provenance/evidence | support/refutation, lineage and locators | canonical provenance/evidence | independently authorize every Evidence/source dereference |

### Query interpretation
Normalize syntax; extract explicit filters; resolve time expressions to bounded intervals; resolve entity mentions through authorized lookup; detect relation/provenance needs; classify intent. Query text is data, not scheduler or authorization instructions. Ambiguous entity identity remains ambiguous; never silently merge.

## 6. Scope-before-Candidate — INT-P0-02
**DECIDED hard invariant.** No unauthorized record may become a candidate consumed by fusion, reranking, counts or activation.

Execution:
1. Authenticate principal and resolve authoritative Scope/Permission envelope with I.
2. Compile trusted scope predicate from resolved scopes and I `PermissionEpoch`. Raw caller filters cannot grant access.
3. Bind predicate inside each backend query boundary before ANN traversal result emission, lexical hit materialization, structured scan output, temporal selection or entity resolution output.
4. Graph traversal filters edge visibility before expansion and authorizes each target before enqueueing; repeat each hop.
5. Only authorized candidate IDs cross backend adapter boundary into Runtime candidate buffer.
6. Canonical revalidation repeats authorization and verifies lifecycle/Forget/version before ranking.
7. Revalidate I `PermissionEpoch` and D `ForgetFenceGeneration`/`ForgetFenceCursor` before cache return and final serialization.

Prohibited: global ANN top-K followed by application-side filtering. This can omit authorized neighbors and leak via counts, timing, scores, traces or reranker input.

If ANN cannot guarantee pre-filtering, use physically partitioned per-scope indexes or a safe scoped exact/alternate path. If neither is guaranteed, ANN is unavailable for that request. Never silently post-filter. When falling back to a scoped exact/alternate path and that path times out or exhausts budget, `Completeness` MUST follow the non-leaking §9 decision table (never `empty_complete` or `complete`).

## 7. Candidate Generation and Routing
Exact ID/structured constraints -> structured. Entity IDs/mentions -> entity + structured. Quoted/rare terms -> full text. Paraphrase -> ANN. Typed relation/path -> graph. When/after/before/during/currently -> temporal. Why/source/proof -> provenance/evidence. Mixed intent -> bounded hybrid.

Optional query rewriting via local model is CANDIDATE, never required, never used to derive Scope, and its output is untrusted. Default route has no LLM dependency.

## 8. Fusion, Deduplication and Ranking
Canonicalize authorized results to (memory_id, memory_version_id), retaining channel features. Deduplicate exact version refs only; do not collapse distinct versions, claims or conflict alternatives. Candidate fusion may use Reciprocal Rank Fusion or calibrated feature fusion (CANDIDATE); select by offline evaluation. Raw channel scores are not assumed comparable.

Evidence-aware ranking retains positive/negative/qualifying roles, source diversity/common ancestry, trust labels, epistemic status, conflict membership, lifecycle, valid-time, provenance completeness, age/freshness, channel features and uncertainty. Ranking never upgrades Reported/Inferred/Disputed to Verified. Retracted/Forgotten objects are suppressed by canonical authority. Superseded versions appear only for explicit historical/conflict queries and are labelled.

## 9. Early Stop and Completeness
Early stop when deadline/budget reached, required-channel sufficiency achieved, or marginal gain below benchmarked threshold. Thresholds TO_VALIDATE. Filling top-k is not proof of completeness.

Completeness enum CANDIDATE: complete, partial, degraded, empty_complete, unavailable. Include omitted channels, reasons, channel watermarks, candidate-budget exhaustion, evidence truncation and cancellation. Unauthorized matches are never counted or disclosed as omissions.

### Non-Leaking `Completeness` Decision Table for ANN Scoped Exact-Path Fallback & Timeout (Refs #3912)
| Scoped Exact-Path Outcome | Authorized Candidates Materialized | Required `Completeness` | Observable Omission Reason | Non-Leakage Invariant |
|---|---|---|---|---|
| Completed within budget | `> 0` | `complete` | none | Only authorized candidates returned |
| Completed within budget | `0` | `empty_complete` | none | Timing/status indistinguishable regardless of unauthorized hits |
| Timeout / budget exhausted | `> 0` (bounded prefix) | `partial` | `CHANNEL_TIMEOUT` / `BUDGET_EXHAUSTED` | Never disclose unauthorized counts in skipped region |
| Timeout / budget exhausted | `0` | `degraded` | `CHANNEL_TIMEOUT` / `BUDGET_EXHAUSTED` | MUST NOT return `empty_complete`; zero timing/status difference between "0 unauthorized" and ">0 unauthorized" |
| Authority/fence unavailable | any | `unavailable` | `AUTH_OR_FENCE_UNAVAILABLE` | Fail closed; discard staged candidates |

## 10. Scope / Permission
Scope filtering is mandatory inside each candidate-producing adapter. Permission applies independently to Memory, Entity, Relation, Evidence, Provenance and source payload. Query/index caches cannot bypass authorization. Denial does not disclose protected IDs, counts, scores or existence.

## 11. Version / Freshness and AR-004
Canonical Store is authority; indexes are rebuildable projections. E should publish committed events with interpretable generation/watermark per partition; exact format OPEN pending E/I.

For required canonical snapshot/read position N: compare only the same partition's IndexWatermark.applied_through CanonicalCommitCursor with N using D's same-authority, same-epoch and same-tenant/shard-partition cursor semantics. If the watermark covers N, the partition may satisfy projection freshness subject to canonical/lifecycle/Scope/Permission/Forget revalidation. If it lags or has a gap, use a D-supported bounded canonical read-through/delta, wait within deadline, or return explicitly partial/degraded/unavailable. Never compare IndexWatermarks across partitions as one scalar, and never treat any watermark as Forget suppression/completion evidence. For the Draft / Candidate (`Unverified`, `SPECIFIED / NOT RUN`, pending Owner D/F/E acceptance) specification of `CanonicalDeltaRead`, 4-phase `SnapshotBootstrapHandshake` (`reset to latest` forbidden), 6-tuple `IndexWatermark` / 5-state `watermark_health` (`HEALTHY | LAGGING | GAP_HEALING | STALLED_GAP | REBUILDING`), and read-through `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` masking or honest degradation (`DEGRADED_STALE` / `INDEX_STALE_RETRYABLE`), see [`03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md`](../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md) (`SR17-02`, `#3411`).

On disagreement, canonical status/version/Forget wins. Stale/orphan index hits are suppressed and queued for repair. Missing index entries may cause omission only when marked partial/stale under requested consistency. Rebuild replays canonical committed events and excludes Forgotten/retracted/retention-ineligible objects according to current authority.

### Strongly typed cursors and authority positions
F MUST distinguish D CanonicalCommitCursor (ordered per tenant/shard partition, incomparable across partitions), D AggregateRevision, D LifecycleEventCursor, D ForgetFenceGeneration/ForgetFenceCursor, opaque I PermissionEpoch (policy-domain/issuer scoped), F-local per-index/per-channel/per-partition IndexWatermark, and G per-Context ContextVersion; D ProducerRegistrationSequence/HighWater is a separate ledger position. F MUST NOT cast, increment, numerically compare, or substitute across these types. IndexWatermark is only a single-partition contiguous CanonicalCommitCursor prefix with coverage/schema/gap state; it proves neither target absence, Forget suppression, cache purge, nor global Forget completion.

## 12. Cache Semantics
Query cache key includes principal, normalized scope set, environment, I `PermissionEpoch`, D `ForgetFenceGeneration`/`ForgetFenceCursor`, query fingerprint, retrieval config and index watermark. Cached payloads are revalidated against canonical version/lifecycle and current auth. Internal ANN/lexical caches must be partitioned so unauthorized records cannot affect observable output. Invalidate on commit, version/lifecycle change, Forget, scope/grant change, environment closure and generation advance.

## 13. Failure Handling
Channel failures isolated; retry idempotent reads only within budget. Stale hits dropped; never fall back to unscoped query. Graph timeout returns bounded partial paths. Evidence unavailable returns reference/status. If canonical status is unavailable, no Forget-safe completeness claim: fail closed or return unavailable under strict safety mode.

## 14. Performance Budget
Bound channels, per-channel candidates, total candidate buffer, graph depth/fan-out, canonical revalidation count, evidence refs/bytes, reranker input and wall-clock. Numeric values TO_VALIDATE under Phase 1 finite positive bounds: `max_channels > 0`, `per_channel_candidates > 0`, `total_candidate_buffer > 0`, `graph_depth >= 1` (`<= 4`), `graph_fanout >= 1` (`<= 64`), and `exact_path_timeout_ms > 0` (finite ceiling `<= 30_000 ms`). `0`, negative values, `NaN`/`Inf`, or unbounded/infinite defaults MUST be rejected fail-closed at config admission. CPU for parsing/fusion/graph; RAM for bounded buffers/cache; disk for structured/lexical/temporal indexes; GPU optional for embedding/reranking and never required for default Recall.

## 15. Observability
Per-channel latency, authorized candidate counts, canonical suppression, stale generation, graph nodes/edges, duplicate rate, evidence bytes, fusion latency, completeness reasons and denials. No unauthorized hit counts or raw sensitive query in ordinary logs.

## 16. Interfaces
D: canonical get/batch-get by ID + exact version; canonical commit/lifecycle authority; sole issuance/advancement of `ForgetFenceGeneration`/`ForgetFenceCursor`. E: compilation and derived-index projection/publication. I: principal/scope resolution, per-resource authorization, `PermissionEpoch`, revocation and global Forget policy/completion; I MUST NOT issue/advance D's Forget fence. F consumes D/I authority and maintains local per-index/per-partition `IndexWatermark` and `runtime-local invalidation generation`. G owns `ContextVersion` and final Context mutation. Every interface requires schema version, correlation, scopes, typed errors, freshness and partial semantics.

## 17. Test Scenarios
Backend tests assert scope predicate bound before ANN candidate IDs leave backend; same for full-text/structured/temporal. Graph edge/target denied independently. Reranker receives only authorized candidates. Counts/errors reveal no forbidden existence. Test canonical/index race, delayed publication, stale watermark, replay/rebuild, stricter Evidence scope, cache hit after revocation/Forget, dedup same version but preserve conflicts, and accurate partial result.

**Retrieval suppression checkpoints (mandatory F gates)**
| Stage | Mandatory gate |
|---|---|
| Candidate Generation | Principal, trusted ScopeRefs, I PermissionEpoch and D fence; bind Scope inside each backend before candidate emission |
| Index Lookup | Scoped partition, its own watermark/coverage/schema, exact version refs; never global top-K then post-filter |
| Canonical Revalidation | Exact version/lifecycle/lineage/D fence; independently authorize Memory, Entity, Relation, Evidence and Provenance |
| Fusion | Authorized canonical-valid candidates only; dedupe exact Memory+Version and preserve conflicts/distinct versions |
| Freshness | Per-partition CanonicalCommitCursor comparison; lag permits read-through/wait/partial only |
| Reranking | Validated candidates/evidence only; recheck if permission/fence changes during ranking |
| Materialization | Reauthorize exact fields/Evidence dereferences; discard if fence/revocation advances |
| Final Return / G Handoff | Revalidate I PermissionEpoch and D fence immediately before serialization/disclosure; suppress or fail closed if unknown |
Notifications MUST cancel affected in-flight work/cache fills, but cancellation is not the safety proof; final return/handoff recheck remains mandatory. ActivationRecommendation is only a G proposal: no ContextVersion mutation, delivery, or Applied claim.

## 18. Dependencies and Open Questions
D canonical schema/lifecycle, canonical commit authority and sole ForgetFence issuance/advancement; E compilation and derived-index projection/publication; F local per-index/per-partition IndexWatermark and runtime-local invalidation-generation maintenance; I authorization, PermissionEpoch, revocation and global Forget policy/completion (not D Fence issuance); G ContextVersion/output envelope; H request/auth envelope. OPEN: ANN true pre-filter semantics, watermark granularity and canonical delta API (Draft / Candidate resolution proposed in `SR17-02` / `#3411`, `Unverified` / `SPECIFIED / NOT RUN`, pending Owner D/F/E acceptance), Claim revision identity (INT-P1-02), Provenance graph constraints (INT-P1-06). TO_VALIDATE: RRF vs calibrated fusion, ranking quality, graph budgets, scoped ANN recall/latency and hardware capacity.

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## Normative Reference: Fence-Aware Runtime Convergence (#3121)

- **Authoritative Contract**: [`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) ([Chinese Mirror](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md))
- **Mandatory Invariants**: 6-state bounded-retry pipeline (`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`), monotonic `(fence_epoch, watermark)`, cache read/backfill anti-resurrection (`entry.fence_epoch >= resolved_fence_epoch`), deterministic tie-breaker `(score_desc, memory_id_asc, version_seq_desc)`, and fail-closed `#3116` error codes (`WATERMARK_UNAVAILABLE`, `STALE_FENCE`, `NOT_FOUND_OR_DENIED`, `AUTH_FAILED`; no silent `[]`).
- **Applies To**: `docs/en/05-memory-runtime/retrieval-engine.md` (mirror of `05-memory-runtime/retrieval-engine.md`)
<!-- END:3121_NORMATIVE_POINTER -->
<!-- BEGIN:3880_ZERO_TRUST_POINTER -->
## Cross-Reference: Zero-Trust Memory Write & Retrieval Side-Channel Contract (#3880)

- **Status**: `Draft` / `Unverified` / `Non-Canonical` / `Informative` (documentation cross-reference only; does not claim runtime implementation or alter Owner authority).
- **Referenced Contract**: [`09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md`](../09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md) ([Root](../../../09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md) | [zh-CN](../../zh-CN/09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md))
- **Write Pipeline & Retrieval Side-Channel Defenses (Section 4 Wiring)**:
  - **Write Pipeline (`L1–L5`)**: CaMeL control/data isolation (`L1`), FIDES taint tracking (`L2`), Nous provenance capping & quarantine decay (`L3`), HAIMEDA neuro-symbolic pre-commit gate (`L4`), and DriftGuard causal rollback (`L5`).
  - **R1 (HMAC Dual-Generation Request Coalescing)**: In-flight retrieval deduplication MUST bind both Owner I's complete `PermissionEpoch` (`permission_epoch_ref`, `permission_policy_domain_issuer`, `acl_epoch`) and Owner D's authoritative `ForgetFenceCursor` (`fence_scope_key`, `forget_operation_id`, `fence_generation`, `target_set_digest`), enforce independent per-waiter stateless authorization, and recheck both axes before disclosure (`COALESCING_*` fail-closed).
  - **R2 (Strict `Scope-before-Candidate` & Constant-Budget Fallback)**: Apply scope pre-filtering before candidate scoring/ranking; exact-scan fallback MUST depend solely on the caller's own authorized set cardinality under a fixed budget (`SCOPE_FILTER_BYPASS_FORBIDDEN`).
  - **R3 (Cryptographic Erasure of HNSW Ghost Vectors)**: Combine `vector_key_epoch` rotation with Owner D-authorized ECDSA erasure proofs bound to `ForgetFenceCursor` (`GHOST_VECTOR_ERASED` / `ERASURE_PROOF_*`), without conflating Owner D Forget proof issuers with Owner I authorization issuers.
- **Negative Verification Matrix (`NOT RUN`)**: `ZT-WRITE-NEG-01..05` and `ZT-RET-NEG-06..16` (also wired as `ADV-14` in `docs/en/09-security-governance/threat-model-and-adversarial-test-plan.md`).
- **Applies To**: `docs/en/05-memory-runtime/retrieval-engine.md` (mirror of `05-memory-runtime/retrieval-engine.md`)
<!-- END:3880_ZERO_TRUST_POINTER -->
<!-- BEGIN:3411_SR17_02_POINTER -->
## Cross-Reference: Canonical Delta API, Snapshot Bootstrap Handshake & IndexWatermark Gap-Healing Contract (`SR17-02` / #3411)

- **Status**: `Draft` / `Unverified` / `Candidate` / `SPECIFIED / NOT RUN` (documentation cross-reference only; pending Owner D/F/E acceptance; does not promote `SR17-02` to Approved/Canonical SSOT or alter Owner D/E/F/I boundaries).
- **Referenced Contract**: [`03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md`](../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md) ([Root](../../../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md) | [zh-CN](../../zh-CN/03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md))
- **Key Interfaces & Invariants (Stage 2 Pointer)**:
  - **Canonical Cursor & Delta API**: Preserves Owner D's 5-tuple `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` and specifies bounded `CanonicalDeltaRead` with typed fail-closed errors (`HISTORY_COMPACTED`, `GAP_DETECTED`, `EPOCH_MISMATCH`, `CURSOR_DIGEST_MISMATCH`, `PARTITION_MISMATCH`, `FUTURE_CURSOR`).
  - **4-Phase `SnapshotBootstrapHandshake`**: `BeginSnapshotBootstrap -> ReadSnapshotChunk -> CommitSnapshotBaseline -> ExclusiveDeltaReplay` (`sequence > base_cursor.sequence`); `reset to latest` is strictly forbidden (`I-16`, `I-20`).
  - **6-Tuple `IndexWatermark` & Read-Through Degradation**: Adds unified 5-state `watermark_health` FSM (`HEALTHY | LAGGING | GAP_HEALING | STALLED_GAP | REBUILDING`, shared with `SR18-02`), orthogonal to read-response `freshness_status = DEGRADED_STALE`, plus bounded `RETRIEVAL_READ_THROUGH` `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` masking and `INDEX_STALE_RETRYABLE` fail-closed behavior.
- **Falsifiable Acceptance Gates (`SPECIFIED / NOT RUN`)**: `GATE-SR-DELTA-01`..`06`.
- **Applies To**: `docs/en/05-memory-runtime/retrieval-engine.md` (mirror of `05-memory-runtime/retrieval-engine.md`)
<!-- END:3411_SR17_02_POINTER -->
