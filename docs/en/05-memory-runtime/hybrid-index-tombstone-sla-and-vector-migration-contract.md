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
      last_verification_note: null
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/hybrid-index-tombstone-sla-and-vector-migration-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/hybrid-index-tombstone-sla-and-vector-migration-contract.md"
---
# Hybrid Index, ANN Tombstone SLA & Cross-Model Vector Migration Contract (SR15-03)

- Document ID: MEMORY-RUNTIME-SR15-03
- Version: 1.0
- Status: Draft (Pending Owner F / Owner D / Owner A sign-off)
- Owner: Memory Runtime (Owner F)
- Source: [05-memory-runtime/hybrid-index-tombstone-sla-and-vector-migration-contract.md](../../../05-memory-runtime/hybrid-index-tombstone-sla-and-vector-migration-contract.md)
- Source revision: e91cdb3eaef4bb40d1b0912017e76b3b4127e625
- Tracks: #3337 (SR15-03), Invariants `I-01` (rebuildable derived indices) & `I-07` (post-forget non-recall), `ADR-TEC-003` / `ADR-TEC-004`
- Scope: Standalone Pure-Arch runtime contract; zero collision with active edits on `retrieval-engine.md` or `storage-physical-consistency-contract.md`; defines zero physical code bindings.

## 1. `EmbeddingSpaceDescriptor` & Five-State Zero-Downtime Vector Migration

1. **Canonical 5-Tuple**: Every vector index partition MUST bind an immutable `EmbeddingSpaceDescriptor(space_id, model_id, model_revision, dim, normalization_and_quant)`.
2. **MRL & Cross-Space Isolation**: Prefix truncation under Matryoshka Representation Learning (MRL) MUST perform L2 re-normalization before indexing or scoring. Computing inner product or cosine similarity across differing `space_id` values MUST fail closed.
3. **Five-State Zero-Downtime FSM**: `SHADOW_BACKFILL -> DUAL_SERVING_CANARY -> ACTIVE_PRIMARY -> DRAINING -> RETIRED`. Backfill completion MUST be verified against an authoritative cursor watermark before entering `DUAL_SERVING_CANARY`.

## 2. ANN Soft-Delete Tombstone L0–L3 SLA (Decoupled from Forget Tombstones)

- **Strict Decoupling**: ANN soft-delete tombstones govern derived graph structures only and NEVER substitute for authoritative forget tombstones (`#3329`/`#3333`, `I-07`).
- **Tiered Reclamation SLA** (`tombstone_ratio = deleted_nodes / total_nodes`):
  - `L0 (< 0.10)`: Normal query-time filtering.
  - `L1 (>= 0.10)`: Trigger background incremental graph compaction / streaming merge.
  - `L2 (>= 0.20)`: Trigger shadow full rebuild with atomic cutover once parity is verified.
  - `L3 (>= 0.35)`: Fail-closed degrade to lexical/exact scan and emit critical alert to prevent silent recall collapse.

## 3. Dual-Mode Hybrid Retrieval Fusion & FTS5 Sync Gate

1. **Fusion Modes**: Default uncalibrated hybrid retrieval uses **RRF (`k = 60`)**. **Min-Max / Z-Score Convex Combination (CC)** is permitted ONLY when a validated `calibration_manifest` exists, with automatic fallback to RRF on score-distribution drift or insufficient calibration samples.
2. **FTS5 External-Content Sync**: SQLite FTS5 external-content tables (`content=` / `content_rowid=`) MUST synchronize with authoritative tables via Single-UoW `AFTER INSERT/UPDATE/DELETE` triggers. Startup and periodic audits MUST execute `integrity-check` (`rank = 1`); any failure marks the index `DIRTY` fail-closed and triggers full rebuild.
3. **ADR Alignment Boundary**: Lexical indexing (`FTS5` embedded default vs. `Tantivy` scale-out, `ADR-TEC-003`) and ANN backends (`usearch` vs. `sqlite-vec`, `ADR-TEC-004`) remain strictly derived indices subordinate to `I-01` rebuildability.

## 4. Falsifiable Verification Gates

- **Gate-SR15-03-A (ANN Tombstone Step Stress)**: Inject 10%, 20%, and 35% soft-delete ratios on a 100k-vector corpus; assert L1 merge, L2 shadow rebuild, and L3 fail-closed fallback trigger deterministically with `Recall@10` drift `<= 2%`.
- **Gate-SR15-03-B (Dual-Space Isolation & Cutover)**: Inject cross-`space_id` queries during `SHADOW_BACKFILL` and `DUAL_SERVING_CANARY`; assert 100% rejection of cross-space scoring, zero p99 cutover spike, and zero recall drop.
- **Gate-SR15-03-C (FTS5 Desync Injection)**: Bypass triggers to corrupt FTS5 inverted index; assert `integrity-check(rank=1)` detects 100% of desyncs, fails closed to full rebuild, and restores 100% lexical parity.
