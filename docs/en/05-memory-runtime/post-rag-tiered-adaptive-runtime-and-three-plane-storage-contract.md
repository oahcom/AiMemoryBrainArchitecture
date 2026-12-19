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
      last_verification_note: "Phase 2+ pure-architecture contract; no runtime implementation or conformance evidence is claimed."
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
    canonical_scope: "Phase 2+ Post-RAG Tier 0-3 adaptive memory runtime, three-dimensional hard-budget state machine, scope-pruned induced-subgraph and read-only projected trajectory sandbox isolation, and three-plane storage organization"
    canonical_scope_id: "memory-runtime/post-rag-tiered-adaptive-runtime-and-three-plane-storage"
    canonical_scope_keywords:
      - post-rag-runtime
      - tiered-escalation
      - three-plane-storage
      - induced-subgraph-scope
      - tombstone-ledger
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/post-rag-tiered-adaptive-runtime-and-three-plane-storage-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/post-rag-tiered-adaptive-runtime-and-three-plane-storage-contract.md"
---

# Post-RAG Tiered Adaptive Runtime and Three-Plane Storage Contract

- Version: 1.0.0-draft | Status: **Draft / Phase 2+ Research Reserve** (non-blocking for Phase 1 Local-first)
- Source: [Normative source specification](../../../05-memory-runtime/post-rag-tiered-adaptive-runtime-and-three-plane-storage-contract.md)
- Source revision: b58cd7b6820d0da8a2866eccee6869f2c70234b1
- Scope: Pure architecture contract for Issue #3153 (umbrellas #1867, #1869; related #3098, #3147). Technology-neutral logical boundaries only; MUST NOT bind to concrete storage engines, OS-level filesystem drivers, or runtime implementation crates.

## 1. Authority Boundaries and Non-Goals

1. **Stage redline**: This contract defines a Phase 2+ target architecture and MUST NOT add mandatory complexity to Phase 1 Local-first core specifications.
2. **Owner split**: **Domain D** (`02-domain-model` / `10-storage-consistency`) is the sole authority for Plane 1 canonical trajectories, `CanonicalCommitCursor`, and `ForgetFenceGeneration`/`ForgetFenceCursor`. **Domain E** (`04-memory-compiler`) owns Plane 2 extraction and shadow-index publication. **Domain F** (`05-memory-runtime`) owns Tier 0–3 escalation, budget enforcement, local per-partition `IndexWatermark`, and tombstone interception, emitting `ActivationRecommendation` or evidence bundles only. **Domain G** (`06-memory-context`) owns `ContextVersion` mutation. **Domain I** (`09-security-governance`) owns principal/scope resolution, `PermissionEpoch`, and global Forget policy.
3. **Authority prohibitions**: Domain F MUST NOT mutate `ContextVersion`, mint or advance D's Forget fence, or compare `IndexWatermark` across distinct tenant/shard partitions as a single scalar.
4. **Cross-domain handoff boundary**: This PR freezes the `05-memory-runtime` contract only; companion `03-memory-brain` contract obligations under Issue #3153 are deferred to a separate follow-up PR (`Tracks #3153`).

## 2. Tier 0–3 Progressive Escalation Contract

| Tier | Target Latency & Coverage | Logical Mechanism | Escalation / Early-Stop Gate |
|---|---|---|---|
| **Tier 0** | `<50ms` (all requests) | Resident minimal hot manifest (progressive disclosure) + utility router $U(s) = \hat{Q} - \lambda_L \hat{L} - \lambda_T \hat{T}$ (weights `TO_VALIDATE`) | Deterministic initial tier selection; no LLM on default fast path; query text treated as untrusted data (`INT-P0-04`) |
| **Tier 1** | `100–350ms` (70%–80%) | Four-way hybrid substrate: **EKV dense key-value** + **BM25 lexical** + **bi-temporal graph** + **passage-augmented dual-seed PPR** | Empty scoped PPR seed set MUST auto-degrade to remaining channels; RRF/lightweight rerank exits via Sufficiency Gate |
| **Tier 2** | `1–4s` (15%–25%) | Reasoning-embedded active reconstruction (`Cue–Tag–Content` iterative expansion and live pruning) + typed hypergraph (`Occurrence`, `Evolutionary`, `Evidential`) drill-down | Stop on marginal-gain floor, sufficiency convergence, or budget exhaustion |
| **Tier 3** | `5–25s` / async (`<5%`) | Manifest-guided read-only projected trajectory sandbox using bounded logical inspection primitives (`grep`, `jq`, `slice`, `diff`) | MUST NOT blind-scan full corpus; consumes only Tier 1/2 authorized candidate manifest and emits minimal sufficient evidence bundle |

## 3. Three-Dimensional Hard Budget State Machine

1. **Budget tuple**: Every request MUST carry immutable hard ceilings `(deadline_ms, max_tokens, max_hops)` plus bounded fan-out and stdout/payload truncation limits (`TO_VALIDATE`).
2. **State transitions**: `INIT -> T0_ROUTE -> [T1_HYBRID | T2_RECONSTRUCT | T3_SANDBOX] -> TERMINAL`. Escalation from Tier $k$ to $k+1$ MUST verify remaining positive headroom across all three dimensions before dispatch.
3. **Anytime return**: Exhausting any budget dimension, hitting marginal-gain early stop, or receiving cancellation MUST trigger deterministic anytime return (budget-constrained decoding) with explicit completeness enum (`complete`, `partial`, `degraded`, `empty_complete`, `unavailable`) and omission reasons; unauthorized exclusions MUST NOT be disclosed as omissions.

## 4. Cross-Tier Scope-before-Candidate and Sandbox Isolation Invariants

1. **Substrate pre-filtering (`INT-P0-02`)**: EKV, BM25, and bi-temporal graph backends MUST bind trusted scope-predicate bitmap masks before candidate emission; global top-K followed by post-filtering is forbidden.
2. **Induced-subgraph traversal**: PPR and typed hypergraph traversal MUST execute strictly over the **scope-pruned induced subgraph** where all cross-boundary edge weights are fixed to `0`; every edge and target node MUST be authorized before enqueueing at every hop.
3. **Logical read-only projected sandbox**: Tier 3 MUST expose a technology-neutral read-only projected view containing **only** trajectory spans authorized under the active `(principal, ScopeRefs, PermissionEpoch, ForgetFenceGeneration/ForgetFenceCursor)` envelope. Unauthorized spans MUST NOT be mountable, listable, countable, or inferable via errors or timing.
4. **Final handoff gate**: Immediately before returning candidates or evidence bundles to Domain G, Domain F MUST revalidate `I PermissionEpoch` and `D ForgetFenceGeneration`/`ForgetFenceCursor`, failing closed on unknown authority state.

## 5. Three-Plane Storage Organization and Anti-Resurrection

1. **Plane 1 — Immutable Raw Trajectory Store (SSOT)**: Content-addressed by `(trace_id, span_offset, content_hash)` with segmented envelope encryption keyed by `(scope_id, session_id, turn_span)`. Destroying segment keys enforces cryptographic true forgetting without mutating historical logs.
2. **Plane 2 — Disposable Rebuildable Derived Indexes**: EKV, BM25, bi-temporal graph, PPR, and hypergraph views MUST be stateless materialized projections tagged with `(extractor_version, commit_sha)` and per-partition `IndexWatermark`. Rebuilds MUST run in shadow mode from Plane 1 and publish via atomic swap.
3. **Plane 3 — First-Class Provenance and Global Tombstone Ledger**: Every derived unit MUST carry `provenance = [(trace_id, span, content_hash, scope_id, valid_from, valid_to, ingested_at)]`. All online Tier 0–3 paths MUST pass through the Tombstone Interceptor bound to D's Forget fence (`INT-P0-03`) for millisecond-level anti-resurrection.

## 6. Verification Matrix (Deferred to Phase 2+ Conformance)

| Vector ID | Invariant Verified | Expected Result |
|---|---|---|
| `RT-BUD-01` | Exhausting `deadline_ms`, `max_tokens`, or `max_hops` mid-tier | Deterministic anytime return with `partial`/`degraded` completeness; zero budget overrun |
| `RT-SCP-01` | PPR / hypergraph hop adjacent to unauthorized cross-scope edge | Edge weight `0`; target never enqueued; zero leakage in scores, counts, or traces |
| `RT-SBX-01` | Tier 3 manifest requests unauthorized or tombstoned trajectory span | Span absent from read-only projected view; fail-closed omission without existence disclosure |
| `RT-P3-01` | Forgotten span queried while Plane 2 shadow rebuild lags | Plane 3 Tombstone Interceptor suppresses stale hit immediately; zero resurrection |
