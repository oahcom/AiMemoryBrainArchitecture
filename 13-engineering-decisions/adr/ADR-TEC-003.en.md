---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# ADR-TEC-003: Lexical Search Engine Selection

- Source revision: 5d5ab268f56f73821f66af60ad46b70f23ff7448
- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3374` (SR16-02), `#3337` (SR15-03), `#3142`, `#1865`; register §6 ; **Chinese Counterpart**: [ADR-TEC-003：词法搜索与全文索引选型](ADR-TEC-003.md)

## Context

Phase 1 requires zero extra processes and strict transactional alignment between lexical retrieval, `ForgetFence`, and canonical commits. When corpus size, tail latency, or 1–2 character CJK lexical recall SLAs exceed SQLite FTS5 bounds, the architecture needs a falsifiable pure-Rust upgrade path (Tantivy) that prevents engine thrashing and never bypasses authorization or forget filters.

## Decision

Proposes a two-tier lexical architecture — SQLite FTS5 (Phase 1 local default) -> Tantivy (pure-Rust high-throughput / multilingual evolution) — while preserving the blueprint qualification that the existing frozen status applies solely to the initial E2E-VS-01 prototype and neither mandates FTS5 for production nor freezes the indexing architecture; Tantivy remains a candidate evolution path pending Owner evaluation and freeze sign-off.
### 1. FTS5 -> Tantivy Hysteresis Promotion and Demotion Gates (`VRT-G01`)
To prevent boundary oscillation and repeated rebuild thrashing, backend routing MUST enforce hysteresis deadband gates:
| Transition | Trigger Condition (all window predicates MUST hold continuously) | Sustain Window | Required Behavior |
|---|---|---|---|
| **Promotion (FTS5 -> Tantivy)** | Any condition holds: `indexed_docs >= 100,000` **OR** lexical `P95 > 80ms` (nominal load) **OR** (`cjk_ratio >= 0.15` AND 1–2 character CJK lexical recall SLA is enabled) | Sustained `>= 24h` | Start shadow backfill and verified cutover without interrupting online serving |
| **Demotion Deadband (Tantivy -> FTS5)** | All conditions hold: `indexed_docs <= 70,000` **AND** lexical `P95 <= 40ms` **AND** no active 1–2 character CJK SLA requires Tantivy | Sustained `>= 72h` | Controlled fallback permitted only after the deadband window completes |
- Within the hysteresis band (`70,000 < indexed_docs < 100,000` or `40ms < P95 <= 80ms`), the active lexical backend MUST remain unchanged.
### 2. `tokenizer_profile_id` Contract and FTS5 `<3`-Character CJK Dual-Path Fallback
1. **Immutable `tokenizer_profile_id`**: ; Every lexical index instance MUST bind an explicit, immutable `tokenizer_profile_id` (e.g., `fts5_unicode61_trigram_v1`, `tantivy_lindera_cjk_v1`) and `schema_version`. ; Changing `tokenizer_profile_id` MUST trigger a shadow full rebuild and atomic swap; mixing postings from different tokenizers in the same shard is prohibited. ; 2. **FTS5 `<3`-Character CJK Short-Query Protection**: ; SQLite FTS5's `trigram` tokenizer cannot match CJK queries shorter than 3 characters. ; When FTS5 receives a normalized CJK query with length `< 3` characters, it MUST execute a deterministic dual-path fallback: ; **Path A (Bounded Scope-Filtered Exact Substring Fallback)**: Run a bounded exact-substring scan over the candidate set already pre-filtered by `Scope`, `PermissionEpoch`, and `ForgetFence` (or an auxiliary `unicode61` index), bounded by `query_timeout_ms` (returning an explicit `degraded`/`partial` completeness status on timeout); ; **Path B (Promotion Telemetry Signal)**: If 1–2 character CJK recall SLA is active and `cjk_ratio >= 0.15`, emit sustained promotion telemetry toward the `>= 24h` Tantivy promotion gate; silently returning an empty result masquerading as `complete` is strictly prohibited.
### 3. Unified `RetrievalChannel` Port and Non-Bypassable `filter_envelope`
- Both FTS5 and Tantivy MUST implement the `RetrievalChannel` port defined in `ADR-TEC-009` so upper retrieval orchestration remains backend-agnostic. ; Every lexical query MUST carry a mandatory, non-bypassable `filter_envelope(tenant_id, scope_refs, permission_epoch, forget_fence_cursor)`: ; Pre-filtering MUST exclude documents outside `scope_refs`, failing `PermissionEpoch` authorization, or suppressed by `ForgetFence` prior to scoring; ; Missing, stale, or unverifiable `filter_envelope` values MUST fail closed and MUST NOT degrade to an unfiltered full-text scan.
### 4. FTS5 External-Content Consistency and `#3337` (SR15-03) Alignment
- Phase 1 co-located SQLite FTS5 external-content tables (`content=` / `content_rowid=`) MUST stay synchronized with the authoritative table via Single-UoW `AFTER INSERT / UPDATE / DELETE` triggers and execute `INSERT INTO fts(fts, rank) VALUES('integrity-check', 1)` on startup and periodic audits; any integrity failure MUST fail closed, mark the index `DIRTY`, and trigger a full rebuild (specified in `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md`). ; Aligns lexical backend boundaries with `decision-register.md` §6 (L222); updating `decision-register.md` is deferred until after PR `#3379` merges to maintain zero file collision.

## Considered Options

- **Rejected:** Elasticsearch/OpenSearch as Phase 1 default (JVM footprint and operational overhead contradict Local-First goals).
- **Rejected:** Single-threshold switching without hysteresis (causes rebuild oscillation near 100k documents or 80ms latency). ; **Rejected:** Silently returning empty results for `<3`-character CJK queries under FTS5 `trigram` (violates retrieval completeness honesty).

## Consequences

- Tantivy and any external lexical projection MUST follow Owner F’s one-way `IndexWatermark` dependency (`01-system-architecture/system-boundaries.md` §16.5); Forget suppression follows Owner D’s canonical contract (`01-system-architecture/forget-fence-and-completion-contract.md` §§10.1–10.3). A watermark indicates index freshness, not Forget proof. ; All lexical indexes are derived, rebuildable projections governed strictly by existing invariants `I-01` and `I-07` (strictly within the frozen 24 invariants `I-01`–`I-24`).

## Assumptions

- Phase 1 corpus scale and occasional short CJK queries remain acceptable under FTS5 plus dual-path fallback; Tantivy migration preserves the `RetrievalChannel` port contract. ; Backend switches and `tokenizer_profile_id` changes are verified by falsifiable acceptance gates `VRT-G01` and `Gate-SR15-03-C` (injected FTS5 desync 100% detected by `integrity-check` and rebuilt fail-closed).
## References
- [SQLite FTS5 Extension Documentation](https://sqlite.org/fts5.html) ; [Tantivy (Rust Full-Text Search Engine)](https://github.com/quickwit-oss/tantivy) ; `05-memory-runtime/hybrid-index-tombstone-reclamation-and-vector-migration-contract.md` (SR15-03 `#3337`) ; `13-engineering-decisions/adr/ADR-TEC-004.md` (Vector and Bitemporal Graph Routing) ; `13-engineering-decisions/adr/ADR-TEC-009.md` (`RetrievalChannel` Hexagonal Port Contract)
